"""P0.3 step 3: forecast accuracy by input quality (src/airtrace/forecast/quality.py).

Evaluation only: these tests check the groups, the first/latest versions, the persistence
baseline (only what was known when the forecast was made), same-row comparisons, evidence
labels, the backtest/live split, the open-data table and the experts' page. Synthetic data,
no network.
"""

from __future__ import annotations

import hashlib
import sys
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
import pytest

from airtrace.forecast import quality as q
from airtrace.forecast.predict import PROVENANCE_COLUMNS

DAY = pd.Timedelta(days=1)


def truth_table(cities=("LHE", "KHI"), start="2026-10-01", days=80, gaps=()):
    """Daily truth: a smooth seasonal pattern per city, None on the (city, day) gaps."""
    rows = []
    for k, city in enumerate(cities):
        for i in range(days):
            d = pd.Timestamp(start) + i * DAY
            pm = 60 + 30 * np.sin(i / 7) + 10 * k + (i % 5)
            rows.append({"city_code": city, "local_date": d,
                         "truth_pm25": None if (city, d) in gaps else float(pm)})  # fmt: skip
    return pd.DataFrame(rows)


def issued_row(model="lightgbm", city="LHE", issue="2026-12-10", lead=1, pm=100.0,
               at="2026-12-11 03:20", **prov):  # fmt: skip
    r = {"model": model, "city_code": city, "issue_date": pd.Timestamp(issue),
         "target_date": pd.Timestamp(issue) + lead * DAY, "lead_day": lead,
         "predicted_pm25": pm, "issued_at_utc": pd.Timestamp(at)}  # fmt: skip
    r.update(prov)
    return r


def recorded(status, age, issue="2026-12-10"):
    latest = None if age is None else (pd.Timestamp(issue) - age * DAY)
    return {"input_day_status": status, "truth_age_days": age, "truth_latest_date": latest,
            "truth_hours_on_issue_day": 24 if age == 0 else 0, "cams_hours_on_issue_day": 24,
            "weather_source": "forecast_model"}  # fmt: skip


# ---------------------------------------------------------------- groups


def test_each_input_quality_group_is_classified():
    rows = pd.DataFrame(
        [
            recorded("complete", 0),
            recorded("partial", 1),
            recorded("stale", 2),  # the pipeline says stale; the website shows it, dated
            recorded("stale", 5),
            recorded("unavailable", None),
            {c: None for c in PROVENANCE_COLUMNS},  # issued before P0.3
        ]
    )
    g = q.add_groups(rows)
    assert list(g["input_status"]) == [
        "complete", "partial", "stale", "stale", "unavailable", "not_recorded"]  # fmt: skip
    assert list(g["display_state"]) == [
        "complete", "partial", "dated", "stale", "unavailable", "not_recorded"]  # fmt: skip
    assert list(g["truth_age"]) == ["0", "1", "2", "3-7", "unknown", "unknown"]
    assert list(g["issue_day_truth"]) == [
        "own truth on issue day", "no qualifying truth on issue day",
        "no qualifying truth on issue day", "no qualifying truth on issue day",
        "no qualifying truth at all", "unknown"]  # fmt: skip
    assert list(g["issue_truth_hours"])[:2] == ["24", "0"]
    assert g["weather_source"].iloc[-1] == "unknown"


def test_missing_provenance_is_never_stale_or_unavailable():
    old = pd.DataFrame([issued_row(at="2026-12-11 03:20")])  # a file without the columns
    new = pd.DataFrame([issued_row(issue="2026-12-11", at="2026-12-12 03:20",
                                   **recorded("unavailable", None, "2026-12-11"))])  # fmt: skip
    v = q.live_versions(pd.concat([old, new], ignore_index=True))
    g = q.add_groups(v)
    first = g[g["view"] == "first"].set_index("issue_date")
    assert first.loc[pd.Timestamp("2026-12-10"), "input_status"] == "not_recorded"
    assert first.loc[pd.Timestamp("2026-12-10"), "provenance"] == "not_recorded"
    assert first.loc[pd.Timestamp("2026-12-10"), "display_state"] == "not_recorded"
    assert first.loc[pd.Timestamp("2026-12-11"), "input_status"] == "unavailable"
    assert first.loc[pd.Timestamp("2026-12-11"), "provenance"] == "recorded"


