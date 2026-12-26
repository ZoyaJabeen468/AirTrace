"""My city (FE-2): one city's air now and how sure that is, its past days with the forecast, the
last hours, alerts and smoke. Measured, estimated and predicted numbers each have their own mark.

The numbers and rules are those of provenance, notify and forecast_rules; this file arranges them.
The dark look is in theme_city.py, the charts in charts.py."""

from __future__ import annotations

import html

import forecast_rules as fr
import nav
import pandas as pd
import streamlit as st
from components import chart, forecast_tag, period_picker, range_bar, rich, scale, write
from dark import SHAPE, chip, esc, level_key, title
from i18n import PROVINCES_UR
from loader import alerts, city_status, has, hour_by_month, recent_hours, smoke_daily, table
from ui import (
    advice,
    band,
    city_names,
    compass,
    day_label,
    day_word,
    fresh_label,
    is_phone,
    latest_day,
    ltr,
    model_name,
    pkt,
    pm_fmt,
    prov_badge,
    source_label,
    t,
    ur,
    weekday_label,
)

from views import notify
from views.charts import hour_bars, month_hours, pm_timeline

PERIODS = [30, 90, 180, 365, 730]  # days a reader can choose for the chart


def alert_rows(outlook: pd.DataFrame, code: str) -> tuple[dict, dict]:
    """This city's smog-alert outlook by day: rows using corrected CAMS (P0-2b) and rows
    using our forecast, with the inputs that forecast was made from (P0.3)."""
    mine = outlook[outlook["city_code"] == code]
    alert_est = {r.day: r for r in mine.itertuples() if r.source == "corrected_cams"}
    alert_fc = {r["day"]: r for _, r in mine[mine["source"] == "forecast"].iterrows()}
    return alert_est, alert_fc


def forecast_note(info) -> tuple[str, str] | None:
    """P0.3 step 2: what to say under our forecast, and how loudly ("warning" or
    "caption"); None if there is no forecast of ours. Wording: i18n fc_note_*."""
    if info is None or info["display_state"] == "cams":
        return None
    state = info["display_state"]

    def given(v) -> bool:
        return not (v is None or (not isinstance(v, str) and pd.isna(v)))

    truth = info.get("truth_latest_date")
    age = info.get("truth_age_days")
    issued = info.get("issued_at_utc")
    text = t(
        f"fc_note_{state}",
        when=ltr(pkt(issued)) if given(issued) else "–",
        day=day_label(pd.Timestamp(info["issue_date"])),
        truth=day_label(pd.Timestamp(truth)) if given(truth) else "–",
        age=ltr(f"{int(age)}") if given(age) else "–",
    )
    return ("warning" if fr.public_label(state) in ("warned", "withheld") else "caption"), text


def made_line(r) -> str:
    """P0.3 step 6: when one of our forecasts was made and up to which day it had sensor
    data. Only what was recorded: "" for older forecasts, and never for CAMS, whose issue
    time we do not record."""
    if r.model == "cams":
        return ""
    parts = []
    issued, truth = getattr(r, "issued_at_utc", None), getattr(r, "truth_latest_date", None)
    if issued is not None and pd.notna(issued):
        parts.append(t("fc_made", when=pkt(issued)))
    if truth is not None and pd.notna(truth):
        parts.append(t("fc_data_to", day=day_label(pd.Timestamp(truth))))
    line = " · ".join(parts)
    return line[:1].upper() + line[1:]


def card_day(day, today) -> str:
    """The heading of a forecast card: "Tomorrow", and under it "Fri 25 Dec 2026"."""
    word, date = day_word(day, today), weekday_label(pd.Timestamp(day))
    return f"{html.escape(word)}<span class='aq-date'>{date}</span>" if word else date


