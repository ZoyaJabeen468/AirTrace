"""Today (FE-1): the national picture as a monitoring page. The map is the centre; around it the
city monitor, the alert monitor and the forecast overview.

Every number comes from the same functions as before (provenance, notify, forecast_rules); this
file only arranges them. The dark look is in theme_today.py, the map itself in today_map.py."""

from __future__ import annotations

import html
from datetime import timedelta

import altair as alt
import forecast_rules as fr
import nav
import pandas as pd
import provenance as pv
import streamlit as st
from components import chart, city_row, rich, time_axis, write
from loader import alerts, city_status, has, table
from style import CATEGORIES, DARK, DARK_COLORS, level
from ui import (
    cat_name,
    cat_names,
    city_names,
    day_label,
    day_word,
    fresh_label,
    is_phone,
    lang,
    latest_day,
    ltr,
    pkt,
    pm_fmt,
    remember,
    source_label,
    sticky_choice,
    t,
    ur,
    weekday_label,
)

from views import notify
from views.city import has_past
from views.today_map import colour, deck

UNHEALTHY = CATEGORIES[3][2]
SHAPE = {"measured": "s", "calibrated": "s", "mixed": "m", "estimated": "e", "unavailable": "n"}
FIRST_ROWS = 7  # cities in the monitor on a phone before "show all"
BAR_TOP = 350  # µg/m³ of a full-height 30-day bar


def esc(text) -> str:
    return html.escape(str(text))


def todays_cities(cities: pd.DataFrame, daily: pd.DataFrame, latest) -> pd.DataFrame:
    """One row per city for the latest full day, with the words it needs."""
    names = city_names(cities)
    today = daily[daily["local_date"] == latest].merge(cities, on="city_code")
    week = daily[daily["local_date"] > latest - pd.Timedelta(days=7)]
    week = week.groupby("city_code", as_index=False).agg(pm25_7d=("pm25_best_mean", "mean"))
    today = today.merge(week, on="city_code")
    today["name"] = today["city_code"].map(names)
    today["source"] = today["pm25_best_source"].map(source_label)
    today["category"] = today["pm25_best_mean"].map(cat_name)
    # P0-2b: sensors that disagree are said so wherever the kind of number is said
    today["kind"] = [
        pv.ranking_kind(k, c)
        for k, c in zip(today["pm25_provenance"], today["sensor_check"], strict=True)
    ]
    today["data_short"] = [t("cov_" + r) for r in today["kind"]]
    today["pm_txt"] = today["pm25_best_mean"].map(pm_fmt)
    return today


# ---------------------------------------------------------------- top of the page


def page_top(updated: str) -> None:
    """Title, which day the numbers are from and when they were updated (called by app.py, so
    that it stands above the smog strip)."""
    latest = latest_day(table("city_daily"))
    days = f"{esc(t('ov_when', day=weekday_label(latest)))} · {rich(updated)}"
    write(
        f"<div class='td-head'><h1>{esc(t('ov_title'))}</h1>"
        f"<div><p>{days}</p><p>{esc(t('disclaimer'))}</p></div></div>"
    )


def title(text: str, sub: str | None = None, anchor: str = "") -> None:
    said = f"<p>{rich(sub)}</p>" if sub else ""
    write(f"<div class='td-title' id='{anchor}'><h2>{esc(text)}</h2>{said}</div>")


# ---------------------------------------------------------------- the map


def outlook_reason(row) -> tuple[str, bool]:
    """What stands behind an alert-outlook value, and whether to say it as a warning."""
    if row.source == "corrected_cams":
        return t("td_corrected"), False
    state = getattr(row, "input_state", None)
    if state in notify.WARN_STATES:
        return f"{t('al_our')} · {t('fc_state_' + state)}", True
    return t("al_our"), False