# ---------------------------------------------------------------- first and latest


def versions():
    return pd.DataFrame(
        [
            issued_row(pm=90.0, at="2026-12-10 18:00"),  # evening of the issue day
            issued_row(pm=95.0, at="2026-12-11 03:20", **recorded("complete", 0)),
            issued_row(pm=99.0, at="2026-12-11 10:00", **recorded("complete", 0)),
            issued_row(pm=150.0, at="2026-12-11 20:00"),  # target day over: not a forecast
        ]
    )


def test_first_and_latest_versions_are_kept_apart_with_their_own_inputs():
    v = q.live_versions(versions()).set_index("view")
    assert v.loc["first", "predicted_pm25"] == 90.0
    assert v.loc["first", "provenance"] == "not_recorded"  # what it recorded, not a later one's
    assert v.loc["latest", "predicted_pm25"] == 99.0  # 150 came after the target day ended
    assert v.loc["latest", "input_day_status"] == "complete"
    assert v.loc["latest", "issued_at_utc"] == pd.Timestamp("2026-12-11 10:00")
    assert v.loc["first", "hours_into_target_day"] == -1.0  # 23:00 PKT the day before
    assert v.loc["latest", "hours_into_target_day"] == 15.0
    assert (v["versions"] == 3).all()


def test_reissues_are_not_counted_as_extra_forecasts():
    truth = truth_table(days=80)
    many = []
    for i in range(60):  # 60 issue days, 3 versions each
        issue = pd.Timestamp("2026-10-05") + i * DAY
        for h, pm in ((3, 70.0), (9, 72.0), (12, 74.0)):
            many.append(issued_row(issue=issue, pm=pm, at=issue + DAY + pd.Timedelta(hours=h)))
    scored, summary = q.build({"truth": truth, "issued": pd.DataFrame(many), "cams": None})
    s = summary[(summary["grouping"] == "all") & (summary["lead_day"] == 1)]
    s = s[s["model"] == "lightgbm"].set_index("view")
    assert s.loc["first", "forecasts"] == 60 and s.loc["latest", "forecasts"] == 60
    assert len(scored[scored["view"] == "first"]) == 60
    k = ["model", "city_code", "issue_date", "lead_day", "view"]
    assert not scored.duplicated(k).any()


# ---------------------------------------------------------------- persistence


def test_persistence_uses_the_truth_day_the_forecast_recorded():
    # today the issue day has truth (it arrived late), but the forecast recorded day-2 truth
    truth = truth_table(days=80)
    issue = pd.Timestamp("2026-12-10")
    row = issued_row(issue=issue, at="2026-12-11 03:20", **recorded("stale", 2))
    v = q.live_versions(pd.DataFrame([row]))
    p = q.persistence(v, truth)
    want = truth[(truth.city_code == "LHE") & (truth.local_date == issue - 2 * DAY)]
    assert (p["persistence_date"] == issue - 2 * DAY).all()
    assert (p["persistence_pm25"] == want["truth_pm25"].iloc[0]).all()
    assert (p["persistence_age_days"] == 2).all()


@pytest.mark.parametrize(
    ("at", "known"),
    [
        ("2026-12-11 03:20", "2026-12-10"),  # next morning: the issue day had ended
        ("2026-12-10 12:00", "2026-12-09"),  # 17:00 PKT on the issue day: not over yet
    ],
)
def test_unrecorded_persistence_never_uses_a_day_that_had_not_ended(at, known):
    truth = truth_table(days=80)
    v = q.live_versions(pd.DataFrame([issued_row(issue="2026-12-10", at=at)]))
    p = q.persistence(v, truth)
    assert (p["persistence_date"] == pd.Timestamp(known)).all()


def test_unrecorded_persistence_skips_back_over_missing_truth():
    gaps = {("LHE", pd.Timestamp("2026-12-10")), ("LHE", pd.Timestamp("2026-12-09"))}
    truth = truth_table(days=80, gaps=gaps)
    v = q.live_versions(pd.DataFrame([issued_row(issue="2026-12-10")]))
    p = q.persistence(v, truth)
    assert (p["persistence_date"] == pd.Timestamp("2026-12-08")).all()


