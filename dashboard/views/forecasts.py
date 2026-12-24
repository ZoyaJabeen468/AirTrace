"""Forecasts (FE-2/FE-3): latest forecasts of every model, the accuracy scorecard and
(P0.3 steps 3-4) accuracy by input-data quality and by city."""

from __future__ import annotations

import altair as alt
import forecast_rules as fr
import pandas as pd
import streamlit as st
from components import chart, expert_header, section, stats
from loader import has, table
from style import INK, INK_2, MODEL_COLORS, PERSISTENCE
from ui import (
    cat_name,
    city_names,
    day_label,
    day_word,
    is_phone,
    ltr,
    model_name,
    pkt,
    remember,
    season,
    sticky_choice,
    t,
    ur,
)

from views.notify import today_pkt


def render() -> None:
    cities = table("cities")
    names = city_names(cities)

    expert_header(t("page_forecasts"), t("fc_intro"))
    section(t("fc_title"), t("fc_units"))
    if has("forecasts_latest"):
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
        for m in ("combined", "lightgbm", "lstm", "cams"):
            if m in wide:
                wide[f"{m}_cat"] = wide[m].map(cat_name)
                # a dash, not "None", where a model has no forecast for that city
                wide[m] = wide[m].map(lambda v: "–" if pd.isna(v) else f"{v:.0f}")
                cfg[m] = st.column_config.TextColumn(model_name(m))
                cfg[f"{m}_cat"] = f"{model_name(m)} · {t('category')}"
        cfg["fc_input"] = st.column_config.TextColumn(t("fc_input"), width="medium")
        cfg["fc_truth_age"] = st.column_config.TextColumn(t("fc_truth_age"))
        cfg["fc_public"] = st.column_config.TextColumn(t("fc_public"), width="medium")
        st.dataframe(wide.sort_values(["target_date", "name"]), hide_index=True, column_config=cfg)
        st.caption(t("fc_caption"))
        st.caption(t("fc_expert_caption"))
    else:
        st.info(t("no_forecast"))

    section(t("scorecard"), t("skill_caption"))
    sc = table("forecast_scorecard")
    sets = ["backtest", "live"]
    index, key = sticky_choice("fc_set", sets, "backtest")  # survives a language switch
    fset = st.radio(
        t("fc_set"), sets, index=index, horizontal=True, format_func=lambda s: t(s), key=key
    )
    remember("fc_set", fset)
    allyear = sc[
        (sc["forecast_set"] == fset) & (sc["city_code"] == "ALL") & (sc["season"] == "All year")
    ].copy()
    if allyear.empty:
        st.warning(t("no_scores"))
        return
    accuracy(allyear)
    if fset == "live":
        st.caption(t("sc_live_note"))

    by = sc[(sc["forecast_set"] == fset) & (sc["model"] != "persistence")]
    models = [m for m in ("combined", "lightgbm", "lstm", "cams") if m in set(by["model"])]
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
                    m: st.column_config.NumberColumn(f"{model_name(m)} · skill %", format="%.1f")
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
    quality_section(fset)
    city_section(fset, names)


def accuracy(allyear: pd.DataFrame) -> None:
    """Average miss of every model, tomorrow and the day after, next to the simple guess."""
    days = {1: t("tomorrow"), 2: t("day_after")}
    tiles = []
    for lead, name in days.items():
        mae = allyear[allyear["lead_day"] == lead].set_index("model")["mae"]
        n = allyear[(allyear["lead_day"] == lead) & (allyear["model"] == "combined")]["forecasts"]
        if "combined" in mae:
            simple = f"{mae['persistence']:.1f}" if "persistence" in mae else "–"
            note = t("sc_note", p=ltr(simple), n=f"{int(n.iloc[0]):,}")
            tiles.append(
                (t("sc_miss", day=name.lower()), ltr(f"{mae['combined']:.1f} µg/m³"), note)
            )
    if tiles:
        stats(tiles)
    order = [m for m in ("persistence", "combined", "lightgbm", "lstm", "cams")
             if m in set(allyear["model"])]  # fmt: skip
    top = float(allyear["mae"].max()) * 1.15
    cols = [st.container(), st.container()] if is_phone() else st.columns(2)
    for col, (lead, name) in zip(cols, days.items(), strict=True):
        d = allyear[allyear["lead_day"] == lead]
        if len(d):
            with col:
                chart(miss_chart(d, order, name, top))


def miss_chart(d: pd.DataFrame, order: list[str], title: str, top: float) -> alt.LayerChart:
    d = d.assign(label=d["model"].map(model_name))
    domain = [model_name(m) for m in order]
    colors = [PERSISTENCE if m == "persistence" else MODEL_COLORS[m] for m in order]
    base = alt.Chart(d).encode(
        y=alt.Y("label:N", sort=domain, title=None, axis=alt.Axis(labelLimit=230, ticks=False)),
        x=alt.X("mae:Q", title=t("mae_axis"), scale=alt.Scale(domain=[0, top])),
        tooltip=[
            alt.Tooltip("label:N", title=t("fq_model")),
            alt.Tooltip("forecasts:Q", title=t("fq_forecasts")),
            alt.Tooltip("mae:Q", format=".1f", title="MAE (µg/m³)"),
            alt.Tooltip("rmse:Q", format=".1f", title="RMSE (µg/m³)"),
            alt.Tooltip("skill_vs_persistence_pct:Q", format="+.1f", title=t("fq_skill")),
        ],
    )
    bars = base.mark_bar(cornerRadiusEnd=3, height={"band": 0.62}).encode(
        color=alt.Color("label:N", scale=alt.Scale(domain=domain, range=colors), legend=None)
    )
    text = base.mark_text(align="left", dx=5, color=INK, fontSize=12).encode(
        text=alt.Text("mae:Q", format=".1f")
    )
    return (bars + text).properties(height=34 * len(order) + 10, title=title)