def points(today: pd.DataFrame, outlook: pd.DataFrame, day) -> pd.DataFrame:
    """What the map shows: the latest full day (day None), or the smog alerts' outlook for a
    day. Columns: city_code, name, province, lat, lon, pm, pm_txt, level, shape, what, warn."""
    keep = ["city_code", "name", "province", "lat", "lon"]
    if day is None:
        out = today[[*keep, "pm_txt"]].assign(
            pm=today["pm25_best_mean"],
            shape=today["pm25_provenance"].map(SHAPE).fillna("n"),
            what=[t("prov_" + k) for k in today["pm25_provenance"]],
            warn=False,
        )
        two = today["kind"] == "disagree"
        out.loc[two, "what"] = out.loc[two, "what"] + " · " + t("prov_disagree_chip")
        out.loc[two, "warn"] = True
    else:
        rows = {r.city_code: r for r in outlook[outlook["day"] == day].itertuples()}
        said = [outlook_reason(rows[c]) if c in rows else (t("no_data"), False)
                for c in today["city_code"]]  # fmt: skip
        pm = [float(rows[c].pm25) if c in rows else None for c in today["city_code"]]
        out = today[keep].assign(
            pm=pd.Series(pm, index=today.index, dtype="float64"),
            shape=["p" if c in rows else "n" for c in today["city_code"]],
            what=[w for w, _ in said],
            warn=[b for _, b in said],
        )
        out["pm_txt"] = out["pm"].map(pm_fmt)
    out["level"] = out["pm"].map(cat_name)
    return out


def swatch(pm, cls: str = "td-sq") -> str:
    return f"<i class='{cls}' style='--c:{colour(pm)}' aria-hidden='true'></i>"


def summary(p: pd.DataFrame, mode: str, day) -> None:
    """The answer first: how many cities have unhealthy air. One cell per city, drawn like its
    mark on the map (filled, half filled, empty)."""
    d = p.dropna(subset=["pm"]).sort_values("pm", ascending=False)
    bad = int((d["pm"] >= UNHEALTHY).sum())
    # {n} is the big number; the words around it follow the order of the language
    count = esc(t("n_of_m", n="\0", m=len(d))).replace("\0", f"</small>{bad}<small>")
    if mode == "d":
        say = t("td_bad_d", day=weekday_label(day)) if bad else t("ov_none")
    else:
        word = t("banner_today" if mode == "t0" else "banner_tomorrow")
        say = t("td_bad_next", when=word, day=weekday_label(pd.Timestamp(day)))
    cells = "".join(
        f"<i class='{r.shape}' style='--c:{colour(r.pm)}' title='{esc(r.name_)} {r.pm_txt}'></i>"
        for r in d.rename(columns={"name": "name_"}).itertuples()
    )
    n_at = d["pm"].map(level).value_counts()
    names = cat_names()
    counts = "".join(
        f"<li><i class='td-sq' style='--c:{DARK_COLORS[i]}'></i><b>{n_at[i]}</b>"
        f"{esc(names[i])}</li>"
        for i in range(len(names) - 1, -1, -1)
        if i in n_at
    )
    write(
        f"<div class='td-sum'><div class='td-top'><p class='td-n'><small>{count}</small></p>"
        f"<p class='td-say'>{esc(say)}</p></div><div><div class='td-cells'>{cells}</div>"
        f"<ul class='td-counts'>{counts}</ul></div></div>"
    )


def newest_reading(code: str, status: pd.DataFrame | None) -> tuple[str, bool]:
    """The newest sensor reading of a city with its age in words; True = not fresh."""
    last = status.loc[code, "last_sensor_reading_utc"] if _known(status, code) else None
    if last is None or pd.isna(last):
        return "", False
    late = pv.freshness(last, pd.Timestamp.now(tz="UTC")) != "fresh"
    return t("td_newest", when=ltr(pkt(last)), fresh=fresh_label(last)), late


def _known(status: pd.DataFrame | None, code: str) -> bool:
    return status is not None and code in status.index


