"""City detail: today, advice, trend, forecast, smoke and the hour-of-day heatmap."""

from __future__ import annotations

import html

import altair as alt
import forecast_rules as fr
import pandas as pd
import streamlit as st
from i18n import MONTHS_UR
from loader import alerts, city_status, has, hour_by_month, smoke_daily, table
from style import chart_theme
from ui import (
    advice,
    badge,
    band,
    city_names,
    compass,
    day_label,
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


def forecast_lines(g: pd.DataFrame, past: dict | None = None) -> str:
    """One card's lines: our forecast first (or why it is withheld), then raw CAMS."""
    past = past or {}
    out = []
    for r in g.sort_values("model", key=lambda m: m != "cams", ascending=False).itertuples():
        name = t("fc_cams_raw") if r.model == "cams" else model_name(r.model)
        if fr.public(r.display_state):
            value = f"<b>{pm_fmt(r.predicted_pm25)}</b> {badge(r.predicted_pm25)}"
        else:  # withheld: the reason, never the number (it stays on the experts' page)
            key = "fc_line_unavailable" if r.display_state == "unavailable" else "fc_line_withheld"
            value = f"<i>{html.escape(t(key))}</i>"
        out.append(f"<div style='margin:.25rem 0'>{html.escape(name)}: {value}</div>")
        if has_past(r, past):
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
    note = None
    for day, g in rows.groupby("target_date"):
        lines = forecast_lines(g, past)
        af = alert_fc.get(pd.Timestamp(day).date())
        if withheld and af is not None:  # the alert still uses it: show what, and label it
            lines += (
                f"<div style='margin:.25rem 0'>{html.escape(t('fc_alert_model'))}: "
                f"<b>{pm_fmt(af['pm25'])}</b> {badge(af['pm25'])}</div>"
            )
        a = alert_est.get(pd.Timestamp(day).date())
        if a is not None and pd.notna(getattr(a, "multiplier", None)):
            m = f"{a.multiplier:.2f}"
            lines += (
                f"<div style='margin:.25rem 0'>{html.escape(t('fc_alert_est', m=m))}: "
                f"<b>{pm_fmt(a.pm25)}</b> {badge(a.pm25)}</div>"
            )
            days = int(getattr(a, "multiplier_sensor_days", 0) or 0)
            note = t("fc_alert_note_city", m=m, s=days) if days else t("fc_alert_note_other", m=m)
        st.markdown(
            f"<div class='aq-card'><h3>{day_label(pd.Timestamp(day))}</h3>{lines}</div>",
            unsafe_allow_html=True,
        )
    said = forecast_note(info)
    if said:
        kind, text = said
        if kind == "warning":
            st.warning(text, icon="⚠️")
        else:
            st.caption(text)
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


def provenance_details(row: pd.DataFrame, kind: str, st_row) -> None:
    """P0-2: what kind of number the headline is, how many sensors, how fresh."""
    lines = []
    if len(row) and "hours_ground" in row.columns:
        r = row.iloc[0]
        hours = int(round(float(r.get("completeness", 0) or 0) * 24)) or int(
            r.get("hours_with_pm25", 0) or 0
        )
        ground = int(r["hours_ground"])
        if r.get("sensor_check") == "sensors_disagree":  # P0-2b
            st.warning(
                t("city_disagree_warn", h=int(r.get("hours_sensors_disagree", 0) or 0), n=ground),
                icon="⚠️",
            )
        if kind == "estimated":
            st.warning(t("city_estimate_warn"), icon="⚠️")
        elif kind == "mixed":
            st.warning(t("city_mixed_warn", h=ground, n=hours), icon="◐")
        else:
            lines.append(t("city_hours", h=ground, n=hours))
        limited = int(r.get("hours_sensors_limited", 0) or 0)
        if limited and kind != "estimated":
            lines.append(t("city_limited", h=limited))
    if st_row is not None:
        lines.append(
            t(
                "city_sensors_now",
                k=int(st_row["sensors_reporting_24h"]),
                a=int(st_row["sensors_active_7d"]),
            )
        )
        last = st_row["last_sensor_reading_utc"]
        if pd.isna(last):
            lines.append(t("city_no_reading"))
        else:
            lines.append(t("city_last_reading", time=pkt(last), fresh=fresh_label(last)))
    if kind == "calibrated":
        lines.append(t("calibrated_note"))
    if lines:
        st.caption("  \n".join(lines))


def render() -> None:
    cities = table("cities")
    daily = table("city_daily")
    names = city_names(cities)
    c1, _ = st.columns([1, 3])
    with c1:
        code = pick_city(cities)
    latest = latest_day(daily)
    mine = daily[daily["city_code"] == code]
    row = mine[mine["local_date"] == latest]
    pm = float(row["pm25_best_mean"].iloc[0]) if len(row) else None
    cams = row["pm25_mean"].iloc[0] if len(row) else None
    src = row["pm25_best_source"].iloc[0] if len(row) else None
    kind = row["pm25_provenance"].iloc[0] if len(row) else "unavailable"
    check = row["sensor_check"].iloc[0] if len(row) else None
    chip = (
        f" <span class='aq-prov aq-prov-mixed'>{html.escape(t('prov_disagree_chip'))}</span>"
        if check == "sensors_disagree"
        else ""
    )
    status = city_status()
    st_row = status.loc[code] if status is not None and code in status.index else None
    week = mine[mine["local_date"] > latest - pd.Timedelta(days=7)]

    # side by side on wide screens; stacked on phones, where narrow columns break the words
    left, right = (st.container(), st.container()) if is_phone() else st.columns([3, 2])
    with left:
        st.markdown(
            f"""<div class='aq-card'>
<h3>{html.escape(t("today_in", city=names[code], day=day_label(latest)))}</h3>
<div class='aq-big'>{pm_fmt(pm)} <span class='aq-unit'>µg/m³ PM2.5</span></div>
<div style='margin:.5rem 0'>{badge(pm, big=True)} {prov_badge(kind)}{chip}</div>
<div class='aq-muted'><b>{t("advice")}:</b> {html.escape(advice(pm))}</div>
<div class='aq-muted' style='margin-top:.3rem'><b>{t("source")}:</b>
{html.escape(source_label(src))}</div>
</div>""",
            unsafe_allow_html=True,
        )
    with right:
        m1, m2 = st.columns(2)
        m1.metric(t("avg_7d"), pm_fmt(week["pm25_best_mean"].mean()))
        m2.metric(t("x_who"), "–" if pm is None else ltr(f"{pm / 15:.0f}×"), help=t("who_help"))
        m3, m4 = st.columns(2)
        m3.metric(t("cams_model"), pm_fmt(cams))
        if st_row is not None:
            reporting = st_row["sensors_reporting_24h"]
        else:  # data published before P0-2
            reporting = row["sensors_reporting"].iloc[0] if len(row) else None
        m4.metric(t("sensors_reporting"), "–" if pd.isna(reporting) else f"{int(reporting)}")
    provenance_details(row, kind, st_row)

    st.subheader(t("trend"))
    days = st.select_slider(
        t("period"),
        options=[30, 90, 180, 365, 730],
        value=180,
        format_func=lambda d: t("days_n", n=d),
    )
    d = mine[mine["local_date"] > latest - pd.Timedelta(days=days)]
    start = latest - pd.Timedelta(days=days - 1)
    st.altair_chart(pm_trend(d, start, latest), use_container_width=True)
    st.caption(t("trend_caption"))

    fc_col, smoke_col = (st.container(), st.container()) if is_phone() else st.columns(2)
    with fc_col:
        st.subheader(t("next_days"))
        fc = table("forecasts_latest") if has("forecasts_latest") else pd.DataFrame()
        # P0-2b: where the smog alerts use corrected CAMS (no forecast of our own), show that
        # value too, named for what it is, so the page and the alert never disagree silently
        skill, ranges = (
            table(n) if has(n) else None for n in ("forecast_city_skill", "forecast_ranges")
        )
        past = fr.past_results(skill, ranges, code)
        forecast_section(fc, code, latest, *alert_rows(notify.outlook(alerts()), code), past)
    with smoke_col:
        st.subheader(t("smoke_today"))
        attr = smoke_daily()
        a = attr[(attr["city_code"] == code) & (attr["local_date"] == latest)]
        if a.empty:
            st.info(t("no_data"))
        else:
            r = a.iloc[0]
            s1, s2 = st.columns(2)
            s1.metric(t("attr_score"), ltr(f"{r['smoke_risk_score']:.0f} / 100"))
            s2.metric(t("band"), band(str(r["smoke_risk_band"])))
            st.metric(t("upwind_fires"), f"{int(r['upwind_fires_48h'])}")
            wind = r["wind_from_deg_48h"]
            # a sentence, not a metric box: direction names are too long for a small box
            st.markdown(f"**{t('wind_from')}:** {compass(wind)}")

    st.subheader(t("heatmap_title"))
    hm = hour_by_month()
    hm = hm[hm["city_code"] == code].copy()
    months = sorted(hm["month"].unique())
    label = {
        m: (f"{MONTHS_UR[m.month - 1]} {m.year}" if ur() else m.strftime("%b %Y"))
        for m in map(pd.Timestamp, months)
    }
    hm["label"] = hm["month"].map(lambda m: label[pd.Timestamp(m)])
    order = [label[pd.Timestamp(m)] for m in months]
    heat = (
        alt.Chart(hm)
        .mark_rect(stroke="#ffffff", strokeWidth=1.5, cornerRadius=2)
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
                # sequential: one hue, light to dark
                scale=alt.Scale(range=["#fdeee6", "#f47230", "#7e0023"]),
                legend=alt.Legend(orient="right"),
            ),
            tooltip=[
                alt.Tooltip("label:O", title=t("month")),
                alt.Tooltip("local_hour:O", title=t("hour")),
                alt.Tooltip("pm25:Q", format=".0f", title=t("pm25")),
            ],
        )
        .properties(height=max(240, 26 * len(order)))
    )
    st.altair_chart(chart_theme(heat), use_container_width=True)
    st.caption(t("heatmap_caption"))
