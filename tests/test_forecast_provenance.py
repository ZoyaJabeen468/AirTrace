"""P0.3 step 1: every issued forecast records what the models could see when it was made.

The provenance columns describe the inputs; they must never change a prediction.
"""

from __future__ import annotations

from datetime import datetime

import duckdb
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from airtrace.forecast import predict
from airtrace.forecast.predict import (
    PROVENANCE_COLUMNS,
    day_status,
    issue_forecasts,
    provenance,
    read_issue_day_inputs,
    weather_label,
)
from airtrace.publish import open_data
from airtrace.warehouse import load_bq

ISSUE = pd.Timestamp("2026-12-15")
AFTER_DAY = datetime(2026, 12, 16, 3, 15)  # 08:15 PKT the next morning: the day is over
EVENING = datetime(2026, 12, 15, 15, 15)  # 20:15 PKT on the issue day itself


def feats(rows):
    """fct_forecast_features rows: (city, date, truth or None, cams hours)."""
    return pd.DataFrame(
        [
            {"city_code": c, "local_date": pd.Timestamp(d), "truth_pm25": t, "cams_hours": h}
            for c, d, t, h in rows
        ]
    )


def one(df, city):
    return df.set_index("city_code").loc[city]


# ---------------------------------------------------------------- status of the issue day


def test_fresh_truth_on_a_finished_day_is_complete():
    f = feats([("LHE", "2026-12-14", 120.0, 24), ("LHE", "2026-12-15", 130.0, 24)])
    p = one(provenance(f, ISSUE, AFTER_DAY, ["LHE"], pd.Series({"LHE": 24}), None), "LHE")
    assert p["truth_latest_date"] == ISSUE.date()
    assert p["truth_age_days"] == 0
    assert p["truth_hours_on_issue_day"] == 24
    assert p["cams_hours_on_issue_day"] == 24
    assert p["input_day_status"] == "complete"


def test_stale_truth_says_how_old_it_is():
    f = feats([("GRW", "2026-12-05", 150.0, 24), ("GRW", "2026-12-15", None, 24)])
    p = one(provenance(f, ISSUE, AFTER_DAY, ["GRW"], pd.Series(dtype=int), None), "GRW")
    assert str(p["truth_latest_date"]) == "2026-12-05"
    assert p["truth_age_days"] == 10
    assert p["truth_hours_on_issue_day"] == 0  # looked it up: none (not "unknown")
    assert p["input_day_status"] == "stale"


def test_missing_truth_is_unavailable_not_stale():
    f = feats([("LRK", "2026-12-15", None, 24)])
    p = one(provenance(f, ISSUE, AFTER_DAY, ["LRK"], pd.Series(dtype=int), None), "LRK")
    assert p["truth_latest_date"] is None and pd.isna(p["truth_age_days"])
    assert p["input_day_status"] == "unavailable"


@pytest.mark.parametrize(
    ("age", "cams", "ended", "expected"),
    [
        (0, 24, True, "complete"),
        (0, 24, False, "partial"),  # the evening run: the issue day is not over
        (1, 24, True, "partial"),  # truth only from the day before
        (0, 18, True, "partial"),  # CAMS hours missing
        (2, 24, True, "stale"),
        (10, 24, False, "stale"),
        (None, 24, True, "unavailable"),
        (0, 0, True, "unavailable"),  # no CAMS on the issue day
    ],
)
def test_day_status_rules(age, cams, ended, expected):
    assert day_status(age, cams, ended) == expected


def test_issue_day_ends_at_midnight_pakistan_time():
    f = feats([("ISB", "2026-12-15", 60.0, 24)])

    def status(at):
        return one(provenance(f, ISSUE, at, ["ISB"], None, None), "ISB")["input_day_status"]

    assert status(EVENING) == "partial"
    assert status(datetime(2026, 12, 15, 18, 59)) == "partial"
    assert status(datetime(2026, 12, 15, 19, 0)) == "complete"  # 00:00 PKT 16 Dec


# ---------------------------------------------------------------- weather source


@pytest.mark.parametrize(
    ("products", "label"),
    [
        ("era5", "era5"),
        ("forecast_model", "forecast_model"),
        ("era5,forecast_model", "mixed"),
        (None, None),
        ("", None),
    ],
)
def test_weather_source_is_the_product_actually_used(products, label):
    assert weather_label(products) == label