def chosen_city(codes: list[str]) -> str:
    """The city in the panel. A press on the map counts once, so the list next to it can still
    change the city afterwards."""
    state = st.session_state.get("td_deck")
    hit = state["selection"]["objects"].get("cities", []) if state else []
    pressed = hit[0]["city_code"] if hit else None
    if pressed != st.session_state.get("td_pressed"):
        st.session_state["td_pressed"] = pressed
        if pressed:
            st.session_state["td_city"] = pressed
    start = st.session_state.get("td_city") or st.session_state.get("city", "LHE")
    return start if start in codes else codes[0]


def city_panel(p: pd.DataFrame, code: str, mode: str, day, status) -> None:
    names = dict(zip(p["city_code"], p["name"], strict=True))
    codes = sorted(names, key=names.get)
    # the chosen city is part of the key: a press on the map then shows in the list as well
    picked = st.selectbox(
        t("choose_city"),
        codes,
        index=codes.index(code),
        format_func=names.get,
        key=f"td_pick_{code}_{lang()}",
        label_visibility="collapsed",
    )
    if picked != code:
        st.session_state["td_city"] = picked
        st.rerun(scope="fragment")
    r = p[p["city_code"] == code].iloc[0]
    if mode == "d":
        when = t("td_avg_of", day=weekday_label(day))
    else:
        word = t("banner_today" if mode == "t0" else "banner_tomorrow")
        when = t("td_for", when=word, day=weekday_label(pd.Timestamp(day)))
    tag = "" if mode == "d" else f"<p>{esc(t('tag_forecast'))}</p>"
    newest, late = newest_reading(code, status)
    if not newest:
        newest = t("td_nosensor") if _known(status, code) else ""
    write(
        f"<div class='td-sel'><p class='where'>{esc(when)}</p>"
        f"<p class='v'>{r['pm_txt']} <small dir='ltr'>µg/m³ PM2.5</small></p>"
        f"<p class='lv'>{swatch(r['pm'], 'td-bar')}{esc(r['level'])}</p>{tag}"
        f"<p class='src{' td-warn' if r['warn'] else ''}'><i class='td-mk {r['shape']}'></i>"
        f"<span>{esc(r['what'])}</span></p>"
        f"<p class='when{' td-warn' if late else ''}'>{esc(newest)}</p></div>"
    )
    onward = ":material/arrow_back:" if ur() else ":material/arrow_forward:"
    if st.button(t("td_open"), key="td_open", icon=onward):
        nav.go("city", city=code)


def level_range(i: int) -> str:
    c = CATEGORIES[i]
    return f"{c[2]:.0f}+" if i == len(CATEGORIES) - 1 else f"{c[2]:.0f}–{c[3]:.0f}"


def level_key(ranges: bool = True) -> str:
    """The six air levels with their colours, for the map and the 30-day chart."""
    return "".join(
        f"<span><i class='td-bar' style='--c:{DARK_COLORS[i]}'></i>{esc(name)}"
        + (f"<bdi dir='ltr'>{level_range(i)}</bdi>" if ranges else "")
        + "</span>"
        for i, name in enumerate(cat_names())
    )


def key_strip() -> None:
    """What the colours and the shapes mean, right under the map."""
    kinds = [("s", "td_kind_s"), ("m", "kind_mixed"), ("e", "kind_estimated"), ("p", "td_kind_p")]
    marks = "".join(f"<span><i class='td-mk {c}'></i>{esc(t(k))}</span>" for c, k in kinds)
    write(f"<div class='td-key'><div>{level_key()}</div><div>{marks}</div></div>")


