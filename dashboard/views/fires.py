"""Smoke from fires (FE-2, Fix 3): hotspots, today's upwind smoke risk, its history and limits."""

from __future__ import annotations

import re

import expert as ex
import numpy as np
import pandas as pd
import streamlit as st
from components import chart, rich, write
from dark import SHAPE, chip, esc, swatch, title
from loader import has, smoke_daily, table
from ui import (
    band,
    city_names,
    compass,
    day_label,
    is_phone,
    lang,
    latest_day,
    ltr,
    pkt,
    pm_fmt,
    t,
    ur,
)

from views.charts import smoke_bars
from views.smoke_map import deck

SEASON = "Oct-Nov (rice stubble)"
SIGNS = (("s", "td_kind_s"), ("m", "kind_mixed"), ("e", "kind_estimated"))
HISTORY = 120  # days


def arrow(deg) -> str:
    """A small arrow the way the wind blows; the words beside it say where it comes from."""
    if pd.isna(deg):
        return ""
    return (
        "<svg class='sm-arrow' aria-hidden='true' width='18' height='18' viewBox='0 0 20 20' "
        f"style='transform:rotate({float(deg):.0f}deg)'><path d='M10 2V17M5 12l5 5 5-5'></path>"
        "</svg>"
    )


def meter(score) -> str:
    width = 0 if pd.isna(score) else min(max(float(score), 0), 100)
    return f"<span class='sm-meter' aria-hidden='true'><i style='width:{width:.0f}%'></i></span>"


def source_sign(sign) -> str:
    """Where a PM2.5 value comes from; nothing if that is not known."""
    said = dict(SIGNS).get(sign)
    if not said:
        return ""
    words = esc(t(said))
    return f"<i class='td-mk {sign}' role='img' aria-label='{words}' title='{words}'></i>"


def whole(value) -> str:
    return "–" if pd.isna(value) else f"{value:.0f}"


def smoke_today(attr: pd.DataFrame, daily: pd.DataFrame, names: dict, latest) -> pd.DataFrame:
    """One row per city for the newest full day, worst first. The PM2.5 beside the risk gets the
    sign of its source only where it is the very number the rest of the site shows."""
    d = attr[attr["local_date"] == latest].copy()
    ours = daily[daily["local_date"] == latest].set_index("city_code")
    same = np.isclose(
        d["pm25_best_mean"].astype(float),
        d["city_code"].map(ours["pm25_best_mean"]).astype(float),
        atol=0.5,
    )
    kind = d["city_code"].map(ours["pm25_provenance"]).map(SHAPE)
    d["sign"] = kind.where(same, None)
    d["name"] = d["city_code"].map(names)
    return d.sort_values(["smoke_risk_score", "name"], ascending=[False, True])


def fire_points(fires: pd.DataFrame) -> pd.DataFrame:
    """Where each fire is, and the three lines of its box: what it is, when, how hot and certain."""
    dots = fires[["lat", "lon"]].copy()
    # satellites pass only a few times a day: each time is put into words once
    when = {ts: pkt(ts) for ts in fires["acq_ts_utc"].unique()}
    sure = {
        c: t("fr_conf_" + c) if c in ("low", "nominal", "high") else str(c)
        for c in fires["confidence"].unique()
    }
    dots["name"] = t("fr_fire")
    dots["line1"] = fires["acq_ts_utc"].map(when)
    dots["line2"] = [
        f"{ltr(f'{mw:.0f} MW')} · {sure[c]}"
        for mw, c in zip(fires["frp_mw"], fires["confidence"], strict=True)
    ]
    return dots


def city_points(cities: pd.DataFrame, today: pd.DataFrame, names: dict) -> pd.DataFrame:
    """Every city, also one without a risk score today (its circle then says –)."""
    rows = today.set_index("city_code")
    c = cities[["city_code", "lat", "lon"]].copy()
    score = c["city_code"].map(rows["smoke_risk_score"])
    risk = c["city_code"].map(rows["smoke_risk_band"])
    c["score"] = score.map(whole)
    c["wind"] = c["city_code"].map(rows["wind_from_deg_48h"])
    c["name"] = c["city_code"].map(names)
    c["line1"] = t("attr_score") + ": " + c["score"]
    c["line2"] = [t("no_data") if pd.isna(b) else band(str(b)) for b in risk]
    return c


def chosen_city(codes: list[str]) -> str:
    """The city in the panel and in the history. A press on the map counts once, so the lists can
    still change the city afterwards."""
    state = st.session_state.get("sm_deck")
    hit = state["selection"]["objects"].get("cities", []) if state else []
    pressed = hit[0]["city_code"] if hit else None
    if pressed != st.session_state.get("sm_pressed"):
        st.session_state["sm_pressed"] = pressed
        if pressed:
            st.session_state["fire_city"] = pressed
    start = st.session_state.get("fire_city") or st.session_state.get("city", "LHE")
    return start if start in codes else codes[0]


def _pick(key: str) -> None:
    st.session_state["fire_city"] = st.session_state[key]


