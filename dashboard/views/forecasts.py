"""Forecast accuracy (experts): how far our forecasts miss next to simply repeating the last sensor
day, by city, model and input data; the forecasts published now; and every full table."""

from __future__ import annotations

import expert as ex
import forecast_rules as fr
import pandas as pd
import streamlit as st
from components import section, write
from dark import chip, esc, title
from loader import has, table
from ui import (
    cat_name,
    city_names,
    day_label,
    day_word,
    ltr,
    model_name,
    pkt,
    pm_fmt,
    remember,
    season,
    sticky_choice,
    t,
    ur,
    weekday_label,
)

from views.notify import today_pkt

MODELS = ("combined", "lightgbm", "lstm", "cams")


def page_top(updated: str) -> None:
    ex.head(t("page_forecasts"), updated)


def render() -> None:
    names = city_names(table("cities"))
    ex.intro(t("fc_intro"))
    sc = table("forecast_scorecard")
    skill = table("forecast_city_skill") if has("forecast_city_skill") else None
    sets = ["backtest", "live"]
    with st.container(key="ex_strip", horizontal=True, vertical_alignment="center"):
        fset = ex.pick(t("fc_set"), "fc_set", sets, lambda s: t(s))
        everyone = sc[(sc["forecast_set"] == fset) & (sc["city_code"] == "ALL")]
        scored = everyone[everyone["season"] == "All year"].copy()
        lead = 1
        if len(scored):
            days = sorted({int(k) for k in scored["lead_day"]} | skill_days(skill, fset))
            lead = ex.pick(t("cs_day"), "cs_day", days, lambda k: t(f"ex_day{k}"))
            strip_words(scored, fset, lead)
    if len(scored):
        if fset == "live":
            need_band(scored, lead)
        key_figures(scored, skill, fset, lead)
        d = city_results(skill, names, fset, lead)
        with st.container(key="ex_two"):
            left, right = st.columns([3, 2])
            with left:
                model_section(scored[scored["lead_day"] == lead], fset == "live" and is_few(lead))
            with right:
                real_section()
        q = quality_results(fset)
    else:
        with st.container(key="ex_city"):
            st.warning(t("no_scores"))
        d = q = None
    if has("forecasts_latest"):
        now_section(table("forecasts_latest"), names)
    with st.container(key="ex_full"):
        title(t("ex_full"), t("ex_full_sub"))
        with st.container(key="ex_t_now"):
            forecast_table(names)
        if len(scored):
            with st.container(key="ex_t_score"):
                score_tables(sc, fset, names)
            with st.container(key="ex_t_quality"):
                quality_table(q, fset)
            with st.container(key="ex_t_city"):
                city_table(d, fset, names)


# ---------------------------------------------------------------- key figures


def skill_days(skill: pd.DataFrame | None, fset: str) -> set[int]:
    if skill is None:
        return set()
    return {int(k) for k in skill[skill["forecast_set"] == fset]["lead_day"]}


def scored_cities(fset: str) -> int | None:
    """How many cities the scored forecasts of this set come from."""
    if not has("forecast_city_skill"):
        return None
    c = table("forecast_city_skill")
    return int(c[c["forecast_set"] == fset]["city_code"].nunique()) or None


def strip_words(scored: pd.DataFrame, fset: str, lead: int) -> None:
    ours = scored[(scored["lead_day"] == lead) & (scored["model"] == "combined")]
    n = scored_cities(fset)
    if len(ours) and n:
        said = t(f"ex_strip_{fset}", n=ltr(f"{int(ours['forecasts'].iloc[0]):,}"), c=n)
        write(f"<p class='ex-said'>{esc(said)}</p>")


def real_results(lead: int = 0, period: str = "all") -> pd.Series | None:
    """Our real forecasts checked so far (latest issued version). Lead day 0 = both days
    together; period "prospective" = the test period only."""
    if not has("forecast_quality"):
        return None
    q = table("forecast_quality")
    q = q[q["forecast_set"].eq("live") & q["period"].eq(period) & q["view"].eq("latest")]
    q = q[q["grouping"].eq("all") & q["model"].eq("combined") & q["lead_day"].eq(lead)]
    return q.iloc[0] if len(q) else None