def test_weather_source_and_truth_hours_come_from_the_warehouse():
    con = duckdb.connect()
    con.execute("SET TimeZone = 'UTC'")
    con.execute("create schema airtrace_gold")
    con.execute("create schema airtrace_staging")
    # 15 Dec in Pakistan = 14 Dec 19:00 UTC .. 15 Dec 18:00 UTC
    con.execute(
        "create table airtrace_gold.fct_source_comparison_hourly as select * from (values "
        "('LHE', timestamptz '2026-12-14 19:00:00+00', 100.0), "  # 00:00 PKT 15 Dec: counts
        "('LHE', timestamptz '2026-12-15 18:00:00+00', 110.0), "  # 23:00 PKT 15 Dec: counts
        "('LHE', timestamptz '2026-12-15 19:00:00+00', 120.0), "  # 00:00 PKT 16 Dec: not
        "('LHE', timestamptz '2026-12-15 10:00:00+00', null)"  # no truth that hour
        ") t(city_code, ts_utc, best_truth_pm25)"
    )
    con.execute(
        "create table airtrace_staging.stg_weather_hourly as select * from (values "
        "('LHE', timestamptz '2026-12-15 01:00:00+00', false, 'era5'), "
        "('LHE', timestamptz '2026-12-15 02:00:00+00', false, 'forecast_model'), "
        "('KHI', timestamptz '2026-12-15 02:00:00+00', false, 'forecast_model'), "
        "('ISB', timestamptz '2026-12-15 02:00:00+00', true, null)"
        ") t(city_code, ts_utc, weather_is_missing, weather_product)"
    )
    truth, weather = read_issue_day_inputs(con, ISSUE)
    assert truth.to_dict() == {"LHE": 2}
    assert weather_label(weather.get("LHE")) == "mixed"
    assert weather_label(weather.get("KHI")) == "forecast_model"
    assert weather.get("ISB") is None  # only a missing hour: no source


def test_missing_metadata_tables_leave_fields_empty_not_zero():
    con = duckdb.connect()
    truth, weather = read_issue_day_inputs(con, ISSUE)  # neither table exists
    assert truth is None and weather is None
    f = feats([("LHE", "2026-12-15", 130.0, 24)])
    p = one(provenance(f, ISSUE, AFTER_DAY, ["LHE"], truth, weather), "LHE")
    assert pd.isna(p["truth_hours_on_issue_day"])  # unknown, not 0
    assert p["weather_source"] is None
    assert p["input_day_status"] == "complete"  # still known from the features


# ---------------------------------------------------------------- no future information


def test_provenance_never_reads_days_after_the_issue_day():
    f = feats(
        [
            ("GRW", "2026-12-05", 150.0, 24),
            ("GRW", "2026-12-15", None, 24),
            ("GRW", "2026-12-16", 155.0, 10),  # truth that arrived after the issue day
        ]
    )
    p = one(provenance(f, ISSUE, AFTER_DAY, ["GRW"], None, None), "GRW")
    assert str(p["truth_latest_date"]) == "2026-12-05"
    assert p["input_day_status"] == "stale"


# ---------------------------------------------------------------- the real issuing code


@pytest.fixture(scope="module")
def synthetic_features():
    pytest.importorskip("lightgbm")
    from test_forecast import synthetic  # tests/ is on the path (no __init__.py)

    return synthetic(days=300)


def test_issue_forecasts_adds_provenance_and_keeps_the_predictions(synthetic_features):
    f = synthetic_features
    now = datetime(2026, 12, 22, 3, 15)
    out = issue_forecasts(f, ["lightgbm"], now, pd.Series({"AAA": 24, "BBB": 20}), None)
    assert set(PROVENANCE_COLUMNS) <= set(out.columns)
    assert (out["issued_at_utc"] == now).all()  # the run's own clock, not invented
    assert out["input_day_status"].eq("complete").all()

    # the same forecasts with the provenance taken away = the forecasts of the old code
    from airtrace.forecast.backtest import model_factory, to_long
    from airtrace.forecast.features import make_supervised

    issue = predict.latest_complete_day(f)
    sup = make_supervised(f[f["local_date"] <= issue])
    rows = sup[sup["issue_date"] == issue]
    old = to_long(rows, model_factory("lightgbm").fit(sup).predict(rows), "lightgbm", issue)
    keys = ["model", "city_code", "issue_date", "target_date", "lead_day"]
    m = old.merge(out, on=keys, suffixes=("_old", "_new"))
    assert len(m) == len(old)
    assert (m["predicted_pm25_old"] == m["predicted_pm25_new"]).all()


def test_an_unfinished_next_day_changes_nothing(synthetic_features):
    """Data after the issue day (a half-collected day, absurd truth) must not reach the
    features or the provenance: the forecasts stay exactly the same."""
    f = synthetic_features
    now = datetime(2026, 12, 22, 3, 15)
    base = issue_forecasts(f, ["lightgbm"], now)
    last = f["local_date"].max()
    extra = f[f["local_date"] == last].assign(
        local_date=last + pd.Timedelta(days=1), truth_pm25=9999.0, cams_hours=8
    )
    more = issue_forecasts(pd.concat([f, extra], ignore_index=True), ["lightgbm"], now)
    assert base["issue_date"].equals(more["issue_date"])
    assert (base["predicted_pm25"].to_numpy() == more["predicted_pm25"].to_numpy()).all()
    assert (base["truth_latest_date"] == more["truth_latest_date"]).all()