def past_lines(value: float, past: dict) -> list[str]:
    """P0.3 step 5: under one of our forecasts, the range from past tests (or why there is
    none) and how far off past forecasts were, next to simply repeating the last day."""
    lines = []
    if "status" in past:
        rng = fr.past_range(value, past)
        if rng:
            lines.append(t("fc_range", lo=ltr(pm_fmt(rng[0])), hi=ltr(pm_fmt(rng[1]))))
        elif past.get("evidence") != "insufficient":  # said once, by the line below
            few = past["status"] == "too_few"
            lines.append(t("fc_range_few" if few else "fc_range_failed"))
    if past.get("evidence") == "insufficient":
        lines.append(t("fc_record_insufficient"))
    elif "evidence" in past:
        miss = t("fc_record", a=ltr(pm_fmt(past["mae"])), b=ltr(pm_fmt(past["persistence_mae"])))
        lines.append(f"{miss}: {t('fc_record_' + past['evidence'])}")
    return lines


def has_past(r, past: dict) -> bool:
    """Past tests only speak for our published forecast made from a complete day of data."""
    return r.model == "combined" and r.display_state == "complete" and r.lead_day in past


def forecast_lines(g: pd.DataFrame, past: dict | None = None, top: float = 300.0) -> str:
    """One card's lines: our forecast first (or why it is withheld), then raw CAMS. The
    first line is the big one. `top`: where the range bars of all cards end."""
    past = past or {}
    out = []
    for r in g.sort_values("model", key=lambda m: m != "cams", ascending=False).itertuples():
        name = t("fc_cams_raw") if r.model == "cams" else model_name(r.model)
        if fr.public(r.display_state):
            value = f"<b>{pm_fmt(r.predicted_pm25)}</b> {chip(r.predicted_pm25)}"
        else:  # withheld: the reason, never the number (it stays on the experts' page)
            key = "fc_line_unavailable" if r.display_state == "unavailable" else "fc_line_withheld"
            value = f"<i>{html.escape(t(key))}</i>"
        cls = "aq-fc-other" if out else "aq-fc-main"
        cls += "" if r.model == "cams" else " own"
        out.append(f"<div class='{cls}'>{html.escape(name)}: {value}</div>")
        if has_past(r, past):
            rng = fr.past_range(r.predicted_pm25, past[r.lead_day])
            if rng:
                out.append(range_bar(r.predicted_pm25, rng[0], rng[1], top))
            for line in past_lines(r.predicted_pm25, past[r.lead_day]):
                out.append(f"<div class='aq-muted'>{html.escape(line)}</div>")
    return "".join(out)