def is_few(lead: int = 0) -> bool:
    """Too few real forecasts to judge this day? Each day is judged on its own: both together
    reach the limit earlier than either. Without a result of its own the answer is yes."""
    r = real_results(lead)
    return r is None or r["evidence"] == "insufficient"


def need_band(scored: pd.DataFrame, lead: int) -> None:
    """Above the figures of the real forecasts: too few to judge yet, and how many it takes."""
    ours = scored[(scored["lead_day"] == lead) & (scored["model"] == "combined")]
    r = real_results(lead)
    if not is_few(lead) or ours.empty:
        return
    parts = [(t("ex_need_n"), int(ours["forecasts"].iloc[0]), fr.MIN_FORECASTS)]
    if r is not None:
        parts.append((t("ex_need_weeks"), int(r["weeks"]), fr.MIN_WEEKS))
    meters = "".join(
        f"<div><dt>{esc(k)}</dt><dd>{have:,}<small>{esc(t('ex_need_min', n=need))}</small></dd>"
        f"{ex.share(have, need)}</div>"
        for k, have, need in parts
    )
    said = t("ex_need_text", n=fr.MIN_FORECASTS, w=fr.MIN_WEEKS)
    write(
        f"<div class='ex-need' role='note'><div><h3>{esc(t('ex_need_title'))}</h3>"
        f"<p>{esc(said)}</p></div><dl>{meters}</dl></div>"
    )


def key_figures(scored: pd.DataFrame, skill: pd.DataFrame | None, fset: str, lead: int) -> None:
    d = scored[scored["lead_day"] == lead].set_index("model")
    items = []
    if "combined" in d.index:
        ours = d.loc["combined"]
        # on the same days as our forecast, so the two misses can be compared
        simple = ours.get("persistence_mae")
        note = None if pd.isna(simple) else t("ex_miss_note", p=ltr(f"{simple:.1f}"))
        items.append((t("ex_miss"), ltr(f"{ours['mae']:.1f}"), note))
        v = ours["skill_vs_persistence_pct"]
        said = ltr(f"{v:.1f}%".replace("-", "−"))
        # real forecasts: say so beside the number itself while there are too few of them
        few = fset == "live" and is_few(lead)
        items.append((t("ex_smaller"), said, t("ex_smaller_few" if few else "ex_smaller_note")))
    if skill is not None and fset == "backtest":
        c = city_rows(skill, {}, fset, lead, "combined")["evidence"].value_counts()
        if c.sum():
            note = t(
                "ex_better_note",
                unclear=c.get("no_clear_difference", 0),
                worse=c.get("worse_than_persistence", 0),
                few=c.get("insufficient", 0),
            )
            better = c.get("better_than_persistence", 0)
            items.append((t("ex_better"), t("n_of_m", n=better, m=int(c.sum())), note))
    r = real_results()
    if r is not None:
        key = "ex_real_few" if r["evidence"] == "insufficient" else "ex_real_from"
        items.append((t("ex_real"), f"{int(r['forecasts']):,}", t(key, c=int(r["cities"]))))
    if items:
        ex.figures(items)


# ---------------------------------------------------------------- by city