@st.fragment
def hero(today: pd.DataFrame, outlook: pd.DataFrame, status, latest, phone: bool) -> None:
    """The map with its three views. A fragment: a press on the map redraws only this part."""
    now = notify.today_pkt()
    days = {"d": latest, "t0": now, "t1": now + timedelta(days=1)}
    have = set(outlook["day"])
    modes = ["d", *[m for m in ("t0", "t1") if days[m] in have]]
    short = {"d": "td_mode_d_short", "t0": "day_today", "t1": "day_tomorrow"}
    with st.container(key="td_hero"):
        top = st.container(key="td_sum")
        with st.container(key="td_mode"):
            index, key = sticky_choice("td_view", modes, "d")
            mode = st.segmented_control(
                t("td_mode_label"),
                modes,
                default=modes[index],
                required=True,
                format_func=lambda m: t(short[m] if phone else f"td_mode_{m}"),
                key=key,
                label_visibility="collapsed",
            )
            remember("td_view", mode)
        p = points(today, outlook, None if mode == "d" else days[mode])
        with top:
            summary(p, mode, days[mode])
        code = chosen_city(list(p["city_code"]))
        with st.container(key="td_map"):
            st.pydeck_chart(
                deck(p, code, phone, ur()),
                height="stretch",
                on_select="rerun",
                selection_mode="single-object",
                key="td_deck",
                alt=t("map_title"),
            )
        with st.container(key="td_sel"):
            city_panel(p, code, mode, days[mode], status)
    key_strip()


# ---------------------------------------------------------------- key figures


def key_figures(today: pd.DataFrame) -> None:
    """Four figures; the headline worst and cleanest only from cities that were really
    measured, and (P0-2b) not on the word of 2 sensors that disagree."""
    ranked, measured = pv.ranking(today), pv.ranking(today, sensor_only=True)
    checked = measured[measured["sensor_check"] != "sensors_disagree"]

    def cell(label: str, value: str, note: str) -> str:
        return (
            f"<div><div class='k'>{esc(label)}</div><div class='v'>{value}</div>"
            f"<div class='n'>{note}</div></div>"
        )

    def city(label: str, r) -> str:
        said = f"<span>{swatch(r['pm25_best_mean'], 'td-bar')}{esc(r['category'])}</span>"
        kind = f"<span>{esc(t('prov_' + r['pm25_provenance']))}</span>"
        return cell(t(label), f"{esc(r['name'])} {ltr(r['pm_txt'])}", said + kind)

    middle = today["pm25_best_mean"].median()
    cells = [
        cell(
            t("ov_middle", m=len(today)),
            f"{ltr(f'{middle:.0f}')} <small dir='ltr'>µg/m³</small>",
            esc(t("ov_middle_note", x=f"{middle / 15:.0f}")),
        )
    ]
    worst = checked.iloc[0] if len(checked) else ranked.iloc[0]
    cells.append(city("worst_sensor" if len(checked) else "most_polluted", worst))
    if len(checked) > 1:
        cells.append(city("ov_best", checked.iloc[-1]))
    cov = pv.coverage(today)
    parts = [("s", "kind_sensor", "sensor"), ("m", "kind_mixed", "mixed"),
             ("e", "kind_estimated", "estimated")]  # fmt: skip
    if cov["unavailable"]:
        parts.append(("n", "prov_unavailable", "unavailable"))
    figures = ltr(" / ".join(str(cov[k]) for _, _, k in parts))
    marks = "".join(
        f"<span><i class='td-mk {c}'></i>{cov[k]} {esc(t(word))}</span>" for c, word, k in parts
    )
    cells.append(cell(t("td_from"), figures, marks))
    write(f"<div class='td-kpi'>{''.join(cells)}</div>")

    said = [rich(t("ov_intro"))]
    top = ranked.iloc[0]
    if not pv.is_sensor(top["pm25_provenance"]) and top["name"] != worst["name"]:
        said.append(rich(t("worst_estimate_note", city=top["name"], pm=top["pm_txt"])))
    write(f"<p class='td-what'>{' '.join(said)}</p>")


# ---------------------------------------------------------------- city monitor


def group_head(pm, n: int) -> str:
    """The line above the cities of one air level: its colour, name, range and how many."""
    lv = level(pm)
    many = t("td_group_1") if n == 1 else t("td_group_n", n=n)
    rng = f"<bdi dir='ltr'>{level_range(lv)} µg/m³</bdi>" if lv is not None else ""
    return (
        f"<div class='td-grp'>{swatch(pm, 'td-bar')}<h3>{esc(cat_name(pm))}</h3>"
        f"{rng}<span>{esc(many)}</span></div>"
    )