# past result per city: colour and shape, so it never depends on colour alone
EVIDENCE_LOOK = {
    "better_than_persistence": ("#0b7f77", "circle"),
    "no_clear_difference": ("#8593a6", "diamond"),
    "worse_than_persistence": ("#c2410c", "triangle-down"),
}


def skill_chart(d: pd.DataFrame) -> alt.LayerChart:
    """Each city's skill with its 95% range; right of the zero line = better than simply
    repeating the last sensor day. Cities with too few forecasts are not drawn."""
    kinds = [k for k in EVIDENCE_LOOK if k in set(d["evidence"])]
    words = [t(f"fq_ev_{k}") for k in kinds]
    base = alt.Chart(d).encode(
        y=alt.Y("name:N", sort=list(d["name"]), title=None, axis=alt.Axis(ticks=False)),
        color=alt.Color(
            "evidence_label:N",
            scale=alt.Scale(domain=words, range=[EVIDENCE_LOOK[k][0] for k in kinds]),
            legend=alt.Legend(title=None, orient="top", columns=1 if is_phone() else 3),
        ),
        tooltip=[
            alt.Tooltip("name:N", title=t("city")),
            alt.Tooltip("evidence_label:N", title=t("cs_past")),
            alt.Tooltip("skill_vs_persistence_pct:Q", format="+.1f", title=t("fq_skill")),
            alt.Tooltip("range:N", title=t("fq_range")),
            alt.Tooltip("forecasts:Q", title=t("fq_forecasts")),
            alt.Tooltip("now:N", title=t("cs_now")),
        ],
    )
    span = base.mark_rule(strokeWidth=2, opacity=0.55).encode(
        x=alt.X("skill_range_low:Q", title=t("cs_axis"), axis=alt.Axis(tickCount=9)),
        x2="skill_range_high:Q",
    )
    dots = base.mark_point(filled=True, size=90, opacity=1).encode(
        x="skill_vs_persistence_pct:Q",
        shape=alt.Shape(
            "evidence_label:N",
            scale=alt.Scale(domain=words, range=[EVIDENCE_LOOK[k][1] for k in kinds]),
            legend=None,
        ),
    )
    zero = (
        alt.Chart(pd.DataFrame({"x": [0]})).mark_rule(color=INK_2, strokeWidth=1.5).encode(x="x:Q")
    )
    return (zero + span + dots).properties(height=26 * len(d) + 10)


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


def quality_section(fset: str) -> None:
    if not has("forecast_quality"):
        return
    q = table("forecast_quality")
    section(t("fq_title"), t("fq_intro"))
    here = q[(q["forecast_set"] == fset) & (q["lead_day"] == 0)]
    if here.empty:
        st.info(t("no_scores"))
        return
    c1, c2 = st.columns(2)
    groupings = [g for g in QUALITY_GROUPINGS if g in set(here["grouping"])]
    grouping = menu(c1, t("fq_grouping"), "fq_grouping", groupings, lambda g: t(f"fq_g_{g}"))
    models = [m for m in ("combined", "lightgbm", "lstm", "cams") if m in set(here["model"])]
    model = menu(c2, t("fq_model"), "fq_model", models, model_name)
    d = quality_rows(q, fset, grouping, model)
    cols = ["view_label"] if fset == "live" else []
    cols += ["group_label", "forecasts", "weeks", "mae", "persistence_mae", "bias"]
    cols += ["skill_vs_persistence_pct", "range", "evidence_label"]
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
    st.caption(t("fq_backtest_note") if fset == "backtest" else t("fq_live_note"))
    st.caption(t("fq_caption"))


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


def city_section(fset: str, names: dict) -> None:
    if not has("forecast_city_skill"):
        return
    c = table("forecast_city_skill")
    section(t("cs_title"), t("cs_intro"))
    here = c[c["forecast_set"] == fset]
    if here.empty:
        st.info(t("no_scores"))
        return
    c1, c2 = st.columns(2)
    days = [int(k) for k in sorted(here["lead_day"].unique())]
    lead = menu(c1, t("cs_day"), "cs_day", days, lambda k: t("tomorrow" if k == 1 else "day_after"))
    models = [m for m in ("combined", "lightgbm", "lstm", "cams") if m in set(here["model"])]
    model = menu(c2, t("fq_model"), "cs_model", models, model_name)
    d = city_rows(c, names, fset, lead, model)
    if fset == "backtest":
        n = d["evidence"].value_counts()
        st.markdown(
            t(
                "cs_count",
                n=len(d),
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
    comma = "، " if ur() else ", "
    held = [n for n, c in zip(d["name"], d["city_code"], strict=True)
            if now.get(c, ("none",))[0] in fr.WITHHELD]  # fmt: skip
    if held:
        st.warning(t("cs_stale_now", names=comma.join(sorted(set(held)))))
    judged = d[~d["few"]].dropna(subset=["skill_range_low", "skill_range_high"])
    if fset == "backtest" and len(judged):
        chart(skill_chart(judged))
    cols = ["name", "evidence_label", "now"] + (["view_label"] if fset == "live" else [])
    cols += ["skill_vs_persistence_pct", "range", "mae", "persistence_mae"]
    cols += ["forecasts", "weeks", "months"]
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
    missing = sorted(v for k, v in names.items() if k not in set(d["city_code"]))
    if missing:
        st.caption(t("cs_unscored", names=comma.join(missing)))
    if fset == "backtest":
        st.caption(t("cs_note_backtest"))