# ---------------------------------------------------------------- fair comparison


def test_models_and_baselines_are_scored_on_the_same_rows():
    truth = truth_table(days=80)
    rows = []
    for i in range(10):
        issue = pd.Timestamp("2026-11-01") + i * DAY
        for model in ("lightgbm", "lstm"):
            rows.append(issued_row(model=model, issue=issue, pm=80.0, at=issue + 1.2 * DAY,
                                   **recorded("complete", 0, issue)))  # fmt: skip
    # 5 Nov has lost its truth since (a revision): the forecast issued on the 4th has nothing
    # to be scored against, the one issued on the 5th has no persistence value. Both go,
    # for every model.
    truth.loc[(truth.city_code == "LHE") & (truth.local_date == "2026-11-05"), "truth_pm25"] = None
    cams = pd.DataFrame({"city_code": "LHE", "issue_date": [pd.Timestamp("2026-11-07")],
                         "target_date": [pd.Timestamp("2026-11-08")], "lead_day": 1,
                         "predicted_pm25": [40.0]})  # fmt: skip
    scored, summary = q.build({"truth": truth, "issued": pd.DataFrame(rows), "cams": cams})
    s = summary[(summary["grouping"] == "all") & (summary["lead_day"] == 1)]
    s = s[s["view"] == "first"].set_index("model")
    assert s.loc["lightgbm", "forecasts"] == s.loc["lstm", "forecasts"] == 8
    assert s.loc["cams", "forecasts"] == 1  # CAMS only where it exists, on our rows
    ok = scored[(scored.view == "first") & (scored.model == "lightgbm")].dropna(
        subset=["persistence_pm25"]
    )
    assert len(ok) == 8
    mae = (ok.predicted_pm25 - ok.observed_pm25).abs().mean()
    pmae = (ok.persistence_pm25 - ok.observed_pm25).abs().mean()
    assert s.loc["lightgbm", "mae"] == round(mae, 1)
    assert s.loc["lightgbm", "persistence_mae"] == round(pmae, 1)
    assert s.loc["lightgbm", "skill_vs_persistence_pct"] == round(100 * (1 - mae / pmae), 1)


def test_category_agreement_uses_the_alert_levels():
    pred = np.array([10.0, 60.0, 130.0, 50.0])
    obs = np.array([12.0, 100.0, 200.0, 56.0])  # levels 1, 3, 4, 3
    assert list(q.level(pred)) == [1, 3, 4, 2]
    m = q.metrics(pred, obs, obs, np.zeros(4))
    assert m["category_agreement_pct"] == 75.0


# ---------------------------------------------------------------- evidence


def test_small_groups_are_insufficient_and_get_no_range():
    rng = np.random.default_rng(1)
    obs = rng.uniform(50, 150, 40)
    m = q.metrics(obs + 1, obs, obs + 20, np.repeat(np.arange(8), 5))  # 40 < 50 forecasts
    assert m["evidence"] == "insufficient" and m["skill_range_low"] is None
    obs = rng.uniform(50, 150, 120)
    m = q.metrics(obs + 1, obs, obs + 20, np.zeros(120))  # one week only
    assert m["evidence"] == "insufficient"


def test_evidence_labels_follow_the_week_block_range():
    rng = np.random.default_rng(2)
    obs = rng.uniform(50, 150, 140)
    weeks = np.repeat(np.arange(10), 14)
    good = q.metrics(obs + rng.normal(0, 5, 140), obs, obs + rng.normal(0, 20, 140), weeks)
    assert good["evidence"] == "better_than_persistence" and good["skill_range_low"] > 0
    bad = q.metrics(obs + rng.normal(0, 20, 140), obs, obs + rng.normal(0, 5, 140), weeks)
    assert bad["evidence"] == "worse_than_persistence" and bad["skill_range_high"] < 0
    same = q.metrics(obs + rng.normal(0, 10, 140), obs, obs + rng.normal(0, 10, 140), weeks)
    assert same["evidence"] == "no_clear_difference"
    assert same["skill_range_low"] < 0 < same["skill_range_high"]
    # a positive point estimate is not "better" while its range includes 0
    assert q.evidence(200, 10, -3.0, 12.0) == "no_clear_difference"


