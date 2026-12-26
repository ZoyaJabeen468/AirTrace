"""Get alerts (Fix 6): today's and tomorrow's outlook per city, and how to get smog alerts
on a phone for free (ntfy: no account, no phone number)."""

from __future__ import annotations

import re
from datetime import UTC, datetime, timedelta

import expert as ex
import forecast_rules as fr
import pandas as pd
import streamlit as st
from components import rich, write
from dark import chip, esc, title
from loader import alerts, base_url, table
from ui import (
    city_names,
    day_label,
    lang,
    ltr,
    message_block,
    pm_fmt,
    remember,
    sticky_choice,
    t,
    ur,
    weekday_label,
)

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


SIGNS = {  # drawings beside the answer of the check: a shield, a warning sign
    "good": "M12 3l8 3v6c0 4.5-3.2 7.8-8 9-4.8-1.2-8-4.5-8-9V6zM8.5 12l2.5 2.5 4.5-5",
    "bad": "M12 3.5L22 20.5H2zM12 10v5M12 17.8v.2",
}


def answer(kind: str, words: str) -> str:
    return (
        f"<p class='nt-said {kind}' role='status'><svg aria-hidden='true' width='24' height='24' "
        f"viewBox='0 0 24 24'><path d='{SIGNS[kind]}'></path></svg><b>{esc(words)}</b></p>"
    )


def official(a: dict) -> str:
    """One alert as it was sent, with the time in Pakistan."""
    at = pd.Timestamp(a["issued_at_utc"]).tz_convert("Asia/Karachi")
    # line breaks as codes: an empty line would end the HTML block in Markdown
    text = message_block(a["message_ur" if ur() else "message_en"]).replace("\n", "&#10;")
    return (
        f"<article><h3>{esc(a['title'])}</h3>"
        f"<p class='when'><bdi>{esc(day_label(at))}</bdi> <bdi>{at:%H:%M} PKT</bdi></p>"
        f"{text}</article>"
    )


def _keep(name: str, key: str) -> None:
    """Keep a choice the moment it is made, even if the next press comes before the redraw."""
    remember(name, st.session_state[key])


@st.fragment
def verify(feed: dict | None) -> None:
    """Check whether a message really came from AirTrace (ntfy topics are open to anyone).
    A fragment, like the steps: a press redraws only this part."""
    # an invisible joiner keeps the example code on one line
    title(t("verify_title"), t("verify_intro").replace("LHE-", "LHE-\u2060"))
    # kept under its own name, so that a change of the language does not empty the field
    asked = st.session_state.get("verify_text", st.query_params.get("verify", ""))
    with st.container(key="nt_ask", horizontal=True, vertical_alignment="bottom"):
        key = f"verify_code__{lang()}"
        code = st.text_input(
            t("verify_input"),
            value=asked,
            max_chars=20,
            key=key,
            on_change=_keep,
            args=("verify_text", key),
        )
        st.button(t("verify_go"), key="nt_check")  # leaving the field or Enter checks as well
    if not code.strip():
        return
    found = find_alert(feed, code)
    if not found:
        write(answer("bad", t("verify_none")))
        return
    write(answer("good", t("verify_ok")))
    write(f"<div class='nt-found'>{''.join(official(a) for a in found)}</div>")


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


def basis_words(row) -> tuple[str, bool]:
    """What stands behind an outlook value: our forecast (with a short warning if its input
    data was old or incomplete) or a corrected computer estimate. True = say it as a warning."""
    if row.source == "corrected_cams":
        return t("td_corrected"), False
    state = getattr(row, "input_state", None)
    if state in WARN_STATES:
        return f"{t('al_our')} · {t('fc_state_' + state)}", True
    return t("al_our"), False