def city_results(skill: pd.DataFrame | None, names: dict, fset: str, lead: int):
    """Every scored city with its difference to repeating, grouped by what past tests showed.
    Returns the rows for the full table."""
    if skill is None:
        return None
    here = skill[skill["forecast_set"] == fset]
    if here.empty:
        return None
    with st.container(key="ex_city"):
        title(t("ex_city_title"), t("ex_city_sub"))
        models = [m for m in MODELS if m in set(here["model"])]
        model = menu(st, t("fq_model"), "cs_model", models, model_name)
        d = city_rows(skill, names, fset, lead, model)
        judged = d[d["view"].eq("latest")] if fset == "live" else d
        if fset == "backtest" or not judged["evidence"].eq("insufficient").all():
            n = judged["evidence"].value_counts()
            st.markdown(
                t(
                    "cs_count",
                    n=len(judged),
                    better=n.get("better_than_persistence", 0),
                    unclear=n.get("no_clear_difference", 0),
                    worse=n.get("worse_than_persistence", 0),
                    few=n.get("insufficient", 0),
                )
            )
        else:
            st.warning(t("cs_note_live"))
        now = current_states()
        d["now"] = [now.get(c, ("none", t("cs_now_none")))[1] for c in d["city_code"]]
        held = [c for c in d["city_code"] if now.get(c, ("none",))[0] in fr.WITHHELD]
        if held:
            comma = "، " if ur() else ", "
            said = comma.join(sorted({names[c] for c in held}))
            st.warning(t("cs_stale_now", names=said))
        write(city_grid(d, set(held)))
        if fset == "live":
            st.caption(t("ex_latest_only"))
    return d


def city_grid(d: pd.DataFrame, held: set[str]) -> str:
    """One table per result, best cities first. A withheld city says so under its name."""
    if "latest" in set(d["view"]):
        d = d[d["view"] == "latest"]
    value = "skill_vs_persistence_pct"
    axis = ex.Axis([*d[value], *d["skill_range_low"], *d["skill_range_high"]], "%")
    cols = [
        (esc(t("city")), ""),
        (esc(t("ex_diff")), "big"),
        (axis.head(), "plot"),
        (esc(t("fq_range")), "n"),
        (esc(t("ex_col_miss")), "n"),
        (esc(t("ex_col_rep")), "n"),
        (esc(t("fq_forecasts")), "n"),
    ]
    out = ""
    for kind, (sign, word) in ex.EVIDENCE.items():
        g = d[d["evidence"] == kind].sort_values(value, ascending=False)
        if g.empty:
            continue
        rows = []
        for r in g.to_dict("records"):
            lo, hi = r["skill_range_low"], r["skill_range_high"]
            name = esc(r["name"])
            if r["city_code"] in held:
                name += f"<small>{esc(r['now'].split(' ', 1)[-1])}</small>"  # without its red sign
            rows.append(
                [
                    name,
                    ex.signed(r[value], unit="%"),
                    axis.dot(r[value], lo, hi, sign),
                    esc(t("ex_no_range")) if pd.isna(lo) else ex.span(lo, hi),
                    f"{r['mae']:.1f}",
                    f"{r['persistence_mae']:.1f}",
                    f"{int(r['forecasts']):,}",
                ]
            )
        out += ex.group(ex.mark(sign), t(word), len(g)) + ex.grid(cols, rows, "ex-city")
    return f"<div class='ex-block'>{out}</div>"


# ---------------------------------------------------------------- by model, and in real use


def model_section(d: pd.DataFrame, few: bool = False) -> None:
    title(t("ex_model_title"), t("ex_model_sub"))
    if few:
        st.caption(t("ex_smaller_few"))
    if d.empty:
        st.info(t("no_scores"))
        return
    d = d.set_index("model")
    order = [m for m in (*MODELS, "persistence") if m in d.index]
    top = float(d["mae"].max()) * 1.05
    look = {"combined": "b", "persistence": "p"}
    cols = [
        (esc(t("fq_model")), ""),
        (esc(t("ex_col_miss")), "big"),
        ("", "plot"),
        ("RMSE", "n"),
        (esc(t("ex_diff")), "n"),
        (esc(t("fq_forecasts")), "n"),
    ]
    rows = [
        [
            esc(model_name(m)),
            f"{d.at[m, 'mae']:.1f}",
            ex.share(float(d.at[m, "mae"]), top, look.get(m, "")),
            f"{d.at[m, 'rmse']:.1f}",
            "–" if m == "persistence" else ex.signed(d.at[m, "skill_vs_persistence_pct"], unit="%"),
            f"{int(d.at[m, 'forecasts']):,}",
        ]
        for m in order
    ]
    write(ex.grid(cols, rows, "ex-model"))