def forecast_section(
    fc: pd.DataFrame,
    code: str,
    latest,
    alert_est: dict,
    alert_fc: dict | None = None,
    past: dict | None = None,
) -> None:
    """Our forecast (the one everyone sees, by the P0.3 display rules) next to the raw
    computer estimate, plus the smog-alert estimate where the alerts use corrected CAMS,
    and (P0.3) the alert's value where it uses a forecast this page withholds. `past`: what
    past tests say about this city's forecasts, by lead day (forecast_rules.past_results)."""
    alert_fc, past = alert_fc or {}, past or {}
    rows, info = fr.city_forecast(fc, code, latest)
    if rows.empty:
        st.info(t("no_forecast"))
        return
    withheld = info is not None and not fr.public(info["display_state"])
    note, today = None, notify.today_pkt()
    days = list(rows.groupby("target_date"))
    with st.container(key="cy_days"):
        # side by side on wide screens, under each other on phones
        cols = [st.container() for _ in days] if is_phone() else st.columns(max(len(days), 2))
    top = 1.15 * max(
        [float(rows["predicted_pm25"].max())]
        + [
            (fr.past_range(r.predicted_pm25, past[r.lead_day]) or (0, 0))[1]
            for r in rows.itertuples()
            if has_past(r, past)
        ]
    )
    for col, (day, g) in zip(cols, days, strict=False):
        lines = forecast_lines(g, past, top)
        af = alert_fc.get(pd.Timestamp(day).date())
        if withheld and af is not None:  # the alert still uses it: show what, and label it
            lines += (
                f"<div class='aq-fc-other'>{html.escape(t('fc_alert_model'))}: "
                f"<b>{pm_fmt(af['pm25'])}</b> {chip(af['pm25'])}</div>"
            )
        a = alert_est.get(pd.Timestamp(day).date())
        if a is not None and pd.notna(getattr(a, "multiplier", None)):
            m = f"{a.multiplier:.2f}"
            lines += (
                f"<div class='aq-fc-other'>{html.escape(t('fc_alert_est', m=m))}: "
                f"<b>{pm_fmt(a.pm25)}</b> {chip(a.pm25)}</div>"
            )
            n = int(getattr(a, "multiplier_sensor_days", 0) or 0)
            note = t("fc_alert_note_city", m=m, s=n) if n else t("fc_alert_note_other", m=m)
        ours = (g["model"] == "combined").any()
        look = "aq-card aq-fc" if ours else "aq-card aq-fc aq-fc-cams"
        tag = forecast_tag() if ours else prov_badge("estimated")
        if not ours:
            lines += f"<div class='aq-muted'>{html.escape(t('cy_no_own'))}</div>"
        made = next((m for r in g.itertuples() if (m := made_line(r))), "")
        made = f"<div class='aq-fc-made'>{html.escape(made)}</div>" if made else ""
        col.markdown(
            f"<div class='{look}'><div class='aq-fc-head'><h3>{card_day(day, today)}"
            f"</h3>{tag}</div>{made}{lines}</div>",
            unsafe_allow_html=True,
        )
    said = forecast_note(info)
    loud = said is not None and said[0] == "warning"
    notes = [] if said is None or loud else [said[1]]
    if info is not None and info["display_state"] in ("dated", "stale"):
        notes.append(t("fc_qualifying"))
    ours = [r for r in rows.itertuples() if r.model == "combined"]
    if any(has_past(r, past) and fr.past_range(r.predicted_pm25, past[r.lead_day]) for r in ours):
        notes.append(t("fc_range_note"))
    elif past and ours and not withheld and info["display_state"] != "complete":
        notes.append(t("fc_record_not_here"))
    if withheld and (rows["model"] == "cams").any():
        notes.append(t("fc_note_cams"))
    if alert_fc:  # P0.3: the alerts use our forecast here
        about = notify.alert_note(next(iter(alert_fc.values())))
        if withheld:
            notes.append(" ".join(x for x in (t("fc_alert_kept"), about) if x))
        elif info is not None and info["display_state"] != "complete":
            notes.append(t("fc_alert_uses_this"))
    if note:
        notes.append(note)
    if loud or notes:
        with st.container(key="cy_fcnotes"):
            if loud:
                st.warning(said[1], icon=":material/warning:")
            for text in notes:
                st.caption(text)


def pick_city(cities: pd.DataFrame) -> str:
    names = city_names(cities)
    codes = list(cities["city_code"])
    default = st.session_state.get("city", "LHE")
    code = st.selectbox(
        t("choose_city"),
        codes,
        index=codes.index(default) if default in codes else 0,
        format_func=names.get,
    )
    st.session_state["city"] = code
    return code


def page_top(updated: str) -> None:
    """The city's name, which day the numbers are from, and the list to change the city (called by
    frame.py, so that it stands above the smog strip)."""
    cities = table("cities")
    with st.container(key="cy_head", horizontal=True, vertical_alignment="center"):
        head = st.container(width="stretch")
        code = pick_city(cities)
        province = cities.set_index("city_code").loc[code, "province"]
        province = PROVINCES_UR.get(province, province) if ur() else province
        when = t("ov_when", day=weekday_label(latest_day(table("city_daily"))))
        with head:
            write(
                f"<div class='td-head'><h1>{esc(city_names(cities)[code])}</h1>"
                f"<div><p>{esc(province)} · {esc(when)} · {rich(updated)}</p>"
                f"<p>{esc(t('disclaimer'))}</p></div></div>"
            )