def outlook_table(o: pd.DataFrame, names: dict) -> str:
    """Every city, worst first: one row per city, one column per day."""
    days = sorted(o["day"].unique())
    dated = {d: esc(f"{when(d)} · {weekday_label(pd.Timestamp(d))}") for d in days}
    cols = [(esc(t("city")), ""), *((dated[d], "wide") for d in days), (esc(t("al_basis")), "wide")]
    rows = []
    for code, g in o.sort_values("pm25", ascending=False).groupby("city_code", sort=False):
        by_day = {r.day: r for r in g.itertuples()}
        cells = [
            f"<span class='nt-pm'><b>{pm_fmt(by_day[d].pm25)}</b>{chip(by_day[d].pm25)}</span>"
            if d in by_day
            else "–"
            for d in days
        ]
        first = by_day[min(by_day)]
        words, warn = basis_words(first)
        sign = "e" if first.source == "corrected_cams" else "p"
        said = (
            f"<span class='nt-src{' td-warn' if warn else ''}'><i class='td-mk {sign}'></i>"
            f"<span>{'⚠ ' if warn else ''}{esc(words)}</span></span>"
        )
        rows.append([esc(names.get(code, code)), *cells, said])
    out = ex.grid(cols, rows, "ex-outlook")
    for d in days:  # on phones each line starts with its day: there "Today" says enough
        out = out.replace(f"data-k='{dated[d]}'", f"data-k='{esc(when(d))}'")
    return out


def outlook_notes(o: pd.DataFrame, names: dict) -> str:
    """P0.3: the full sentence for every city whose forecast had something to say."""
    lines = []
    for code, g in o.sort_values("pm25", ascending=False).groupby("city_code", sort=False):
        ours = g[g["source"] == "forecast"]
        said = alert_note(ours.iloc[0]) if len(ours) else None
        if said:
            lines.append(f"<li><b>{esc(names.get(code, code))}:</b> {esc(said)}</li>")
    return f"<ul class='nt-notes'>{''.join(lines)}</ul>" if lines else ""


def steps(topic: str) -> str:
    """The three steps, with the names to type set apart."""
    items = ""
    for i, line in enumerate(t("notify_steps", topic=topic, all=PREFIX).split("\n"), 1):
        words = rich(re.sub(r"^\d+\.\s*", "", line))
        words = re.sub(r"<b>`(.+?)`</b>", r"<code dir='ltr'>\1</code>", words)
        items += f"<li><b class='no' aria-hidden='true'>{i}</b><span>{words}</span></li>"
    return f"<ol class='nt-steps'>{items}</ol>"


@st.fragment
def how_to(cities: pd.DataFrame, names: dict) -> None:
    title(t("notify_how"))
    codes = list(cities["city_code"])
    default = st.session_state.get("city", "LHE")
    index, key = sticky_choice("notify_city", codes, default if default in codes else codes[0])
    code = st.selectbox(
        t("al_step_city"),
        codes,
        index=index,
        format_func=names.get,
        key=key,
        on_change=_keep,
        args=("notify_city", key),
    )
    en_name = cities.set_index("city_code").loc[code, "city_name"]
    city_topic = f"{PREFIX}-{slug(en_name)}"
    write(steps(city_topic))
    with st.container(key="nt_open", horizontal=True):
        st.link_button(
            t("notify_open_city", city=names[code]),
            f"{NTFY}/{city_topic}",
            type="primary",
            width="stretch",
        )
        st.link_button(t("notify_open_all"), f"{NTFY}/{PREFIX}", width="stretch")
    url = base_url()
    if url:
        link = f"<a dir='ltr' href='{esc(url)}/alerts.xml' target='_blank'>alerts.xml</a>"
        said = esc(t("notify_rss", url="\0")).replace("\0", link)
        write(f"<p class='nt-small'>{said}</p>")
    write(f"<p class='nt-small'>{esc(t('notify_note'))}</p>")


def page_top(updated: str) -> None:
    ex.head(t("notify_title"), updated)


def render() -> None:
    cities = table("cities")
    names = city_names(cities)
    feed = alerts()

    write(f"<div class='ex-intro'><p>{rich(t('notify_intro'))}</p></div>")
    # arrived from a notification's "check it" link: that answer stands first
    checking = bool(st.query_params.get("verify"))
    with st.container(key="ex_nt_two"):
        first, second = st.columns([2, 3] if checking else [3, 2])
        with second if checking else first, st.container(key="nt_how"):
            how_to(cities, names)
        with first if checking else second, st.container(key="nt_verify"):
            verify(feed)

    o = outlook(feed)
    if len(o):
        with st.container(key="ex_nt_outlook"):
            title(t("notify_outlook"), t("al_outlook_sub"))
            write(outlook_table(o, names))
            star = esc(t("notify_star").removeprefix("○ "))
            write(f"<p class='nt-star'><i class='td-mk e'></i><span>{star}</span></p>")
            notes = outlook_notes(o, names)
            if notes:
                with st.expander(t("al_about")):
                    write(notes)
