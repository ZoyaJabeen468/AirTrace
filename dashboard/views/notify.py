"""Get alerts (Fix 6): today's and tomorrow's outlook per city, and how to get smog alerts
on a phone for free (ntfy: no account, no phone number)."""

from __future__ import annotations

import html
import re
from datetime import UTC, datetime, timedelta

import forecast_rules as fr
import pandas as pd
import streamlit as st
from components import html_table, page_header, section, write
from loader import alerts, base_url, table
from ui import badge, city_names, day_label, ltr, prov_badge, t, ur

NTFY = "https://ntfy.sh"
PREFIX = "airtrace-pk"  # must match airtrace.publish.daily_alerts.topic()


def slug(name: str) -> str:  # must match airtrace.publish.daily_alerts.slug()
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def find_alert(feed: dict | None, code: str) -> list[dict]:
    """Official alerts with this code (P0-1). A PK- code is the nationwide summary: it
    matches every city alert of that run. Empty list = no official alert has this code."""
    code = (code or "").strip().upper()
    if not feed or not re.fullmatch(r"[A-Z]{2,3}-\d{10}", code):
        return []
    found = [a for a in feed.get("alerts", []) if a.get("code", "").upper() == code]
    if not found and code.startswith("PK-"):
        run = code[3:]
        found = [a for a in feed.get("alerts", []) if a.get("code", "").endswith(f"-{run}")]
    return found


def verify(feed: dict | None) -> None:
    """Check whether a message really came from AirTrace (ntfy topics are open to anyone)."""
    section(t("verify_title"), t("verify_intro"))
    asked = st.query_params.get("verify", "")
    code = st.text_input(t("verify_input"), value=asked, max_chars=20, key="verify_code")
    if not code.strip():
        return
    found = find_alert(feed, code)
    if not found:
        st.error(t("verify_none"), icon=":material/warning:")
        return
    st.success(t("verify_ok"), icon=":material/verified:")
    for a in found:
        issued = pd.Timestamp(a["issued_at_utc"]).tz_convert("Asia/Karachi")
        st.markdown(f"**{html.escape(a['title'])}** · {issued:%d %b %Y %H:%M} PKT")
        st.text(a["message_ur" if ur() else "message_en"])


def today_pkt():
    return (datetime.now(UTC) + timedelta(hours=5)).date()


def outlook(feed: dict | None) -> pd.DataFrame:
    """Rows for today and later (Pakistan time): city_code, day, pm25, level, source, and
    (P0.3) input_state of the forecast behind a row (None for corrected CAMS)."""
    if not feed or not feed.get("outlook"):
        o = pd.DataFrame(columns=["city_code", "day", "pm25", "level", "source"])
        return fr.with_alert_states(o)
    o = pd.DataFrame(feed["outlook"])
    o["day"] = pd.to_datetime(o["day"]).dt.date
    return fr.with_alert_states(o[o["day"] >= today_pkt()])


WARN_STATES = ("stale", "unavailable", "partial", "dated")  # said with a warning sign


def alert_note(row) -> str | None:
    """P0.3: the sentence about the forecast behind an outlook row; None when there is
    nothing to say (complete inputs, or corrected CAMS, which has its own note)."""
    state = row.get("input_state")
    if not isinstance(state, str) or state == "complete":
        return None

    def given(v) -> bool:
        return not (v is None or (not isinstance(v, str) and pd.isna(v)))

    truth, age = row.get("forecast_truth_latest_date"), row.get("forecast_truth_age_days")
    text = t(
        f"alert_note_{state}",
        truth=day_label(pd.Timestamp(truth)) if given(truth) else "–",
        age=ltr(f"{int(age)}") if given(age) else "–",
    )
    return f"⚠️ {text}" if state in WARN_STATES else text


def banner_text(o: pd.DataFrame, names: dict) -> str | None:
    """Fix 6: the one-line smog banner for today (else tomorrow); None if no unhealthy day.
    P0-2b: a corrected-CAMS value says it is a computer estimate; P0.3: a value from our
    forecast made from out-of-date or incomplete inputs says so too."""
    for day, word in ((today_pkt(), "banner_today"),
                      (today_pkt() + timedelta(days=1), "banner_tomorrow")):  # fmt: skip
        d = o[o["day"] == day]
        bad = d[d["level"] >= 3]
        if len(bad):
            w = bad.loc[bad["pm25"].idxmax()]
            name = names.get(w["city_code"], w["city_code"])
            worst = f"{name} ({ltr(f'{w.pm25:.0f}')}{banner_label(w)})"
            text = t("banner", when=t(word), n=len(bad), m=len(d), worst=worst)
            limited = int(bad["input_state"].isin(WARN_STATES).sum())
            if limited:
                text += " " + t("banner_limited_n", k=limited)
            return text
    return None