def real_section() -> None:
    r = real_results()
    if r is None:
        return
    title(t("ex_real_title"))
    real_facts(r)
    if r["evidence"] == "insufficient":
        st.markdown(f"{t('ex_real_text')} {t('sc_live_note')}")
    # the test period on its own: nothing was chosen with these days
    since = real_results(period="prospective")
    if since is not None:
        write(f"<h3 class='ex-since'>{esc(t('ex_since_title'))}</h3>")
        real_facts(since)
        st.markdown(t("ex_since_text"))


def real_facts(r: pd.Series) -> None:
    tag = f"<span class='ex-tag'>{esc(t('fq_ev_' + r['evidence']))}</span>"
    facts = (
        (t("ex_real_n"), f"{int(r['forecasts']):,}"),
        (t("ex_col_miss"), f"{r['mae']:.1f}"),
        (t("ex_col_rep"), f"{r['persistence_mae']:.1f}"),
    )
    three = "".join(f"<div><dt>{esc(k)}</dt><dd>{esc(v)}</dd></div>" for k, v in facts)
    write(f"<div class='ex-real'>{tag}</div>")
    write(f"<dl class='ex-three'>{three}</dl>")


# ---------------------------------------------------------------- by input data quality


QUALITY_GROUPINGS = (
    "display_state",
    "issue_day_truth",
    "truth_age",
    "input_status",
    "issue_truth_hours",
    "weather_source",
)
# natural order of the groups in each table (unknown or not recorded last)
GROUP_ORDER = {
    "display_state": ["complete", "partial", "dated", "stale", "unavailable"],
    "input_status": ["complete", "partial", "stale", "unavailable"],
    "issue_day_truth": [
        "own truth on issue day",
        "no qualifying truth on issue day",
        "no qualifying truth at all",
    ],
    "truth_age": ["0", "1", "2", "3-7", "8+"],
    "issue_truth_hours": ["24", "18-23", "1-17", "0"],
    "weather_source": ["era5", "forecast_model", "mixed", "none"],
}
_IDT = {
    "own truth on issue day": "fq_idt_own",
    "no qualifying truth on issue day": "fq_idt_none",
    "no qualifying truth at all": "fq_idt_never",
}


def group_label(grouping: str, value: str) -> str:
    """Plain words for one evaluation group. not_recorded never reads as stale."""
    if grouping == "all":
        return t("fq_all")
    if value == "not_recorded" or (value == "unknown" and grouping != "display_state"):
        return t("fq_in_not_recorded")  # one label everywhere, never "stale"
    if grouping == "input_status":
        return t(f"fq_in_{value}")
    if grouping == "display_state":
        return t(f"fq_ds_{value}")
    if grouping == "issue_day_truth":
        return t(_IDT[value])
    if grouping == "truth_age":
        return t("fq_days", v=value)
    if grouping == "issue_truth_hours":
        return t("fq_hours", v=value)
    return t(f"fq_wx_{value}")


def menu(col, label: str, name: str, options: list, words):
    """A menu that follows a language switch and keeps its choice (see ui.sticky_choice)."""
    index, key = sticky_choice(name, options, options[0])
    choice = col.selectbox(label, options, index=index, format_func=words, key=key)
    remember(name, choice)
    return choice


def skill_range(d: pd.DataFrame) -> list[str]:
    return [
        "–" if pd.isna(lo) else ltr(f"{lo:+.0f} … {hi:+.0f}") if ur() else f"{lo:+.0f} to {hi:+.0f}"
        for lo, hi in zip(d["skill_range_low"], d["skill_range_high"], strict=True)
    ]


def quality_rows(q: pd.DataFrame, fset: str, grouping: str, model: str) -> pd.DataFrame:
    """The table shown: all forecasts first, then each group; both lead days together."""
    d = q[(q["forecast_set"] == fset) & (q["period"] == "all") & (q["lead_day"] == 0)]
    d = d[(d["model"] == model) & d["grouping"].isin(["all", grouping])].copy()
    rank = {g: i for i, g in enumerate(GROUP_ORDER.get(grouping, []))}
    d["order"] = [
        -1 if g == "all" else rank.get(v, 99)
        for g, v in zip(d["grouping"], d["group"], strict=True)
    ]
    d = d.sort_values(["view", "order"])
    d["group_label"] = [group_label(g, v) for g, v in zip(d["grouping"], d["group"], strict=True)]
    d["view_label"] = d["view"].map(lambda v: t(f"fq_view_{v}"))
    d["range"] = skill_range(d)
    d["evidence_label"] = d["evidence"].map(lambda e: t(f"fq_ev_{e}"))
    return d


