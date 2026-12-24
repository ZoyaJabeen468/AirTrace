"""City detail: the air now and how sure that is, forecast, alerts, trend, smoke and the
hour-of-day chart. Measured, estimated and predicted numbers each have their own look."""

from __future__ import annotations

import html

import altair as alt
import forecast_rules as fr
import nav
import pandas as pd
import streamlit as st
from components import (
    chart,
    facts,
    forecast_tag,
    legend,
    meter,
    page_header,
    period_picker,
    range_bar,
    scale,
    section,
    stats,
    write,
)
from i18n import MONTHS_UR
from loader import alerts, city_status, has, hour_by_month, smoke_daily, table
from style import FIRE, HEAT
from ui import (
    advice,
    badge,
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
from views.charts import pm_trend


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
            value = f"<b>{pm_fmt(r.predicted_pm25)}</b> {badge(r.predicted_pm25)}"
        else:  # withheld: the reason, never the number (it stays on the experts' page)
            key = "fc_line_unavailable" if r.display_state == "unavailable" else "fc_line_withheld"
            value = f"<i>{html.escape(t(key))}</i>"
        cls = "aq-fc-other" if out else "aq-fc-main"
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
                f"<b>{pm_fmt(af['pm25'])}</b> {badge(af['pm25'])}</div>"
            )
        a = alert_est.get(pd.Timestamp(day).date())
        if a is not None and pd.notna(getattr(a, "multiplier", None)):
            m = f"{a.multiplier:.2f}"
            lines += (
                f"<div class='aq-fc-other'>{html.escape(t('fc_alert_est', m=m))}: "
                f"<b>{pm_fmt(a.pm25)}</b> {badge(a.pm25)}</div>"
            )
            days = int(getattr(a, "multiplier_sensor_days", 0) or 0)
            note = t("fc_alert_note_city", m=m, s=days) if days else t("fc_alert_note_other", m=m)
        ours = (g["model"] == "combined").any()
        look = "aq-card aq-fc" if ours else "aq-card aq-fc aq-fc-cams"
        tag = forecast_tag() if ours else prov_badge("estimated")
        made = next((m for r in g.itertuples() if (m := made_line(r))), "")
        made = f"<div class='aq-fc-made'>{html.escape(made)}</div>" if made else ""
        col.markdown(
            f"<div class='{look}'><div class='aq-fc-head'><h3>{card_day(day, today)}"
            f"</h3>{tag}</div>{made}{lines}</div>",
            unsafe_allow_html=True,
        )
    said = forecast_note(info)
    if said:
        kind, text = said
        if kind == "warning":
            st.warning(text, icon="⚠️")
        else:
            st.caption(text)
    if info is not None and info["display_state"] in ("dated", "stale"):
        st.caption(t("fc_qualifying"))
    ours = [r for r in rows.itertuples() if r.model == "combined"]
    if any(has_past(r, past) and fr.past_range(r.predicted_pm25, past[r.lead_day]) for r in ours):
        st.caption(t("fc_range_note"))
    elif past and ours and not withheld and info["display_state"] != "complete":
        st.caption(t("fc_record_not_here"))
    if withheld and (rows["model"] == "cams").any():
        st.caption(t("fc_note_cams"))
    if alert_fc:  # P0.3: the alerts use our forecast here
        first = next(iter(alert_fc.values()))
        said = notify.alert_note(first)
        if withheld:
            st.caption(" ".join(x for x in (t("fc_alert_kept"), said) if x))
        elif info is not None and info["display_state"] != "complete":
            st.caption(t("fc_alert_uses_this"))
    if note:
        st.caption(note)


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


def provenance_warnings(row: pd.DataFrame, kind: str) -> None:
    """P0-2: said loudly when the headline is not a plain sensor measurement."""
    if not len(row) or "hours_ground" not in row.columns:
        return
    r = row.iloc[0]
    ground = int(r["hours_ground"])
    if r.get("sensor_check") == "sensors_disagree":  # P0-2b
        st.warning(
            t("city_disagree_warn", h=int(r.get("hours_sensors_disagree", 0) or 0), n=ground),
            icon=":material/warning:",
        )
    if kind == "estimated":
        st.warning(t("city_estimate_warn"), icon=":material/warning:")
    elif kind == "mixed":
        st.warning(t("city_mixed_warn", h=ground, n=day_hours(r)), icon=":material/contrast:")