def test_bootstrap_resamples_weeks_and_is_repeatable():
    rng = np.random.default_rng(3)
    e_m, e_p = rng.normal(0, 10, 100), rng.normal(0, 12, 100)
    weeks = np.repeat(np.arange(10), 10)
    a = q.week_block_ranges(weeks, e_m, e_p)
    assert a == q.week_block_ranges(weeks, e_m, e_p)
    # all rows in one block: no week-to-week variation left, the range collapses
    one = q.week_block_ranges(np.zeros(100), e_m, e_p)
    assert one["skill"][0] == pytest.approx(one["skill"][1])


# ---------------------------------------------------------------- backtest and live


def backtest_inputs_data(gap_days=()):
    """Features (truth + CAMS hours) and a backtest, for two cities over 80 days."""
    gaps = {("LHE", pd.Timestamp(d)) for d in gap_days}
    truth = truth_table(days=80, gaps=gaps)
    feats = truth.assign(cams_hours=24)
    bt = []
    for _, r in truth[truth.local_date < "2026-12-15"].iterrows():
        for model in ("lightgbm", "lstm", "combined"):
            for lead in (1, 2):
                bt.append({"model": model, "city_code": r.city_code, "issue_date": r.local_date,
                           "target_date": r.local_date + lead * DAY, "lead_day": lead,
                           "predicted_pm25": 75.0})  # fmt: skip
    return truth, feats, pd.DataFrame(bt)


def test_backtest_inputs_are_reconstructed_with_the_issue_time_rule():
    gaps = ["2026-11-10", "2026-11-11", "2026-11-12", "2026-11-20"]
    truth, feats, bt = backtest_inputs_data(gap_days=gaps)
    scored, _ = q.build({"truth": truth, "features": feats, "backtest": bt,
                         "truth_hours": None, "weather": None})  # fmt: skip
    b = scored[(scored.model == "lightgbm") & (scored.city_code == "LHE")].set_index(
        ["issue_date", "lead_day"]
    )
    assert (scored["provenance"] == "reconstructed").all()

    def at(day, lead):
        return b.loc[(pd.Timestamp(day), lead)]

    assert at("2026-11-08", 1)["input_status"] == "complete"
    assert at("2026-11-20", 1)["input_status"] == "partial"  # truth 1 day old
    assert at("2026-11-11", 2)["input_status"] == "stale"  # 2 days: the pipeline's stale
    assert at("2026-11-11", 2)["display_state"] == "dated"  # ... shown, dated, on the site
    assert at("2026-11-12", 1)["display_state"] == "stale"  # 3 days: withheld
    # persistence: the newest truth before the gap, never a later day
    assert at("2026-11-12", 1)["persistence_date"] == pd.Timestamp("2026-11-09")
    assert at("2026-11-20", 1)["persistence_date"] == pd.Timestamp("2026-11-19")
    assert (pd.Timestamp("2026-11-10"), 1) not in b.index  # its target day has no truth


def test_backtest_and_live_are_never_mixed():
    truth, feats, bt = backtest_inputs_data()
    issued = pd.DataFrame(  # straddles 21 Dec, when input states began to be recorded
        [
            issued_row(issue=d, at=d + 1.2 * DAY, **recorded("complete", 0, d))
            for d in pd.date_range("2026-12-10", "2026-12-24")
        ]  # fmt: skip
    )
    truth = truth_table(days=90)
    scored, summary = q.build({"truth": truth, "features": feats, "backtest": bt,
                               "truth_hours": None, "weather": None, "issued": issued,
                               "cams": None})  # fmt: skip
    assert set(summary["forecast_set"]) == {"backtest", "live"}
    assert set(summary.loc[summary.forecast_set == "backtest", "view"]) == {"only"}
    assert set(summary.loc[summary.forecast_set == "live", "view"]) == {"first", "latest"}
    assert set(summary.loc[summary.forecast_set == "backtest", "provenance"]) == {"reconstructed"}
    assert summary.loc[summary.forecast_set == "live", "provenance"].eq("recorded").all()
    # the prospective period is live only
    assert set(summary.loc[summary.period == "prospective", "forecast_set"]) == {"live"}
    b = summary[(summary.forecast_set == "backtest") & (summary.grouping == "all")]
    nb = len(scored[(scored.forecast_set == "backtest") & (scored.model == "lightgbm")])
    assert b[(b.model == "lightgbm") & (b.lead_day == 0)]["forecasts"].iloc[0] == nb