def provenance_warnings(row: pd.DataFrame, kind: str) -> None:
    """P0-2: said loudly when the headline is not a plain sensor measurement."""
    if not len(row) or "hours_ground" not in row.columns:
        return
    r = row.iloc[0]
    ground, said = int(r["hours_ground"]), []
    if r.get("sensor_check") == "sensors_disagree":  # P0-2b
        hours = int(r.get("hours_sensors_disagree", 0) or 0)
        said.append((t("city_disagree_warn", h=hours, n=ground), ":material/warning:"))
    if kind == "estimated":
        said.append((t("city_estimate_warn"), ":material/warning:"))
    elif kind == "mixed":
        said.append((t("city_mixed_warn", h=ground, n=day_hours(r)), ":material/contrast:"))
    if said:
        with st.container(key="cy_warn"):
            for text, icon in said:
                st.warning(text, icon=icon)


def day_hours(r) -> int:
    return int(round(float(r.get("completeness", 0) or 0) * 24)) or int(
        r.get("hours_with_pm25", 0) or 0
    )


def about_number(row: pd.DataFrame, kind: str, src, st_row, week, cams) -> str:
    """P0-2: where the headline comes from, how many sensors stand behind it, how fresh; and next
    to it the week's average and the computer estimate on its own."""
    rows, notes = [(t("source"), source_label(src), "")], []
    if len(row) and "hours_ground" in row.columns:
        r = row.iloc[0]
        rows.append((t("cov_measured"), t("n_of_m", n=int(r["hours_ground"]), m=day_hours(r)), ""))
        limited = int(r.get("hours_sensors_limited", 0) or 0)
        if limited and kind != "estimated":
            notes.append(t("city_limited", h=limited))
    if st_row is not None:
        reporting, active = (int(st_row[c]) for c in ("sensors_reporting_24h", "sensors_active_7d"))
        many = t("n_of_m", n=reporting, m=max(active, reporting))
        rows.append((t("sensors_reporting"), many, ""))
        last = st_row["last_sensor_reading_utc"]
        newest = t("ct_none_week") if pd.isna(last) else f"{ltr(pkt(last))} · {fresh_label(last)}"
        rows.append((t("ct_newest"), newest, ""))
    elif len(row) and pd.notna(row["sensors_reporting"].iloc[0]):  # data from before P0-2
        rows.append((t("sensors_reporting"), str(int(row["sensors_reporting"].iloc[0])), ""))
    rows.append((t("avg_7d"), ltr(f"{pm_fmt(week)} µg/m³"), ""))
    rows.append((t("ct_cams"), ltr(f"{pm_fmt(cams)} µg/m³"), t("ct_cams_note")))
    if kind == "calibrated":
        notes.append(t("calibrated_note"))
    cells = "".join(
        f"<div><dt>{esc(k)}</dt><dd>{esc(v)}</dd>" + (f"<p>{esc(n)}</p>" if n else "") + "</div>"
        for k, v, n in rows
    )
    said = f"<p class='td-small'>{esc(' '.join(notes))}</p>" if notes else ""
    return f"<div class='cy-about'><h2>{esc(t('ct_about'))}</h2><dl>{cells}</dl>{said}</div>"


def reading(pm, kind: str, check, latest) -> str:
    """The headline: the number, its level, what kind of number it is, and where it stands."""
    two = check == "sensors_disagree"
    warn = f"<p class='src td-warn'>{esc(t('prov_disagree_chip'))}</p>" if two else ""
    return (
        f"<div class='cy-now'><p class='k'>{esc(t('ct_average', day=day_label(latest)))}</p>"
        f"<div class='n'><p class='v'>{pm_fmt(pm)} <small dir='ltr'>µg/m³</small></p>"
        f"<div><p class='lv'>{chip(pm)}</p><p class='src'><i class='td-mk {SHAPE.get(kind, 'n')}'>"
        f"</i>{esc(t('prov_' + kind))}</p>{warn}</div></div>{scale(pm)}</div>"
    )


def who_line(pm) -> str:
    """The day against the WHO's daily guideline (15 µg/m³)."""
    if pm is None or pd.isna(pm):
        return ""
    if pm <= 15:
        return t("cy_who_under")
    x = f"{pm / 15:.0f}"
    return t("cy_who_over") if x == "1" else t("cy_who", x=ltr(x))