def day_hours(r) -> int:
    return int(round(float(r.get("completeness", 0) or 0) * 24)) or int(
        r.get("hours_with_pm25", 0) or 0
    )


def about_number(row: pd.DataFrame, kind: str, src, st_row) -> str:
    """P0-2: where the headline comes from, how many sensors stand behind it, how fresh."""
    rows, notes = [(t("source"), source_label(src))], []
    if len(row) and "hours_ground" in row.columns:
        r = row.iloc[0]
        rows.append((t("cov_measured"), t("n_of_m", n=int(r["hours_ground"]), m=day_hours(r))))
        limited = int(r.get("hours_sensors_limited", 0) or 0)
        if limited and kind != "estimated":
            notes.append(t("city_limited", h=limited))
    if st_row is not None:
        reporting, active = (int(st_row[c]) for c in ("sensors_reporting_24h", "sensors_active_7d"))
        rows.append((t("sensors_reporting"), t("n_of_m", n=reporting, m=max(active, reporting))))
        last = st_row["last_sensor_reading_utc"]
        newest = t("ct_none_week") if pd.isna(last) else f"{ltr(pkt(last))} · {fresh_label(last)}"
        rows.append((t("ct_newest"), newest))
    elif len(row) and pd.notna(row["sensors_reporting"].iloc[0]):  # data from before P0-2
        rows.append((t("sensors_reporting"), str(int(row["sensors_reporting"].iloc[0]))))
    if kind == "calibrated":
        notes.append(t("calibrated_note"))
    said = f"<p class='aq-muted'>{html.escape(' '.join(notes))}</p>" if notes else ""
    return f"<div class='aq-card'><h3>{html.escape(t('ct_about'))}</h3>{facts(rows)}{said}</div>"


def reading_card(pm, kind: str, check, latest) -> str:
    """The headline: the number, its level, what kind of number it is and what to do."""
    chip = (
        f"<span class='aq-prov aq-prov-mixed'>{html.escape(t('prov_disagree_chip'))}</span>"
        if check == "sensors_disagree"
        else ""
    )
    return (
        f"<div class='aq-card'><div class='aq-muted'>"
        f"{html.escape(t('ct_average', day=day_label(latest)))}</div>"
        f"<div class='aq-big'>{pm_fmt(pm)} <span class='aq-unit'>µg/m³</span></div>"
        f"<div class='aq-tags'>{badge(pm, big=True)}{prov_badge(kind)}{chip}</div>{scale(pm)}"
        f"<div class='aq-do'><b>{html.escape(t('advice'))}:</b> {html.escape(advice(pm))}</div>"
        "</div>"
    )


def smoke_section(code: str, latest) -> None:
    section(t("smoke_today"), t("ct_smoke_sub"))
    attr = smoke_daily()
    a = attr[(attr["city_code"] == code) & (attr["local_date"] == latest)]
    if a.empty:
        st.info(t("no_data"))
        return
    r = a.iloc[0]
    score = float(r["smoke_risk_score"])
    rows = [
        (t("attr_score"), ltr(f"{score:.0f} / 100")),
        (t("upwind_fires"), f"{int(r['upwind_fires_48h'])}"),
        (t("wind_from"), compass(r["wind_from_deg_48h"])),
    ]
    write(
        f"<div class='aq-card'><h3>{html.escape(t('band'))}: "
        f"{html.escape(band(str(r['smoke_risk_band'])))}</h3>{meter(score, FIRE)}"
        f"{facts(rows)}</div>"
    )


def alerts_section(mine: pd.DataFrame) -> None:
    """What the smog alerts use for this city, and where to get them."""
    section(t("ct_alerts"), t("ct_alerts_sub"))
    if mine.empty:
        st.info(t("ct_alerts_none"))
    else:
        write(notify.city_outlook(mine))
    st.page_link(nav.PAGES["notify"], label=t("banner_link"), icon=":material/notifications:")