def result(evidence: str) -> str:
    sign, word = ex.EVIDENCE[evidence]
    return f"<span class='ex-res'>{ex.mark(sign)}{esc(t(word))}</span>"


def quality_results(fset: str) -> pd.DataFrame | None:
    if not has("forecast_quality"):
        return None
    q = table("forecast_quality")
    here = q[(q["forecast_set"] == fset) & (q["lead_day"] == 0)]
    with st.container(key="ex_quality"):
        title(t("ex_q_title"), t("fq_intro"))
        if here.empty:
            st.info(t("no_scores"))
            return None
        with st.container(key="ex_choose"):
            c1, c2 = st.columns(2)
        groupings = [g for g in QUALITY_GROUPINGS if g in set(here["grouping"])]
        grouping = menu(c1, t("fq_grouping"), "fq_grouping", groupings, lambda g: t(f"fq_g_{g}"))
        models = [m for m in MODELS if m in set(here["model"])]
        model = menu(c2, t("fq_model"), "fq_model", models, model_name)
        d = quality_rows(q, fset, grouping, model)
        cols = [
            (esc(t("fq_group")), ""),
            (esc(t("ex_diff")), "big"),
            (esc(t("fq_range")), "n"),
            (esc(t("ex_col_miss")), "n"),
            (esc(t("ex_col_rep")), "n"),
            (esc(t("fq_bias")), "n"),
            (esc(t("fq_forecasts")), "n"),
            (esc(t("fq_evidence")), "wide quiet"),
        ]
        out = ""
        for view, g in d.groupby("view", sort=False):
            rows = [
                [
                    esc(r["group_label"]),
                    ex.signed(r["skill_vs_persistence_pct"], unit="%"),
                    esc(t("ex_no_range"))
                    if pd.isna(r["skill_range_low"])
                    else ex.span(r["skill_range_low"], r["skill_range_high"]),
                    f"{r['mae']:.1f}",
                    f"{r['persistence_mae']:.1f}",
                    ex.signed(r["bias"]),
                    f"{int(r['forecasts']):,}",
                    result(r["evidence"]),
                ]
                for r in g.to_dict("records")
            ]
            if fset == "live":  # first and latest issued versions are scored separately
                out += f"<div class='ex-grp'><h3>{esc(t(f'fq_view_{view}'))}</h3></div>"
            out += ex.grid(cols, rows, "ex-quality")
        write(f"<div class='ex-block'>{out}</div>")
        st.caption(t("fq_backtest_note") if fset == "backtest" else t("fq_live_note"))
        st.caption(t("fq_caption"))
    return d


def city_rows(c: pd.DataFrame, names: dict, fset: str, lead: int, model: str) -> pd.DataFrame:
    """One set, lead day and model: weakest skill first, cities with too few forecasts last."""
    d = c[(c["forecast_set"] == fset) & (c["lead_day"] == lead) & (c["model"] == model)].copy()
    d["few"] = d["evidence"].eq("insufficient")
    d = d.sort_values(["view", "few", "skill_vs_persistence_pct"])
    d["name"] = d["city_code"].map(names)
    d["view_label"] = d["view"].map(lambda v: t(f"fq_view_{v}"))
    d["range"] = skill_range(d)
    d["evidence_label"] = d["evidence"].map(lambda e: t(f"fq_ev_{e}"))
    return d