def now_section(pm, kind: str, check, latest) -> None:
    with st.container(key="cy_now"):
        left, right = st.columns([27, 20])
        with left:
            write(reading(pm, kind, check, latest))
        with right:
            write(
                f"<div class='cy-do'><h2>{esc(t('advice'))}</h2><p>{esc(advice(pm))}</p>"
                f"<p class='who'>{rich(who_line(pm))}</p></div>"
            )
            st.page_link(nav.PAGES["health"], label=t("cy_health"))


def fact_rows(rows: list[tuple[str, str, bool]]) -> str:
    """Label and value on one line each; the value is ready HTML, True = say it as a warning."""
    return (
        "<dl class='cy-facts'>"
        + "".join(
            f"<div><dt>{esc(k)}</dt><dd{' class=td-warn' if warn else ''}>{v}</dd></div>"
            for k, v, warn in rows
        )
        + "</dl>"
    )


def smoke_section(code: str, latest) -> None:
    title(t("smoke_today"), t("ct_smoke_sub"))
    attr = smoke_daily()
    a = attr[(attr["city_code"] == code) & (attr["local_date"] == latest)]
    if a.empty:
        st.info(t("no_data"))
        return
    r = a.iloc[0]
    score = ltr(f"{float(r['smoke_risk_score']):.0f} / 100")
    rows = [
        (t("band"), esc(band(str(r["smoke_risk_band"]))), False),
        (t("attr_score"), score, False),
        (t("upwind_fires"), f"{int(r['upwind_fires_48h'])}", False),
        (t("wind_from"), esc(compass(r["wind_from_deg_48h"])), False),
    ]
    write(fact_rows(rows))


def alerts_section(mine: pd.DataFrame) -> None:
    """What the smog alerts use for this city, and where to get them."""
    title(t("ct_alerts"), t("ct_alerts_sub"))
    if mine.empty:
        st.info(t("ct_alerts_none"))
    else:
        rows, last = [], None
        for r in mine.sort_values("day").itertuples():
            why, warn = notify.basis_words(r)
            if last not in (None, (why, warn)):  # another basis: say the one of the days above
                rows.append((t("al_basis"), esc(last[0]), last[1]))
            rows.append((notify.when(r.day), f"<b>{pm_fmt(r.pm25)}</b>{chip(r.pm25)}", False))
            last = (why, warn)
        rows.append((t("al_basis"), esc(last[0]), last[1]))
        write(fact_rows(rows))
    st.page_link(nav.PAGES["notify"], label=t("banner_link"), icon=":material/notifications:")


def days_ahead(fc: pd.DataFrame, code: str, latest, past: dict) -> pd.DataFrame:
    """The coming days for the chart, by the same rules as the cards: our prediction where it may
    be shown (with its range where past tests support one), else the raw computer estimate."""
    rows, _ = fr.city_forecast(fc, code, latest)
    out = []
    for day, g in rows.groupby("target_date"):
        ours = [r for r in g.itertuples() if r.model != "cams" and fr.public(r.display_state)]
        cams = [r for r in g.itertuples() if r.model == "cams"]
        r = next(iter(ours or cams), None)
        if r is None or pd.Timestamp(day) <= pd.Timestamp(latest):
            continue
        rng = fr.past_range(r.predicted_pm25, past[r.lead_day]) if has_past(r, past) else None
        lo, hi = rng or (None, None)
        raw = cams[0].predicted_pm25 if cams else None
        out.append((day, r.predicted_pm25, lo, hi, bool(ours), raw))
    out = pd.DataFrame(out, columns=["day", "pm", "lo", "hi", "own", "cams"])
    return out.astype(dict.fromkeys(["pm", "lo", "hi", "cams"], "float64") | {"own": "bool"})