def month_bars(d: pd.DataFrame, name: str, latest) -> str:
    """30 days as small bars: filled, half or empty like the marks; a day without data stays an
    empty place."""
    days = pv.trend_points(d, latest - pd.Timedelta(days=29), latest)
    bars = []
    for v, kind in zip(days["pm25_best_mean"], days["pm25_provenance"], strict=True):
        if pd.isna(v):
            bars.append("<i style='border:0'></i>")
            continue
        high = max(3, min(30, v / BAR_TOP * 30))
        bars.append(f"<i class='{SHAPE[kind]}' style='--c:{colour(v)};height:{high:.0f}px'></i>")
    lo, hi = pm_fmt(days["pm25_best_mean"].min()), pm_fmt(days["pm25_best_mean"].max())
    label = esc(t("td_bars", city=name, lo=lo, hi=hi))
    return f"<span class='td-30' role='img' aria-label='{label}'>{''.join(bars)}</span>"


def monitor_row(r: dict, bars: str, status) -> str:
    code = r["city_code"]
    newest = "–"
    late = False
    if _known(status, code):
        last = status.loc[code, "last_sensor_reading_utc"]
        newest = t("ct_none_week") if pd.isna(last) else f"{ltr(pkt(last))} · {fresh_label(last)}"
        late = pd.notna(last) and newest_reading(code, status)[1]
    what = t("prov_" + r["pm25_provenance"])
    if r["kind"] == "disagree":
        what = t("prov_disagree_chip")
    who = f"{swatch(r['pm25_best_mean'])}{esc(r['name'])}"
    return (
        f"<div class='td-row'><span class='who'>{who}</span>"
        f"<span class='pm'>{r['pm_txt']}</span>"
        f"<span class='wk' data-k='{esc(t('td_col_7'))}'>{pm_fmt(r['pm25_7d'])}</span>"
        f"<span class='lv td-sr'>{esc(r['category'])}</span>"
        f"<span class='bars'>{bars}</span>"
        f"<span class='src{' td-warn' if r['kind'] == 'disagree' else ''}'>"
        f"<i class='td-mk {SHAPE[r['pm25_provenance']]}'></i>{esc(what)}</span>"
        f"<span class='when{' td-warn' if late else ''}'>{esc(newest)}</span></div>"
    )


@st.fragment
def city_monitor(today: pd.DataFrame, daily: pd.DataFrame, status, latest, phone: bool) -> None:
    with st.container(key="td_monitor"):
        with st.container(key="td_monhead", horizontal=True):
            with st.container(width="stretch"):
                title(t("td_monitor"), t("td_monitor_sub"))
            options = ["all", "sensor"]
            index, key = sticky_choice("rank_filter", options, "all")
            with st.container(key="td_filter", width="content"):
                show = st.segmented_control(
                    t("rank_show"),
                    options,
                    default=options[index],
                    required=True,
                    format_func=lambda k: t("rank_all" if k == "all" else "rank_sensor"),
                    key=key,
                    label_visibility="collapsed",
                )
            remember("rank_filter", show)
        rank = pv.ranking(today, sensor_only=show == "sensor")
        if rank.empty:
            st.info(t("rank_none"))
            return
        every = st.session_state.get("td_every", False) or not phone
        rows = rank if every else rank.head(FIRST_ROWS)
        head = [("who", "city"), ("pm", None), ("wk", "td_col_7"),
                ("bars", "td_col_30"), ("src", "source"), ("when", "ct_newest")]  # fmt: skip
        cells = "".join(f"<span class='{c}'>{esc(t(k) if k else 'PM2.5')}</span>" for c, k in head)
        by_city = dict(tuple(daily.groupby("city_code")))
        with st.container(key="td_rows"):
            write(f"<div class='td-row h'>{cells}</div>")
            at, per_level = None, rank["category"].value_counts()
            for r in rows.to_dict("records"):
                if r["category"] != at:
                    at = r["category"]
                    write(group_head(r["pm25_best_mean"], int(per_level[at])))
                bars = month_bars(by_city[r["city_code"]], r["name"], latest)
                city_row("mon", r["city_code"], r["name"], monitor_row(r, bars, status))
        if phone and len(rank) > FIRST_ROWS:
            text = t("td_show_less") if every else t("td_show_all", n=len(rank))
            if st.button(text, key="td_more"):
                st.session_state["td_every"] = not every
                st.rerun(scope="fragment")
        write(f"<p class='td-small'>{esc(t('td_bars_note'))}</p>")