def current_states() -> dict[str, tuple[str, str]]:
    """City -> (state, plain words) of the forecast published now, by the same rule as the
    public city page. A good past score says nothing about these inputs."""
    if not has("forecasts_latest"):
        return {}
    out = {}
    for r in fr.city_states(table("forecasts_latest")).to_dict("records"):
        age = pd.to_numeric(r["truth_age_days"], errors="coerce")
        state = r["display_state"]
        key = f"cs_now_{state}"
        out[r["city_code"]] = (state, t(key, age=int(age)) if state == "stale" else t(key))
    return out


# ---------------------------------------------------------------- the forecasts published now


def range_words(value: float, state: str, past: dict) -> str:
    """The range around one forecast from past tests, or in a few words why there is none."""
    if state != "complete" or "status" not in past:
        return t("ex_rng_off")
    rng = fr.past_range(value, past)
    if rng:
        return t("ex_rng", lo=ltr(pm_fmt(rng[0])), hi=ltr(pm_fmt(rng[1])))
    return t("ex_rng_few" if past["status"] == "too_few" else "ex_rng_failed")


def now_section(fc: pd.DataFrame, names: dict) -> None:
    """Our published forecasts for one day: what the public pages show, and what they withhold."""
    f = fr.with_states(fc)
    f = f[f["model"] == fr.our_model(f)].copy()
    if f.empty:
        return
    f["day"] = pd.to_datetime(f["target_date"])
    today = today_pkt()
    days = [f"{d:%Y-%m-%d}" for d in sorted(f["day"].unique())]

    def word(day: str) -> str:
        return day_word(day, today) or day_label(pd.Timestamp(day))

    with st.container(key="ex_now"):
        spot = st.container()
        day = ex.pick(t("fc_when"), "ex_day", days, word, default=days[-1])
        g = f[f["day"] == day]
        near = day_word(day, today)
        date = weekday_label(pd.Timestamp(day))
        said = f"{near if ur() else near.lower()}{'، ' if ur() else ', '}{date}" if near else date
        made = sorted({pkt(v) for v in g["issued_at_utc"].dropna()})
        sub = t("ex_now_sub", when=made[0]) if len(made) == 1 else t("ex_now_sub_only")
        rest = len(names) - g["city_code"].nunique()
        sub += f" {t('ex_now_rest', n=rest)}" if rest > 0 else ""
        with spot:
            title(t("ex_now_title", day=said), sub)
        write(now_grid(g, names))
        if has("forecast_ranges"):
            st.caption(t("fc_range_note"))


def now_grid(g: pd.DataFrame, names: dict) -> str:
    ranges = table("forecast_ranges") if has("forecast_ranges") else None
    looks = {
        "shown": ("b", "ex_pub_shown", "ex_pub_shown_sub"),
        "warned": ("w", "fc_pub_warned", None),
        "noted": ("u", "fc_pub_noted", None),
        "withheld": ("w", "ex_pub_withheld", "ex_pub_withheld_sub"),
    }
    cols = [
        (esc(t("city")), ""),
        ("PM2.5, µg/m³", "big"),
        (esc(t("category")), "wide quiet"),
        *([(esc(t("ex_range")), "n")] if ranges is not None else []),
        (esc(t("ex_upto")), "n wide"),
    ]
    out = ""
    g = g.assign(public=g["display_state"].map(fr.public_label))
    for kind, (sign, word, sub) in looks.items():
        part = g[g["public"] == kind].sort_values("predicted_pm25", ascending=False)
        if part.empty:
            continue
        rows = []
        for r in part.to_dict("records"):
            truth, age = r["truth_latest_date"], pd.to_numeric(r["truth_age_days"], errors="coerce")
            state = t(f"fc_state_{r['display_state']}")
            upto = state if pd.isna(truth) else day_label(pd.Timestamp(truth))
            if pd.notna(truth) and pd.notna(age) and age > 0:
                upto = t("ex_upto_age", day=upto, n=int(age))
            row = [esc(names.get(r["city_code"], r["city_code"])), pm_fmt(r["predicted_pm25"])]
            row.append(chip(r["predicted_pm25"]))
            if ranges is not None:
                past = fr.past_results(None, ranges, r["city_code"]).get(int(r["lead_day"]), {})
                row.append(esc(range_words(r["predicted_pm25"], r["display_state"], past)))
            rows.append([*row, esc(upto)])
        said = t(sub) if sub else ""
        out += ex.group(ex.mark(sign), t(word), len(part), said) + ex.grid(cols, rows, "ex-now")
    return f"<div class='ex-block'>{out}</div>"