def test_pooled_lead_rows_add_up():
    truth, feats, bt = backtest_inputs_data()
    _, summary = q.build({"truth": truth, "features": feats, "backtest": bt,
                          "truth_hours": None, "weather": None})  # fmt: skip
    s = summary[(summary.grouping == "all") & (summary.model == "combined")].set_index("lead_day")
    assert s.loc[0, "forecasts"] == s.loc[1, "forecasts"] + s.loc[2, "forecasts"]


def test_matched_comparison_removes_a_hard_city_effect():
    """Gaps only in a hard city: the raw averages differ 5-fold, like with like not at all."""
    rows = []
    for i, d in enumerate(pd.date_range("2026-01-01", periods=80)):
        for city, miss in (("EASY", 5.0), ("HARD", 50.0)):
            own = city == "EASY" or i % 2 == 0
            truth = "own truth on issue day" if own else "no qualifying truth on issue day"
            rows.append({"forecast_set": "backtest", "model": "combined", "city_code": city,
                         "issue_date": d, "week": d - d.day_of_week * DAY, "lead_day": 1,
                         "predicted_pm25": 100 - miss, "observed_pm25": 100.0,
                         "persistence_pm25": 90.0, "issue_day_truth": truth})  # fmt: skip
    m = q.matched_comparison(pd.DataFrame(rows))
    assert m["forecasts"] == 40 and m["ratio"] == 1.0
    assert q.matched_comparison(pd.DataFrame(rows), exclude=("HARD",)) == {"forecasts": 0}


# ---------------------------------------------------------------- city by city (step 4)