def table_view(today: pd.DataFrame) -> None:
    with st.expander(t("ov_table")):
        cols = ["name", "data_short", "pm25_best_mean", "category", "source", "pm25_7d"]
        st.dataframe(
            pv.ranking(today)[[*cols, "pm25_mean"]],
            hide_index=True,
            row_height=42,
            column_config={
                # pinned: on a phone the city stays in view while the table is swiped
                "name": st.column_config.TextColumn(t("city"), pinned=True),
                "data_short": st.column_config.TextColumn(t("data_col")),
                "pm25_best_mean": st.column_config.NumberColumn(t("pm_day"), format="%.0f"),
                "category": t("category"),
                "source": t("source"),
                "pm25_7d": st.column_config.NumberColumn(t("avg_7d"), format="%.0f"),
                "pm25_mean": st.column_config.NumberColumn(t("cams_model"), format="%.0f"),
            },
        )


def month_chart(daily: pd.DataFrame, latest, phone: bool) -> alt.Chart:
    """How many cities were at each air level, day by day. Missing days stay short bars."""
    names = cat_names()
    d = daily[
        (daily["local_date"] > latest - pd.Timedelta(days=30)) & (daily["local_date"] <= latest)
    ].dropna(subset=["pm25_best_mean"])
    lv = d["pm25_best_mean"].map(level)
    counts = d.assign(lv=lv).groupby(["local_date", "lv"], as_index=False).size()
    counts["level"] = counts["lv"].map(lambda i: names[int(i)])
    return (
        alt.Chart(counts)
        .mark_bar(stroke=DARK["ground"], strokeWidth=1.5)
        .encode(
            # a real time axis: a day without any data stays an empty place
            x=alt.X("yearmonthdate(local_date):T", title=None, axis=time_axis(30)),
            y=alt.Y("size:Q", title=t("ov_cities_axis"), axis=alt.Axis(tickMinStep=5)),
            color=alt.Color(
                "level:N",
                scale=alt.Scale(domain=names, range=DARK_COLORS),
                legend=None,  # level_key() above the chart, in the page's own type
            ),
            order=alt.Order("lv:Q", sort="descending"),
            tooltip=[
                alt.Tooltip("local_date:T", title=t("day")),
                alt.Tooltip("level:N", title=t("category")),
                alt.Tooltip("size:Q", title=t("ov_cities_axis")),
            ],
        )
        .properties(height=260 if phone else 300)
    )


# ---------------------------------------------------------------- alerts and forecasts