# ---------------------------------------------------------------- the full tables


def forecast_table(names: dict) -> None:
    section(t("fc_title"), t("fc_units"))
    if not has("forecasts_latest"):
        st.info(t("no_forecast"))
        return
    fc = table("forecasts_latest")
    fc["name"] = fc["city_code"].map(names)
    wide = fc.pivot_table(
        index=["name", "target_date"], columns="model", values="predicted_pm25"
    ).reset_index()
    ours = fc[fc["model"] != "cams"]
    if not ours.empty:  # the days our models forecast; CAMS shown for the same days
        wide = wide[wide["target_date"].isin(ours["target_date"].unique())]
    # P0.3 step 2: every value stays here; these columns say what the inputs were and
    # what the public city page does with our forecast (shown, warned, withheld)
    states = fr.city_states(fc)
    states["name"] = states["city_code"].map(names)
    states["fc_input"] = states["display_state"].map(lambda s: t(f"fc_state_{s}"))
    states["fc_public"] = states["public"].map(lambda s: t(f"fc_pub_{s}"))
    age = pd.to_numeric(states["truth_age_days"], errors="coerce")
    states["fc_truth_age"] = age.map(lambda v: "–" if pd.isna(v) else f"{v:.0f}")
    # P0.3 step 6: when it was made and from data up to which day, as recorded
    states["fc_made"] = states["issued_at_utc"].map(lambda v: "–" if pd.isna(v) else pkt(v))
    states["fc_data_to"] = states["truth_latest_date"].map(
        lambda v: "–" if pd.isna(v) else day_label(pd.Timestamp(v))
    )
    new = ["fc_made", "fc_data_to", "fc_input", "fc_truth_age", "fc_public"]
    wide = wide.merge(states[["name", *new]], on="name", how="left")
    wide[new] = wide[new].fillna("–")  # cities with only the computer estimate
    today = today_pkt()
    wide.insert(1, "when", wide["target_date"].map(lambda d: day_word(d, today) or "–"))
    cfg = {
        "name": t("city"),
        "when": t("fc_when"),
        "fc_made": t("fc_made_col"),
        "fc_data_to": t("fc_data_to_col"),
        "target_date": st.column_config.DateColumn(t("for_day")),
    }
    for m in MODELS:
        if m in wide:
            wide[f"{m}_cat"] = wide[m].map(cat_name)
            # a dash, not "None", where a model has no forecast for that city
            wide[m] = wide[m].map(lambda v: "–" if pd.isna(v) else f"{v:.0f}")
            cfg[m] = st.column_config.TextColumn(model_name(m))
            cfg[f"{m}_cat"] = f"{model_name(m)} · {t('category')}"
    cfg["fc_input"] = st.column_config.TextColumn(t("fc_input"), width="medium")
    cfg["fc_truth_age"] = st.column_config.TextColumn(t("fc_truth_age"))
    cfg["fc_public"] = st.column_config.TextColumn(t("fc_public"), width="medium")
    st.caption(t("fc_caption"))
    st.caption(t("fc_expert_caption"))
    with ex.full_table(t("fc_title")):
        st.dataframe(wide.sort_values(["target_date", "name"]), hide_index=True, column_config=cfg)