def city_list(place: str, word: str, code: str, names: dict) -> None:
    codes = sorted(names, key=names.get)
    # the chosen city is part of the key: a press on the map then shows in the lists as well
    key = f"sm_{place}_{code}_{lang()}"
    st.selectbox(
        t(word),
        codes,
        index=codes.index(code),
        format_func=names.get,
        key=key,
        on_change=_pick,
        args=(key,),
    )


def city_panel(row: pd.Series | None) -> None:
    if row is None:
        write(f"<p class='ex-said'>{esc(t('no_data'))}</p>")
        return
    pm = row["pm25_best_mean"]
    facts = [
        ("upwind_fires", f"<b>{whole(row['upwind_fires_48h'])}</b>"),
        ("all_fires", f"<b>{whole(row['fires_last_48h'])}</b>"),
        ("wind_from", arrow(row["wind_from_deg_48h"]) + esc(compass(row["wind_from_deg_48h"]))),
        ("pm25", f"<b>{pm_fmt(pm)}</b>{source_sign(row['sign'])}{swatch(pm)}"),
    ]
    cells = "".join(f"<div><dt>{esc(t(k))}</dt><dd>{v}</dd></div>" for k, v in facts)
    write(
        f"<div class='sm-now'><p>{esc(t('attr_score'))}</p>"
        f"<p class='v'><b>{whole(row['smoke_risk_score'])}</b>"
        f"<span>{esc(band(str(row['smoke_risk_band'])))}</span></p>"
        f"{meter(row['smoke_risk_score'])}<dl>{cells}</dl></div>"
    )


def risk_tables(today: pd.DataFrame) -> str:
    """All cities, worst first, one table per risk band."""
    cols = [("city", ""), ("score_0_100", "plot"), ("upwind_fires", "n"), ("all_fires", "n"),
            ("wind_from", "wide"), ("pm25", "wide")]  # fmt: skip
    head = [(esc(t(k)), kind) for k, kind in cols]
    out = ""
    for name in today["smoke_risk_band"].drop_duplicates():
        g = today[today["smoke_risk_band"] == name]
        rows = []
        for r in g.to_dict("records"):
            pm, deg = r["pm25_best_mean"], r["wind_from_deg_48h"]
            score = r["smoke_risk_score"]
            rows.append(
                [
                    esc(r["name"]),
                    f"<span class='sm-score'><b>{whole(score)}</b>{meter(score)}</span>",
                    f"<b>{whole(r['upwind_fires_48h'])}</b>",
                    whole(r["fires_last_48h"]),
                    f"<span class='sm-wind'>{arrow(deg)}{esc(compass(deg))}</span>",
                    f"<span class='sm-pm'><b>{pm_fmt(pm)}</b>{source_sign(r['sign'])}"
                    f"{chip(pm)}</span>",
                ]
            )
        risk = band(str(name))
        out += ex.group("", t("sm_risk", band=risk if ur() else risk.lower()), len(g))
        out += ex.grid(head, rows, "ex-smoke")
    # on phones, right after "Fires in the wind's path", the short heading says enough
    return out.replace(f"data-k='{esc(t('all_fires'))}'", f"data-k='{esc(t('sm_near'))}'")


def sortable_table(today: pd.DataFrame) -> None:
    """The same rows as a table that can be sorted, searched and downloaded."""
    with st.expander(t("ov_table")):
        cols = ["name", "smoke_risk_score", "smoke_risk_band", "upwind_fires_48h",
                "fires_last_48h", "wind_from_deg_48h", "pm25_best_mean"]  # fmt: skip
        st.dataframe(
            today[cols].assign(
                smoke_risk_band=today["smoke_risk_band"].map(band),
                wind_from_deg_48h=today["wind_from_deg_48h"].map(compass),
            ),
            hide_index=True,
            row_height=42,
            column_config={
                "name": st.column_config.TextColumn(t("city"), pinned=True),
                "smoke_risk_score": st.column_config.ProgressColumn(
                    t("score_0_100"), min_value=0, max_value=100, format="%.0f"
                ),
                "smoke_risk_band": t("band"),
                "upwind_fires_48h": t("upwind_fires"),
                "fires_last_48h": t("all_fires"),
                "wind_from_deg_48h": t("wind_from"),
                "pm25_best_mean": st.column_config.NumberColumn(t("pm25"), format="%.0f"),
            },
        )


def history(attr: pd.DataFrame, code: str, names: dict, latest, phone: bool) -> None:
    with st.container(key="ex_sm_history"):
        with st.container(key="sm_histhead", horizontal=True):
            with st.container(width="stretch"):
                title(t("fr_history"), t("fr_history_sub"))
            with st.container(key="sm_histpick", width="content"):
                city_list("history", "city_history", code, names)
        start = latest - pd.Timedelta(days=HISTORY - 1)
        dates = pd.to_datetime(attr["local_date"])
        h = attr[(attr["city_code"] == code) & (dates >= start) & (dates <= latest)]
        now = h[pd.to_datetime(h["local_date"]) == latest]
        if len(now):
            r = now.iloc[0]
            pm = r["pm25_best_mean"]
            write(
                f"<p class='sm-day'><b>{esc(day_label(latest))}</b>"
                f"<span>{esc(t('attr_score'))}: <b>{whole(r['smoke_risk_score'])}</b></span>"
                f"<span>{esc(t('upwind_fires'))}: <b>{whole(r['upwind_fires_48h'])}</b></span>"
                f"<span>{esc(t('pm25'))}: <b>{pm_fmt(pm)}</b>{swatch(pm)}</span></p>"
            )
        chart(smoke_bars(h, start, latest, phone), dark=True)