def city_scored(misses, days=120, start="2026-01-05"):
    """Scored rows per city: (our miss, persistence miss), alternating above and below."""
    rows = []
    for city, (ours, pers) in misses.items():
        for i, d in enumerate(pd.date_range(start, periods=days)):
            sign = 1 if i % 2 else -1
            for lead in (1, 2):
                rows.append({"forecast_set": "backtest", "view": "only", "model": "combined",
                             "city_code": city, "issue_date": d, "lead_day": lead,
                             "week": d - d.day_of_week * DAY, "observed_pm25": 100.0,
                             "predicted_pm25": 100 + sign * ours * (1 + (i // 7) % 3),
                             "persistence_pm25": 100 + sign * pers * (1 + (i // 7) % 2),
                             "cams_pm25": np.nan,
                             "issue_day_truth": "own truth on issue day"})  # fmt: skip
    return pd.DataFrame(rows)


def test_a_weak_city_is_not_hidden_by_strong_ones():
    c = q.city_skill(city_scored({"GOOD": (2.0, 20.0), "WEAK": (20.0, 5.0), "EVEN": (7.5, 10.0)}))
    one = c[c["lead_day"] == 1].set_index("city_code")["evidence"]
    assert one["GOOD"] == "better_than_persistence"
    assert one["WEAK"] == "worse_than_persistence"
    assert one["EVEN"] == "no_clear_difference"


def test_city_skill_never_pools_lead_days_and_counts_months():
    c = q.city_skill(city_scored({"A": (2.0, 20.0)}, days=60))
    assert sorted(c["lead_day"]) == [1, 2] and c["forecasts"].eq(60).all()
    assert c["months"].eq(3).all()  # 5 Jan to 5 Mar
    assert not c.duplicated(["forecast_set", "view", "city_code", "model", "lead_day"]).any()


def test_city_with_too_few_forecasts_or_weeks_gets_no_range():
    few = q.city_skill(city_scored({"A": (2.0, 20.0)}, days=49))
    assert few["evidence"].eq("insufficient").all() and few["skill_range_low"].isna().all()
    enough = q.city_skill(city_scored({"A": (2.0, 20.0)}, days=50))
    assert enough["evidence"].eq("better_than_persistence").all()
    pd.testing.assert_frame_equal(enough, q.city_skill(city_scored({"A": (2.0, 20.0)}, days=50)))


def test_city_skill_counts_missing_truth_and_drops_rows_without_persistence():
    d = city_scored({"A": (2.0, 20.0)}, days=60)
    d.loc[d["issue_date"] < "2026-01-08", "issue_day_truth"] = "no qualifying truth on issue day"
    d.loc[d["issue_date"] == "2026-02-01", "persistence_pm25"] = np.nan
    c = q.city_skill(d)
    assert c["without_own_truth"].eq(3).all() and c["forecasts"].eq(59).all()
    assert q.city_skill(pd.DataFrame()).empty


# ---------------------------------------------------------------- nothing changes


def test_the_evaluation_changes_no_forecast(tmp_path):
    issued = pd.DataFrame([issued_row(issue=d, at=d + 1.2 * DAY, pm=81.5)
                           for d in pd.date_range("2026-11-01", "2026-11-20")])  # fmt: skip
    before = issued.copy()
    truth = truth_table(days=80)
    scored, _ = q.build({"truth": truth, "issued": issued, "cams": None})
    pd.testing.assert_frame_equal(issued, before)  # inputs untouched
    assert scored["predicted_pm25"].eq(81.5).all()  # values scored as issued


# ---------------------------------------------------------------- open data and page


@pytest.fixture
def lake(tmp_path, monkeypatch):
    """A warehouse with the tables quality.read_inputs needs, and two issued files."""
    from airtrace.publish import open_data

    truth = truth_table(days=80)
    con = duckdb.connect(str(tmp_path / "warehouse.duckdb"))
    for schema in ("airtrace_intermediate", "airtrace_gold", "airtrace_staging"):
        con.execute(f"create schema {schema}")
    con.register("t", truth)
    d = "cast(local_date as date)"
    for sql in (
        f"intermediate.int_city_truth_daily as select city_code, {d} as local_date, truth_pm25",
        f"gold.fct_forecast_features as select city_code, {d} as local_date, truth_pm25, "
        "24 as cams_hours",
        "gold.fct_source_comparison_hourly as select city_code, "
        "cast(local_date as timestamp) as ts_utc, truth_pm25 as best_truth_pm25",
        "staging.stg_weather_hourly as select city_code, cast(local_date as timestamp) "
        "as ts_utc, false as weather_is_missing, 'era5' as weather_product",
        f"intermediate.int_cams_forecast_daily as select city_code, {d} as issue_date, "
        f"{d} + 1 as target_date, 1 as lead_day, truth_pm25 * 0.6 as predicted_pm25",
    ):
        con.execute(f"create table airtrace_{sql} from t")
    con.close()
    # one folder per issue day, as forecast/predict.py writes them (DuckDB reads the folder
    # name as the issue_date column)
    for d in pd.date_range("2026-11-01", "2026-11-30"):
        folder = tmp_path / "forecast" / "issued" / f"issue_date={d.date()}"
        folder.mkdir(parents=True)
        old = pd.DataFrame([issued_row(issue=d, at=d + 1.2 * DAY)])  # issued before P0.3
        old.to_parquet(folder / "forecasts__old.parquet", index=False)
    keep = ("forecast_quality", "forecast_city_skill", "forecast_ranges")
    monkeypatch.setattr(open_data, "TABLES", {k: open_data.TABLES[k] for k in keep})
    return tmp_path


def digest(folder: Path) -> dict:
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in folder.rglob("*.parquet")}


def test_open_data_publishes_the_quality_table_and_leaves_forecasts_alone(lake):
    from airtrace.publish import open_data

    before = digest(lake / "forecast")
    meta = open_data.export(lake, lake / "open")
    assert digest(lake / "forecast") == before  # issued forecasts are never rewritten
    assert meta["tables"]["forecast_quality"]["rows"] > 0
    t = pd.read_parquet(lake / "open/forecast_quality.parquet")
    assert set(t["forecast_set"]) == {"live"}
    assert t["provenance"].eq("not_recorded").all()  # old files: not recorded, not stale
    assert not t["group"].isin(["stale", "unavailable"]).any()
    assert "cams" in set(t["model"])
    assert (lake / "open/forecast_quality.csv").exists()
    assert "forecast_ranges" not in meta["tables"]  # no backtest here to learn from
    c = pd.read_parquet(lake / "open/forecast_city_skill.parquet")
    assert set(c["city_code"]) == {"LHE"} and set(c["view"]) == {"first", "latest"}
    assert c["evidence"].eq("insufficient").all()  # 30 forecasts


def test_open_data_skips_the_quality_table_before_any_forecast(lake):
    import shutil

    from airtrace.publish import open_data

    shutil.rmtree(lake / "forecast")
    meta = open_data.export(lake, lake / "open")
    assert not {"forecast_quality", "forecast_city_skill"} & set(meta["tables"])


# the experts' page, rendered with Streamlit's AppTest
DASH = Path(__file__).resolve().parents[1] / "dashboard"


def page_script(dash, data, lang):
    import sys

    import pandas as pd
    import streamlit as st

    sys.path.insert(0, dash)
    st.session_state.setdefault("lang", lang)
    import views.forecasts as page

    tables = {
        "forecast_quality": pd.read_parquet(data),
        "forecast_city_skill": pd.read_parquet(data.replace("_quality", "_city_skill")),
        "forecasts_latest": pd.read_parquet(data.replace("forecast_quality", "forecasts_latest")),
        "cities": pd.DataFrame(
            {
                "city_code": ["LHE", "KHI", "GWD"],
                "city_name": ["Lahore", "Karachi", "Gwadar"],
                "city_name_ur": ["لاہور", "کراچی", "گوادر"],
            }
        ),
        "forecast_scorecard": pd.DataFrame(
            {
                "forecast_set": ["backtest", "live"],
                "city_code": "ALL",
                "season": "All year",
                "model": "combined",
                "lead_day": 1,
                "mae": 10.0,
                "rmse": 12.0,
                "forecasts": 100,
                "skill_vs_persistence_pct": 5.0,
            }
        ),  # fmt: skip
    }
    page.table = lambda name: tables[name].copy()
    page.has = lambda name: name in tables
    page.render()


@pytest.fixture
def quality_file(tmp_path):
    truth, feats, bt = backtest_inputs_data(gap_days=["2026-11-10", "2026-11-11", "2026-11-12"])
    issued = pd.DataFrame([issued_row(issue=d, at=d + 1.2 * DAY)
                           for d in pd.date_range("2026-11-20", "2026-11-25")])  # fmt: skip
    _, summary = q.build({"truth": truth, "features": feats, "backtest": bt, "issued": issued,
                          "truth_hours": None, "weather": None, "cams": None})  # fmt: skip
    path = tmp_path / "forecast_quality.parquet"
    summary.to_parquet(path, index=False)
    city = q.city_skill(city_scored({"LHE": (20.0, 5.0), "KHI": (2.0, 20.0)}))
    now = pd.DataFrame([issued_row(model="combined", city="KHI", **recorded("stale", 17))])
    now.to_parquet(tmp_path / "forecasts_latest.parquet", index=False)  # Lahore: none now
    live = city.assign(forecast_set="live", view="latest", evidence="insufficient")
    pd.concat([city, live]).to_parquet(tmp_path / "forecast_city_skill.parquet", index=False)
    return str(path)


def render_page(data, lang="en", fset=None):
    pytest.importorskip("streamlit")
    from streamlit.testing.v1 import AppTest

    sys.path.insert(0, str(DASH))
    at = AppTest.from_function(page_script, kwargs={"dash": str(DASH), "data": data, "lang": lang})
    at.run(timeout=30)
    assert not at.exception, at.exception
    if fset:
        at.radio[0].set_value(fset).run()
        assert not at.exception, at.exception
    return at


def test_experts_page_shows_groups_sizes_and_evidence(quality_file):
    at = render_page(quality_file)
    assert at.subheader[-2].value == "Accuracy by input data quality"
    df = at.dataframe[-2].value
    assert df["group_label"].iloc[0] == "All forecasts"
    labels = list(df["group_label"])
    assert "Shown: complete" in labels and "Withheld: sensor data more than 2 days old" in labels
    small = df[df["forecasts"] < q.MIN_FORECASTS]
    assert small["evidence_label"].eq("Too few forecasts to judge").all()
    assert small["range"].eq("–").all()
    assert any("reconstructed" in c.value for c in at.caption)


def test_experts_page_live_keeps_versions_apart_and_says_not_recorded(quality_file):
    at = render_page(quality_file, fset="live")
    df = at.dataframe[-2].value
    assert set(df["view_label"]) == {"First issued", "Latest issued"}
    assert "Not recorded (older forecast)" in set(df["group_label"])
    assert not df["group_label"].str.contains("stale|Withheld", case=False).any()
    assert any("not recorded', not 'stale'" in c.value for c in at.caption)


def test_experts_page_in_urdu(quality_file):
    at = render_page(quality_file, lang="ur")
    assert at.subheader[-2].value == "ان پٹ ڈیٹا کے معیار کے لحاظ سے درستگی"
    assert "تمام پیش گوئیاں" in set(at.dataframe[-2].value["group_label"])


def test_experts_page_lists_weak_cities_first_and_names_unscored_ones(quality_file):
    at = render_page(quality_file)
    assert at.subheader[-1].value == "City by city: is the forecast worth using?"
    df = at.dataframe[-1].value
    assert list(df["name"]) == ["Lahore", "Karachi"]
    assert list(df["evidence_label"]) == ["Worse than persistence", "Better than persistence"]
    assert any("Better than persistence in **1 of 2** cities" in m.value for m in at.markdown)
    assert any("Not scored here" in c.value and "Gwadar" in c.value for c in at.caption)
    assert any("sensors have since stopped" in c.value for c in at.caption)


def test_experts_page_live_city_results_are_not_presented_as_findings(quality_file):
    at = render_page(quality_file, fset="live")
    assert at.dataframe[-1].value["evidence_label"].eq("Too few forecasts to judge").all()
    assert any("too few to judge any city" in w.value for w in at.warning)
    assert not any("Better than persistence in" in m.value for m in at.markdown)


def test_experts_page_city_section_in_urdu(quality_file):
    at = render_page(quality_file, lang="ur")
    assert at.subheader[-1].value == "شہر بہ شہر: کیا پیش گوئی فائدہ مند ہے؟"
    assert any("گوادر" in c.value for c in at.caption)


@pytest.mark.parametrize("fset", [None, "live"])
def test_a_good_past_result_is_not_shown_as_a_reliable_current_forecast(quality_file, fset):
    at = render_page(quality_file, fset=fset)
    df = at.dataframe[-1].value.set_index("name")
    assert df.loc["Karachi", "now"] == "⛔ Withheld: data 17 days old"
    assert df.loc["Lahore", "now"] == "No forecast of ours now"
    note = [w.value for w in at.warning if "does not apply to the current forecast" in w.value]
    assert len(note) == 1 and "Karachi" in note[0] and "Lahore" not in note[0]


def test_current_state_uses_the_public_page_rule():
    """Every state the public rule can give has words here, in both languages."""
    sys.path.insert(0, str(DASH))
    import forecast_rules as fr
    from i18n import STR

    cases = [("complete", 0), ("partial", 1), ("stale", 2), ("stale", 3), ("unavailable", None),
             (None, None), ("odd", 0)]  # fmt: skip
    for status, age in cases:
        en, urdu = STR[f"cs_now_{fr.display_state('combined', status, age)}"]
        assert en and urdu
    for state in fr.WITHHELD:
        assert "Withheld" in STR[f"cs_now_{state}"][0]


def test_menus_follow_a_language_switch_and_keep_the_choice(quality_file):
    """Switching to Urdu on an open page: a menu kept under one key showed its old English
    text in the browser, so each language needs its own widget, with the choice carried over."""
    at = render_page(quality_file)
    menus = lambda: [*at.radio, *at.selectbox]  # noqa: E731
    day = lambda: next(m for m in menus() if m.key.startswith("cs_day"))  # noqa: E731
    day().set_value(2).run()  # the day after (buttons at the top of the page since UI-4)
    before = [s.key for s in menus()]
    at.session_state["lang"] = "ur"
    at.run()
    assert not at.exception, at.exception
    assert len(at.selectbox) == 3 and len(before) == len(menus()) >= 5
    assert not set(before) & {s.key for s in menus()}
    assert day().value == 2
