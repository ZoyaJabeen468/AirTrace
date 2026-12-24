"""Which data to trust (experts): how much of each city is measured, how dependable each kind of
source is, and how far off the computer estimate is."""

from __future__ import annotations

import expert as ex
import pandas as pd
import streamlit as st
from components import write
from dark import SHAPE, esc, title
from loader import city_status, table
from ui import city_names, fresh_label, ltr, month_label, pkt, t


def page_top(updated: str) -> None:
    ex.head(t("page_reliability"), updated)


def coverage_rows(names: dict[str, str], status: pd.DataFrame, now) -> pd.DataFrame:
    kinds = [k if isinstance(k, str) else "unavailable" for k in status["coverage_7d"]]
    return pd.DataFrame(
        {
            "city": [names.get(c, c) for c in status.index],
            "group": kinds,
            "kind": [t("cov_" + k) for k in kinds],
            "measured": (status["measured_share_7d"].fillna(0) * 100).round(0).to_numpy(),
            "calibrated": (status["calibrated_share_7d"].fillna(0) * 100).round(0).to_numpy(),
            "reporting": status["sensors_reporting_24h"].to_numpy(),
            "active": status["sensors_active_7d"].to_numpy(),
            "last": [
                "–" if pd.isna(v) else f"{pkt(v)} · {fresh_label(v, now)}"
                for v in status["last_sensor_reading_utc"]
            ],
        }
    ).sort_values("measured", ascending=False)


def coverage_section(names: dict[str, str]) -> None:
    """P0-2: per city, how much of the last 7 days came from sensors, and how fresh."""
    status = city_status()
    if status is None:
        return
    rows = coverage_rows(names, status, pd.Timestamp.now(tz="UTC"))
    cols = [
        (esc(t("city")), ""),
        (esc(t("cov_measured")), "big"),
        ("", "plot"),
        (esc(t("cov_calibrated")), "n"),
        (esc(t("sensors_reporting")), "n"),
        (esc(t("cov_active")), "n"),
        (esc(t("cov_last")), "n wide"),
    ]
    with st.container(key="ex_cover"):
        title(t("cov_title"), t("cov_caption"))
        out = ""
        for kind in ("sensor", "mixed", "estimated", "unavailable"):
            g = rows[rows["group"] == kind]
            if g.empty:
                continue
            shape = SHAPE["measured" if kind == "sensor" else kind]
            sign = f"<i class='td-mk {shape}' aria-hidden='true'></i>"
            word = t("cov_" + kind).split(" ", 1)[1]  # the mark stands for the sign in the words
            body = [
                [
                    esc(r["city"]),
                    ltr(f"{r['measured']:.0f}%"),
                    ex.share(float(r["measured"])),
                    ltr(f"{r['calibrated']:.0f}%"),
                    f"{r['reporting']}",
                    f"{r['active']}",
                    esc(r["last"]),
                ]
                for r in g.to_dict("records")
            ]
            out += ex.group(sign, word, len(g)) + ex.grid(cols, body, "ex-cover")
        write(f"<div class='ex-block'>{out}</div>")
        with ex.full_table(t("cov_title")):
            st.dataframe(
                rows.drop(columns="group"),
                hide_index=True,
                height="content",
                column_config={
                    "city": t("city"),
                    "kind": t("data_col"),
                    "measured": st.column_config.ProgressColumn(
                        t("cov_measured"), min_value=0, max_value=100, format="%d%%"
                    ),
                    "calibrated": st.column_config.NumberColumn(t("cov_calibrated"), format="%d%%"),
                    "reporting": t("sensors_reporting"),
                    "active": t("cov_active"),
                    "last": t("cov_last"),
                },
            )


def score_section(scored: pd.DataFrame, names: dict[str, str]) -> None:
    last_month = scored["month"].max()
    lm = scored[scored["month"] == last_month]
    tiles = []
    for stype, key in (
        ("reference", "reference"), ("low_cost", "low_cost"), ("model", "cams_model")
    ):  # fmt: skip
        label = t(key)
        part = lm[lm["source_type"] == stype]
        if part.empty:  # e.g. the reference monitors stopped reporting: show their last month
            older = scored[scored["source_type"] == stype]
            if not older.empty:
                part = older[older["month"] == older["month"].max()]
                label = t("last_data", label=label, month=month_label(part["month"].iloc[0]))
        score = "–" if part.empty else ltr(f"{part['reliability_score'].mean():.0f} / 100")
        tiles.append((label, score, t("n_sources", n=len(part))))

    by_city = (
        lm.groupby(["city_code", "source_type"], as_index=False)["reliability_score"]
        .mean()
        .pivot(index="city_code", columns="source_type", values="reliability_score")
        .reset_index()
    )
    by_city["name"] = by_city["city_code"].map(names)
    kinds = [c for c in ("low_cost", "model", "reference") if c in by_city]
    words = {"low_cost": t("low_cost"), "model": t("cams_model"), "reference": t("reference")}
    with st.container(key="ex_score"):
        title(t("rel_title", month=month_label(last_month)), t("rel_caption"))
        ex.figures(tiles)

        def cell(v: float) -> str:
            if pd.isna(v):
                return "–"
            return f"<span class='ex-num'><b>{v:.0f}</b>{ex.share(float(v))}</span>"

        cols = [(esc(t("city")), ""), *[(esc(words[k]), "wide") for k in kinds]]
        body = [
            [esc(r["name"]), *[cell(r[k]) for k in kinds]]
            for r in by_city.sort_values(kinds, ascending=False).to_dict("records")
        ]
        write(ex.grid(cols, body, "ex-score"))
        bar = {"min_value": 0, "max_value": 100, "format": "%.0f"}
        with ex.full_table(t("rel_title", month=month_label(last_month))):
            st.dataframe(
                by_city[["name", *kinds]],
                hide_index=True,
                height="content",
                column_config={
                    "name": t("city"),
                    **{k: st.column_config.ProgressColumn(words[k], **bar) for k in kinds},
                },
            )


def bias_section(scored: pd.DataFrame, names: dict[str, str]) -> None:
    bias = (
        scored[scored["source_type"] == "model"]
        .groupby("city_code", as_index=False)["mean_bias_pm25"]
        .mean()
        .sort_values("mean_bias_pm25")
    )
    bias["name"] = bias["city_code"].map(names)
    axis = ex.Axis(bias["mean_bias_pm25"], ticks=7)
    with st.container(key="ex_bias"):
        title(t("bias_title"), t("bias_caption"))
        write(
            "<div class='td-key in'><div>"
            f"<span><i class='ex-swatch'></i>{esc(t('bias_low'))}</span>"
            f"<span><i class='ex-swatch hi'></i>{esc(t('bias_high'))}</span></div></div>"
        )
        cols = [(esc(t("city")), ""), (esc(t("ex_bias_col")), "big"), (axis.head(), "plot")]
        body = [
            [esc(r["name"]), ex.signed(r["mean_bias_pm25"]), axis.bar(r["mean_bias_pm25"])]
            for r in bias.to_dict("records")
        ]
        write(ex.grid(cols, body, "ex-bias"))
        st.caption(f"{t('ex_bias_col')}: {t('bias_axis')}")


def render() -> None:
    ex.intro(t("rel_intro"))
    names = city_names(table("cities"))
    coverage_section(names)
    relia = table("source_reliability")
    scored = relia[relia["reliability_score"].notna()]
    score_section(scored, names)
    bias_section(scored, names)