def trend_section(mine: pd.DataFrame, latest, ahead: pd.DataFrame, phone: bool) -> None:
    with st.container(key="cy_trend"):
        with st.container(key="cy_trendhead", horizontal=True):
            with st.container(width="stretch"):
                title(t("cy_trend"), t("cy_trend_sub"))
            with st.container(key="cy_period", width="content"):
                days = period_picker("trend_days", PERIODS, 30 if phone else 90)
        start = latest - pd.Timedelta(days=days - 1)
        d = mine[(mine["local_date"] >= start) & (mine["local_date"] <= latest)]
        chart(pm_timeline(d, start, latest, ahead, phone), dark=True)
        marks = [("<i class='td-mk s'></i>", "td_kind_s")]
        kinds = set(d["pm25_provenance"])
        marks += [("<i class='td-mk m'></i>", "kind_mixed")] * ("mixed" in kinds)
        marks += [("<i class='td-mk e'></i>", "kind_estimated")] * ("estimated" in kinds)
        marks += [("<i class='cy-dash'></i>", "ct_cams")]
        marks += [("<i class='td-mk p'></i>", "td_kind_p")] * bool(ahead["own"].any())
        marks += [("<i class='td-rng'></i>", "td_fc_range")] * bool(ahead["lo"].notna().any())
        marks += [("<i class='td-mk e'></i>", "cy_key_raw")] * bool((~ahead["own"]).any())
        words = "".join(f"<span>{mark}{esc(t(key))}</span>" for mark, key in marks)
        write(f"<div class='td-key in'><div>{level_key()}</div><div>{words}</div></div>")


def hours_section(code: str, phone: bool) -> None:
    h = recent_hours()
    h = h[h["city_code"] == code]
    title(t("cy_hours"), t("cy_hours_sub", n=len(h)))
    if h["pm25"].notna().any():
        chart(hour_bars(h, phone), dark=True)
    else:
        st.info(t("no_data"))


def render() -> None:
    daily = table("city_daily")
    code, phone = st.session_state.get("city", "LHE"), is_phone()
    latest = latest_day(daily)
    mine = daily[daily["city_code"] == code]
    row = mine[mine["local_date"] == latest]
    pm = float(row["pm25_best_mean"].iloc[0]) if len(row) else None
    cams = row["pm25_mean"].iloc[0] if len(row) else None
    src = row["pm25_best_source"].iloc[0] if len(row) else None
    kind = row["pm25_provenance"].iloc[0] if len(row) else "unavailable"
    check = row["sensor_check"].iloc[0] if len(row) else None
    status = city_status()
    st_row = status.loc[code] if status is not None and code in status.index else None
    week = mine[mine["local_date"] > latest - pd.Timedelta(days=7)]["pm25_best_mean"].mean()
    fc = table("forecasts_latest") if has("forecasts_latest") else pd.DataFrame()
    outlook = notify.outlook(alerts())
    skill, ranges = (
        table(n) if has(n) else None for n in ("forecast_city_skill", "forecast_ranges")
    )
    past = fr.past_results(skill, ranges, code)

    now_section(pm, kind, check, latest)
    provenance_warnings(row, kind)

    def about() -> None:
        with st.container(key="cy_about"):
            write(about_number(row, kind, src, st_row, week, cams))

    def forecast() -> None:
        # P0-2b: where the smog alerts use corrected CAMS (no forecast of our own), show that
        # value too, named for what it is, so the page and the alert never disagree silently
        with st.container(key="cy_fc"):
            title(t("next_days"), t("cy_fc_sub"))
            forecast_section(fc, code, latest, *alert_rows(outlook, code), past)

    def trend() -> None:
        trend_section(mine, latest, days_ahead(fc, code, latest, past), phone)

    # on a phone the coming days come first, the details about the number later
    for part in (forecast, trend, about) if phone else (about, trend, forecast):
        part()
    with st.container(key="cy_more"):
        hours, worst = st.columns(2)
        with hours:
            hours_section(code, phone)
        with worst:
            title(t("heatmap_title"), t("heatmap_caption"))
            hm = hour_by_month()
            chart(month_hours(hm[hm["city_code"] == code], phone), dark=True)
        mine_alerts, smoke = st.columns(2)
        with mine_alerts:
            alerts_section(outlook[outlook["city_code"] == code])
        with smoke:
            smoke_section(code, latest)