def alert_monitor(outlook: pd.DataFrame, names: dict, phone: bool) -> None:
    title(t("td_alerts"), t("ct_alerts_sub"), anchor="alert-monitor")
    if outlook.empty:
        st.info(t("no_data"))
        return
    now, parts = notify.today_pkt(), []
    for day in (now, now + timedelta(days=1)):
        d = outlook[outlook["day"] == day].sort_values("pm25", ascending=False)
        if d.empty:
            continue
        n = f"</small>{int((d['level'] >= 3).sum())}<small>"
        count = esc(t("td_n_cities", n="\0", m=len(d))).replace("\0", n)
        rows = []
        for r in d.head(5 if phone else 6).itertuples():
            why, warn = outlook_reason(r)
            rows.append(
                f"<div class='td-al'>{swatch(r.pm25)}<span>{esc(names.get(r.city_code))}</span>"
                f"<b>{pm_fmt(r.pm25)}</b><span class='by{' td-warn' if warn else ''}'>"
                f"{esc(cat_name(r.pm25))} · {'⚠ ' if warn else ''}{esc(why)}</span></div>"
            )
        head = f"{day_word(day, now)}, {weekday_label(pd.Timestamp(day))}"
        head = head.replace(",", "،") if ur() else head
        parts.append(
            f"<div><h3>{esc(head)}</h3><p class='of'><small>{count}</small></p>"
            f"{''.join(rows)}</div>"
        )
    write(f"<div class='td-days'>{''.join(parts)}</div>")
    st.page_link(nav.PAGES["notify"], label=t("banner_link"), icon=":material/notifications:")


def forecast_rows(today: pd.DataFrame, fc: pd.DataFrame, past: dict, day) -> pd.DataFrame:
    """Our forecasts for one day, one row per city: value, input state, range from past tests
    (only where the city page would show one) and the city's latest full day."""
    f = fr.with_states(fc)
    f = f[f["model"] == fr.our_model(f)]
    f = f[pd.to_datetime(f["target_date"]) == pd.Timestamp(day)]
    base = today.set_index("city_code")
    out = []
    for r in f.itertuples():
        if r.city_code not in base.index:
            continue
        b, tests = base.loc[r.city_code], past.get(r.city_code, {})
        rng = fr.past_range(r.predicted_pm25, tests[r.lead_day]) if has_past(r, tests) else None
        out.append(
            {
                "city_code": r.city_code, "name": b["name"], "state": r.display_state,
                "now": b["pm25_best_mean"], "kind": b["pm25_provenance"],
                "next": r.predicted_pm25, "lo": rng[0] if rng else None,
                "hi": rng[1] if rng else None,
            }
        )  # fmt: skip
    cols = ["city_code", "name", "state", "now", "kind", "next", "lo", "hi"]
    return pd.DataFrame(out, columns=cols)


def forecast_chart(d: pd.DataFrame, phone: bool) -> alt.LayerChart:
    """Per city: the latest full day (circle) and our prediction (open diamond, with the range
    where past tests support one)."""
    d = d.sort_values("now", ascending=False).copy()
    warned = d["state"] != "complete"
    d["label"] = d["name"] + warned.map({True: " ⚠", False: ""})
    d["now_c"], d["next_c"] = d["now"].map(colour), d["next"].map(colour)
    d["now_f"] = [c if pv.is_sensor(k) else DARK["ground"]
                  for c, k in zip(d["now_c"], d["kind"], strict=True)]  # fmt: skip
    d["said"] = [f"{pm_fmt(a)} → {pm_fmt(b)}" for a, b in zip(d["now"], d["next"], strict=True)]
    d["end"] = d[["now", "next", "hi"]].max(axis=1)
    top = max(250.0, float(d["end"].max()) * 1.02)
    y = alt.Y("label:N", sort=None, title=None,
              axis=alt.Axis(labelColor=DARK["ink"], labelFontSize=17 if ur() else 15,
                            labelFontWeight=600,
                            ticks=False, domain=False, labelPadding=12))  # fmt: skip
    x = alt.X("now:Q", title="PM2.5, µg/m³", scale=alt.Scale(domain=[0, top], nice=False),
              axis=alt.Axis(values=list(range(0, int(top) + 1, 50))))  # fmt: skip
    tips = [
        alt.Tooltip("name:N", title=t("city")),
        alt.Tooltip("now:Q", title=t("td_mode_d"), format=".0f"),
        alt.Tooltip("next:Q", title=t("td_kind_p"), format=".0f"),
    ]
    base = alt.Chart(d).encode(y=y, tooltip=tips)
    ranges = base.transform_filter("isValid(datum.lo)").mark_bar(
        height=12, color=DARK["teal"], opacity=0.32
    )
    return (
        ranges.encode(x=alt.X("lo:Q"), x2="hi:Q")
        + base.mark_circle(size=150, opacity=1, strokeWidth=2.5).encode(
            x=x, fill=alt.Fill("now_f:N", scale=None), stroke=alt.Stroke("now_c:N", scale=None)
        )
        + base.mark_point(
            shape="diamond", size=190, strokeWidth=2.5, opacity=1, fill=DARK["ground"]
        ).encode(x="next:Q", stroke=alt.Stroke("next_c:N", scale=None))
        + base.mark_text(align="left", dx=14, fontSize=15, color=DARK["ink-2"]).encode(
            x="end:Q", text="said:N"
        )
    ).properties(height=alt.Step(44 if phone else 46))