def hours_chart(code: str) -> alt.Chart:
    """Average PM2.5 by hour of the day (across) and month (down)."""
    hm = hour_by_month()
    hm = hm[hm["city_code"] == code].copy()
    months = sorted(hm["month"].unique())
    label = {
        m: (f"{MONTHS_UR[m.month - 1]} {m.year}" if ur() else m.strftime("%b %Y"))
        for m in map(pd.Timestamp, months)
    }
    hm["label"] = hm["month"].map(lambda m: label[pd.Timestamp(m)])
    order = [label[pd.Timestamp(m)] for m in months]
    return (
        alt.Chart(hm)
        .mark_rect(stroke="#ffffff", strokeWidth=1.5)
        .encode(
            x=alt.X(
                "local_hour:O",
                title=t("hour"),
                # every 3rd hour on phones so the labels don't collide (Altair rejects
                # values=None, so the argument is only passed on phones)
                axis=alt.Axis(
                    labelAngle=0, **({"values": list(range(0, 24, 3))} if is_phone() else {})
                ),
            ),
            y=alt.Y("label:O", title=None, sort=order, axis=alt.Axis(labelOverlap=False)),
            color=alt.Color(
                "pm25:Q",
                title=t("pm25_axis"),
                scale=alt.Scale(range=HEAT),  # sequential: one hue, light to dark
                legend=alt.Legend(orient="top", gradientLength=180, gradientThickness=10),
            ),
            tooltip=[
                alt.Tooltip("label:O", title=t("month")),
                alt.Tooltip("local_hour:O", title=t("hour")),
                alt.Tooltip("pm25:Q", format=".0f", title=t("pm25")),
            ],
        )
        .properties(height=max(240, 26 * len(order)))
    )


def render() -> None:
    cities = table("cities")
    daily = table("city_daily")
    names = city_names(cities)
    head, pick = st.columns([3, 1], vertical_alignment="bottom")
    with pick:
        code = pick_city(cities)
    with head:
        page_header(names[code], t("ct_intro"))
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
    week = mine[mine["local_date"] > latest - pd.Timedelta(days=7)]

    # side by side on wide screens; stacked on phones, where narrow columns break the words
    left, right = (st.container(), st.container()) if is_phone() else st.columns([3, 2])
    with left:
        write(reading_card(pm, kind, check, latest))
    with right:
        write(about_number(row, kind, src, st_row))
    provenance_warnings(row, kind)
    stats(
        [
            (t("avg_7d"), ltr(f"{pm_fmt(week['pm25_best_mean'].mean())} µg/m³"), None),
            (t("x_who"), "–" if pm is None else ltr(f"{pm / 15:.0f}×"), t("who_help")),
            (t("ct_cams"), ltr(f"{pm_fmt(cams)} µg/m³"), t("ct_cams_note")),
        ]
    )

    section(t("next_days"))
    fc = table("forecasts_latest") if has("forecasts_latest") else pd.DataFrame()
    outlook = notify.outlook(alerts())
    # P0-2b: where the smog alerts use corrected CAMS (no forecast of our own), show that
    # value too, named for what it is, so the page and the alert never disagree silently
    skill, ranges = (
        table(n) if has(n) else None for n in ("forecast_city_skill", "forecast_ranges")
    )
    past = fr.past_results(skill, ranges, code)
    forecast_section(fc, code, latest, *alert_rows(outlook, code), past)

    alert_col, smoke_col = (st.container(), st.container()) if is_phone() else st.columns(2)
    with alert_col:
        alerts_section(outlook[outlook["city_code"] == code])
    with smoke_col:
        smoke_section(code, latest)

    section(t("trend"), t("trend_caption"))
    days = period_picker("trend_days", [30, 90, 180, 365, 730], 180)
    d = mine[mine["local_date"] > latest - pd.Timedelta(days=days)]
    chart(pm_trend(d, latest - pd.Timedelta(days=days - 1), latest))
    legend(kinds=False)

    section(t("heatmap_title"), t("heatmap_caption"))
    chart(hours_chart(code))