def evidence_bars(low: float, high: float) -> str:
    """The two averages of the first paragraph as bars from zero."""
    top = max(low, high)
    rows = "".join(
        f"<div><span>{esc(t(word))}</span><b>{v:.0f}</b>"
        f"<i class='{cls}' style='width:{v / top * 100:.0f}%'></i></div>"
        for word, v, cls in (("sm_no_smoke", low, "q"), ("sm_smoky", high, ""))
    )
    return f"<div class='sm-two'>{rows}<p>{esc(t('sm_avg_note'))}</p></div>"


def evidence_cities(pos: int, n: int) -> str:
    """One square per city, filled where smoke adds something."""
    cells = "<i class='y'></i>" * pos + "<i></i>" * (n - pos)
    return (
        f"<div class='sm-cities'><div aria-hidden='true'>{cells}</div>"
        f"<p>{esc(t('sm_adds', pos=pos, n=n))}</p></div>"
    )


def limits() -> None:
    """What past years say about this score, and what it cannot see."""
    if not has("smoke_vs_pm25"):
        return
    rel = table("smoke_vs_pm25")
    rel = rel[rel["season"] == SEASON]
    everyone, cities = rel[rel["city_code"] == "ALL"], rel[rel["city_code"] != "ALL"]
    if everyone.empty or cities.empty:
        return
    r = everyone.iloc[0]
    beyond = cities["corr_load_beyond_today"].dropna()
    low, high = r["next_pm25_no_smoke"], r["next_pm25_high_very_high"]
    pos, n = int((beyond > 0).sum()), len(beyond)
    text = t(
        "limits_text",
        low=f"{low:.0f}",
        high=f"{high:.0f}",
        beyond=f"{beyond.median():.2f}",
        pos=pos,
        n=n,
    )
    drawn = [evidence_bars(low, high), evidence_cities(pos, n), ""]
    parts = ""
    for para, below in zip(text.split("\n\n"), drawn, strict=True):
        name, words = re.match(r"\*\*(.+?)\*\*\s*(.+)", para, re.S).groups()
        words = words[0].upper() + words[1:]  # its heading now stands above it
        parts += f"<div><h3>{esc(name.rstrip('.:۔'))}</h3><p>{rich(words)}</p>{below}</div>"
    with st.container(key="ex_sm_limits"):
        title(t("limits_title"))
        write(f"<div class='sm-limits'>{parts}</div>")


@st.fragment
def explore(cities, names: dict, fires, attr, today, latest) -> None:
    """Map, table and history. A fragment: choosing a city redraws only this part."""
    phone = is_phone()
    code = chosen_city(list(names))
    with st.container(key="ex_sm_map"):
        title(t("fires_title"), t("fires_caption"))
        left, right = st.columns([2.2, 1])
        with left, st.container(key="td_map"):  # the look of the Today map
            st.pydeck_chart(
                deck(fire_points(fires), city_points(cities, today, names), code, phone, ur()),
                height="stretch",
                on_select="rerun",
                selection_mode="single-object",
                key="sm_deck",
                alt=t("fires_title"),
            )
        with right, st.container(key="sm_panel"):
            city_list("map", "city", code, names)
            mine = today[today["city_code"] == code]
            city_panel(mine.iloc[0] if len(mine) else None)

    with st.container(key="ex_sm_risk"):
        title(t("attr_title"), t("attr_caption"))
        if today.empty:
            write(f"<p class='ex-said'>{esc(t('no_data'))}</p>")
        else:
            write(risk_tables(today))
            signs = "".join(f"<span><i class='td-mk {c}'></i>{esc(t(k))}</span>" for c, k in SIGNS)
            write(f"<div class='td-key in'><span>{esc(t('pm25'))}:</span>{signs}</div>")
            sortable_table(today)
    history(attr, code, names, latest, phone)


def page_top(updated: str) -> None:
    ex.head(t("page_fires"), updated)


def render() -> None:
    cities = table("cities")
    names = city_names(cities)
    daily = table("city_daily")
    latest = latest_day(daily)
    fires = table("fires_recent")
    attr = smoke_daily()
    today = smoke_today(attr, daily, names, latest)

    write(f"<div class='ex-intro'><p>{rich(t('fr_intro'))}</p></div>")
    ex.figures(
        [
            (t("detections"), f"{len(fires):,}", t("fr_period")),
            (t("high_conf"), f"{(fires['confidence'] == 'high').sum():,}", t("fr_high_note")),
            (t("fire_power"), ltr(f"{fires['frp_mw'].sum() / 1000:,.0f} GW"), None),
        ]
    )
    explore(cities, names, fires, attr, today, latest)
    limits()