def score_tables(sc: pd.DataFrame, fset: str, names: dict) -> None:
    section(t("scorecard"), t("skill_caption"))
    if fset == "live" and is_few():
        st.caption(t("sc_live_note"))
    by = sc[(sc["forecast_set"] == fset) & (sc["model"] != "persistence")]
    models = [m for m in MODELS if m in set(by["model"])]
    with ex.full_table(t("scorecard")):
        tab_season, tab_city = st.tabs([t("by_season"), t("by_city")])
        with tab_season:
            s = by[by["city_code"] == "ALL"].assign(season=lambda x: x["season"].map(season))
            s = s.pivot_table(
                index=["season", "lead_day"], columns="model", values="skill_vs_persistence_pct"
            )
            st.dataframe(
                s.reset_index(),
                hide_index=True,
                column_config={
                    "season": t("season"),
                    "lead_day": t("days_ahead"),
                    **{
                        m: st.column_config.NumberColumn(
                            f"{model_name(m)} · skill %", format="%.1f"
                        )
                        for m in models
                    },
                },
            )
        with tab_city:
            c = by[(by["season"] == "All year") & (by["city_code"] != "ALL")].copy()
            c["name"] = c["city_code"].map(names)
            c = c.pivot_table(index=["name", "lead_day"], columns="model", values="mae")
            st.dataframe(
                c.reset_index(),
                hide_index=True,
                column_config={
                    "name": t("city"),
                    "lead_day": t("days_ahead"),
                    **{
                        m: st.column_config.NumberColumn(f"{model_name(m)} · MAE", format="%.1f")
                        for m in models
                    },
                },
            )


def quality_table(d: pd.DataFrame | None, fset: str) -> None:
    if d is None:
        return
    section(t("fq_title"))
    cols = ["view_label"] if fset == "live" else []
    cols += ["group_label", "forecasts", "weeks", "mae", "persistence_mae", "bias"]
    cols += ["skill_vs_persistence_pct", "range", "evidence_label"]
    with ex.full_table(t("fq_title")):
        st.dataframe(
            d[cols],
            hide_index=True,
            column_config={
                "view_label": t("fq_view"),
                "group_label": st.column_config.TextColumn(t("fq_group"), width="large"),
                "forecasts": st.column_config.NumberColumn(t("fq_forecasts")),
                "weeks": st.column_config.NumberColumn(t("fq_weeks")),
                "mae": st.column_config.NumberColumn("MAE", format="%.1f"),
                "persistence_mae": st.column_config.NumberColumn(t("fq_pers_mae"), format="%.1f"),
                "bias": st.column_config.NumberColumn(t("fq_bias"), format="%+.1f"),
                "skill_vs_persistence_pct": st.column_config.NumberColumn(
                    t("fq_skill"), format="%+.1f"
                ),
                "range": t("fq_range"),
                "evidence_label": st.column_config.TextColumn(t("fq_evidence"), width="medium"),
            },
        )


def city_table(d: pd.DataFrame | None, fset: str, names: dict) -> None:
    if d is None:
        return
    section(t("cs_title"), t("cs_intro"))
    missing = sorted(v for k, v in names.items() if k not in set(d["city_code"]))
    if missing:
        st.caption(t("cs_unscored", names=("، " if ur() else ", ").join(missing)))
    if fset == "backtest":
        st.caption(t("cs_note_backtest"))
    cols = ["name", "evidence_label", "now"] + (["view_label"] if fset == "live" else [])
    cols += ["skill_vs_persistence_pct", "range", "mae", "persistence_mae"]
    cols += ["forecasts", "weeks", "months"]
    with ex.full_table(t("cs_title")):
        st.dataframe(
            d[cols],
            hide_index=True,
            column_config={
                "name": t("city"),
                "view_label": t("fq_view"),
                "evidence_label": st.column_config.TextColumn(t("cs_past"), width="medium"),
                "now": st.column_config.TextColumn(t("cs_now"), width="medium"),
                "skill_vs_persistence_pct": st.column_config.NumberColumn(
                    t("fq_skill"), format="%+.1f"
                ),
                "range": t("fq_range"),
                "mae": st.column_config.NumberColumn("MAE", format="%.1f"),
                "persistence_mae": st.column_config.NumberColumn(t("fq_pers_mae"), format="%.1f"),
                "forecasts": st.column_config.NumberColumn(t("fq_forecasts")),
                "weeks": st.column_config.NumberColumn(t("fq_weeks")),
                "months": st.column_config.NumberColumn(t("cs_months")),
            },
        )