def banner_label(row) -> str:
    """The short label after the worst city's value in the smog banner ('' if none)."""
    if row.get("source") == "corrected_cams":
        return f", {t('banner_est')}"
    state = row.get("input_state")
    return f", {t('banner_in_' + state)}" if state in WARN_STATES else ""


def when(day) -> str:
    ahead = (day - today_pkt()).days
    if ahead in (0, 1):
        word = t("banner_today" if ahead == 0 else "banner_tomorrow")
        return word[:1].upper() + word[1:]
    return day_label(pd.Timestamp(day))


def basis(row) -> str:
    """What stands behind an outlook value: our forecast (with a short warning if its input
    data was old or incomplete) or a corrected computer estimate."""
    if row.source == "corrected_cams":
        return prov_badge("estimated")
    chip = f"<span class='aq-prov aq-prov-forecast'>{html.escape(t('al_our'))}</span>"
    state = getattr(row, "input_state", None)
    if state in WARN_STATES:
        chip += f"<div class='aq-muted'>⚠ {html.escape(t('fc_state_' + state))}</div>"
    return chip


def value_cell(row) -> str:
    return f"<span class='num'>{ltr(f'{row.pm25:.0f}')}</span> {badge(row.pm25)}"


def basis_words(row) -> tuple[str, bool]:
    """The same as basis() in plain words, for the dark pages; True = say it as a warning."""
    if row.source == "corrected_cams":
        return t("td_corrected"), False
    state = getattr(row, "input_state", None)
    if state in WARN_STATES:
        return f"{t('al_our')} · {t('fc_state_' + state)}", True
    return t("al_our"), False


def outlook_table(o: pd.DataFrame, names: dict) -> str:
    """Every city, worst first: one row per city, one column per day."""
    days = sorted(o["day"].unique())
    rows = []
    for code, g in o.sort_values("pm25", ascending=False).groupby("city_code", sort=False):
        by_day = {r.day: r for r in g.itertuples()}
        cells = [value_cell(by_day[d]) if d in by_day else "–" for d in days]
        city = f"<b>{html.escape(names.get(code, code))}</b>"
        rows.append([city, *cells, basis(by_day[min(by_day)])])
    return html_table([t("city"), *map(when, days), t("al_basis")], rows, "aq-outlook")


def outlook_notes(o: pd.DataFrame, names: dict) -> str:
    """P0.3: the full sentence for every city whose forecast had something to say."""
    lines = []
    for code, g in o.sort_values("pm25", ascending=False).groupby("city_code", sort=False):
        ours = g[g["source"] == "forecast"]
        said = alert_note(ours.iloc[0]) if len(ours) else None
        if said:
            lines.append(
                f"<li><b>{html.escape(names.get(code, code))}:</b> {html.escape(said)}</li>"
            )
    return f"<ul class='aq-list'>{''.join(lines)}</ul>" if lines else ""


def how_to(cities: pd.DataFrame, names: dict) -> None:
    section(t("notify_how"))
    codes = list(cities["city_code"])
    default = st.session_state.get("city", "LHE")
    code = st.selectbox(
        t("al_step_city"),
        codes,
        index=codes.index(default) if default in codes else 0,
        format_func=names.get,
        key="notify_city",
    )
    en_name = cities.set_index("city_code").loc[code, "city_name"]
    city_topic = f"{PREFIX}-{slug(en_name)}"
    st.markdown(t("notify_steps", topic=city_topic, all=PREFIX))
    c1, c2 = st.columns(2)
    c1.link_button(
        t("notify_open_city", city=names[code]),
        f"{NTFY}/{city_topic}",
        type="primary",
        width="stretch",
    )
    c2.link_button(t("notify_open_all"), f"{NTFY}/{PREFIX}", width="stretch")
    url = base_url()
    if url:
        st.caption(t("notify_rss", url=f"{url}/alerts.xml"))


def render() -> None:
    cities = table("cities")
    names = city_names(cities)
    feed = alerts()

    page_header(t("notify_title"), t("notify_intro"))
    checking = bool(st.query_params.get("verify"))
    if checking:  # arrived from a notification's "check it" link: answer that first
        verify(feed)
        how_to(cities, names)
    else:
        left, right = st.columns([3, 2], gap="large")
        with left:
            how_to(cities, names)
        with right:
            verify(feed)
            st.caption(t("notify_note"))

    o = outlook(feed)
    if len(o):
        section(t("notify_outlook"), t("al_outlook_sub"))
        write(outlook_table(o, names))
        st.caption(t("notify_star"))
        notes = outlook_notes(o, names)
        if notes:
            with st.expander(t("al_about")):
                write(notes)
    if checking:
        st.caption(t("notify_note"))