# ---------------------------------------------------------------- publishing, old files


def write_issued(folder, issue, provenance_cols: bool, issued_at):
    folder.mkdir(parents=True, exist_ok=True)
    df = pd.DataFrame(
        {
            "model": ["combined", "combined"],
            "city_code": ["LHE", "LHE"],
            "issue_date": [pd.Timestamp(issue).date()] * 2,
            "target_date": [(pd.Timestamp(issue) + pd.Timedelta(days=k)).date() for k in (1, 2)],
            "lead_day": [1, 2],
            "predicted_pm25": [150.0, 160.0],
            "trained_until": [pd.Timestamp(issue).date()] * 2,
            "issued_at_utc": [pd.Timestamp(issued_at)] * 2,
        }
    )
    if provenance_cols:
        df["truth_latest_date"] = pd.Timestamp(issue).date()
        df["truth_age_days"] = pd.array([0, 0], dtype="Int64")
        df["truth_hours_on_issue_day"] = pd.array([22, 22], dtype="Int64")
        df["cams_hours_on_issue_day"] = pd.array([24, 24], dtype="Int64")
        df["weather_source"] = "forecast_model"
        df["input_day_status"] = "complete"
    df.to_parquet(folder / "forecasts.parquet", index=False)


@pytest.fixture
def warehouse(tmp_path, monkeypatch):
    con = duckdb.connect(str(tmp_path / "warehouse.duckdb"))
    con.execute("create schema airtrace_intermediate")
    con.execute(
        "create table airtrace_intermediate.int_cams_forecast_daily as select 'LHE' as "
        "city_code, date '2026-12-15' as issue_date, date '2026-12-16' as target_date, "
        "1 as lead_day, 90.0 as predicted_pm25"
    )
    con.close()
    monkeypatch.setattr(
        open_data, "TABLES", {"forecasts_latest": open_data.TABLES["forecasts_latest"]}
    )
    return tmp_path


def test_old_forecast_files_publish_as_not_recorded(warehouse):
    write_issued(warehouse / "forecast/issued/issue_date=2026-12-14", "2026-12-14", False,
                 "2026-12-15 03:20")  # fmt: skip
    meta = open_data.export(warehouse, warehouse / "open")
    cols = dict(meta["tables"]["forecasts_latest"]["columns"])
    for c in ("issued_at_utc", *PROVENANCE_COLUMNS):
        assert c in cols  # the columns exist even when no file recorded them
    t = pd.read_parquet(warehouse / "open/forecasts_latest.parquet")
    ours = t[t["model"] == "combined"]
    assert ours["input_day_status"].eq("not_recorded").all()
    assert ours["truth_age_days"].isna().all() and ours["weather_source"].isna().all()
    assert ours["issued_at_utc"].notna().all()  # recorded since the start: kept as it was
    cams = t[t["model"] == "cams"]
    assert cams["input_day_status"].isna().all()  # not our model: provenance n/a


def test_new_and_old_files_mix_and_the_newest_wins(warehouse):
    issued = warehouse / "forecast/issued"
    write_issued(issued / "issue_date=2026-12-14", "2026-12-14", False, "2026-12-15 03:20")
    write_issued(issued / "issue_date=2026-12-15", "2026-12-15", True, "2026-12-16 03:20")
    open_data.export(warehouse, warehouse / "open")
    t = pd.read_parquet(warehouse / "open/forecasts_latest.parquet")
    ours = t[t["model"] == "combined"]
    assert str(ours["issue_date"].iloc[0]) == "2026-12-15"
    assert ours["input_day_status"].eq("complete").all()
    assert ours["truth_hours_on_issue_day"].eq(22).all()
    assert ours["weather_source"].eq("forecast_model").all()
    # the old file is still readable and untouched
    old = pd.read_parquet(issued / "issue_date=2026-12-14/forecasts.parquet")
    assert "input_day_status" not in old.columns and len(old) == 2


def test_bigquery_load_keeps_new_columns_whatever_file_comes_first(tmp_path):
    d = tmp_path / "forecast_issued"
    write_issued(d / "issue_date=2026-12-14", "2026-12-14", False, "2026-12-15 03:20")
    write_issued(d / "issue_date=2026-12-15", "2026-12-15", True, "2026-12-16 03:20")
    out = tmp_path / "combined.parquet"
    assert load_bq.combine_parquet(d, out, unify=True) == 4
    t = pq.read_table(out)
    assert "input_day_status" in t.column_names
    assert t.column("input_day_status").null_count == 2  # the old file's rows
    assert t.schema.field("issued_at_utc").type == pa.timestamp("us")