def forecast_overview(today: pd.DataFrame, latest, phone: bool) -> None:
    now = notify.today_pkt()
    day = now + timedelta(days=1)
    when = weekday_label(pd.Timestamp(day))
    title(t("td_fc"), t("td_fc_sub", when=t("banner_tomorrow"), day=when))
    if not has("forecasts_latest"):
        st.info(t("td_fc_none"))
        return
    fc = table("forecasts_latest")
    skill, ranges = (
        table(n) if has(n) else None for n in ("forecast_city_skill", "forecast_ranges")
    )
    past = {c: fr.past_results(skill, ranges, c) for c in today["city_code"]}
    d = forecast_rows(today, fc, past, day)
    if d.empty:
        st.info(t("td_fc_none"))
        return
    shown, held = d[d["state"].map(fr.public)], d[~d["state"].map(fr.public)]
    picture, words = st.columns([5, 3])
    if len(shown):
        with picture:
            chart(forecast_chart(shown, phone), dark=True)
        keys = [
            ("<i class='td-mk s'></i>", f"{t('td_mode_d')}, {day_label(latest)}"),
            ("<i class='td-mk p'></i>", t("td_fc_pred", day=day_label(pd.Timestamp(day)))),
        ]
        ranged = shown["lo"].notna().any()
        if ranged:
            keys.append(("<i class='td-rng'></i>", t("td_fc_range")))
        inner = "".join(f"<span>{mark}{esc(text)}</span>" for mark, text in keys)
        with words:
            write(f"<div class='td-key in'><div>{inner}</div></div>")
    if len(held):
        sep = "، " if ur() else ", "
        with words:
            write(
                f"<div class='td-held'>{rich(t('td_fc_held', cities=sep.join(held['name'])))}</div>"
            )
    notes = []
    if (shown["state"] != "complete").any():
        notes.append(t("td_fc_warned"))
    if len(shown) and ranged:
        notes.append(t("td_fc_norange"))
    if len(today) > len(d):
        notes.append(t("td_fc_other", n=len(today) - len(d)))
    if notes:
        with words:
            write(f"<p class='td-small'>{esc(' '.join(notes))}</p>")


# ---------------------------------------------------------------- the page


def render() -> None:
    cities = table("cities")
    daily = table("city_daily")
    latest = latest_day(daily)
    phone = is_phone()
    today = todays_cities(cities, daily, latest)
    status = city_status()
    outlook = notify.outlook(alerts())

    hero(today, outlook, status, latest, phone)
    key_figures(today)
    recent = daily[daily["local_date"] > latest - pd.Timedelta(days=30)]
    city_monitor(today, recent, status, latest, phone)
    with st.container(key="td_month"):
        title(t("ov_month"), t("ov_month_sub"))
        write(f"<div class='td-key in'><div>{level_key(ranges=False)}</div></div>")
        chart(month_chart(daily, latest, phone), dark=True)
    with st.container(key="td_alerts"):
        alert_monitor(outlook, city_names(cities), phone)
    with st.container(key="td_fc"):
        forecast_overview(today, latest, phone)
    with st.container(key="td_more_info"):
        table_view(today)
        with st.expander(t("how_title")):
            st.markdown(t("how_text"))
