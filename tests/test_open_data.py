"""Module 9: the open-data export and its dataset card (no real warehouse needed)."""

from __future__ import annotations

import json

import duckdb
import pytest

from airtrace.publish import open_data


@pytest.fixture
def tiny_warehouse(tmp_path, monkeypatch):
    con = duckdb.connect(str(tmp_path / "warehouse.duckdb"))
    con.execute("create schema airtrace_gold")
    con.execute(
        "create table airtrace_gold.dim_city as "
        "select * from (values ('LHE', 'Lahore', 'لاہور', 31.5, 74.3), "
        "('KHI', 'Karachi', 'کراچی', 24.9, 67.0)) t(city_code, city_name, city_name_ur, lat, lon)"
    )
    con.execute(
        "create table airtrace_gold.fct_city_daily as select 'LHE' as city_code, "
        "date '2026-12-11' as local_date, 110.5 as pm25_mean"
    )
    con.close()
    monkeypatch.setattr(
        open_data,
        "TABLES",
        {
            "cities": ("dim_city", "select * from airtrace_gold.dim_city order by city_code", True),
            "city_daily": ("fct_city_daily", "select * from airtrace_gold.fct_city_daily", False),
            "forecasts_latest": (None, "select 1 as never_run", True),
        },
    )
    return tmp_path


def test_export_writes_parquet_csv_and_metadata(tiny_warehouse):
    out = tiny_warehouse / "open"
    meta = open_data.export(tiny_warehouse, out)

    assert (out / "cities.parquet").exists() and (out / "cities.csv").exists()
    assert (out / "city_daily.parquet").exists()
    assert not (out / "city_daily.csv").exists()  # big tables: Parquet only
    # no issued forecasts in the lake yet: the table is skipped, not a crash
    assert "forecasts_latest" not in meta["tables"]
    assert meta["tables"]["cities"]["rows"] == 2
    assert ["city_name_ur", "VARCHAR"] in meta["tables"]["cities"]["columns"]
    assert json.loads((out / "metadata.json").read_text(encoding="utf-8")) == meta
    # Urdu survives the round trip to CSV
    assert "لاہور" in (out / "cities.csv").read_text(encoding="utf-8")


def test_export_removes_files_from_the_previous_run(tiny_warehouse):
    out = tiny_warehouse / "open"
    out.mkdir()
    (out / "old_table.parquet").write_bytes(b"stale")
    open_data.export(tiny_warehouse, out)
    assert not (out / "old_table.parquet").exists()


def test_dataset_card_documents_every_column(tiny_warehouse, tmp_path):
    meta = open_data.export(tiny_warehouse, tiny_warehouse / "open")
    manifest = tmp_path / "manifest.json"
    manifest.write_text(
        json.dumps(
            {
                "nodes": {
                    "model.airtrace.dim_city": {
                        "name": "dim_city",
                        "resource_type": "model",
                        "description": "One row per city.\n  Twenty cities.",
                        "columns": {"city_name_ur": {"description": "City name in Urdu."}},
                    },
                    "test.x": {"name": "x", "resource_type": "test", "columns": {}},
                }
            }
        ),
        encoding="utf-8",
    )
    docs = open_data.dbt_docs(manifest)
    assert docs["dim_city"]["description"] == "One row per city. Twenty cities."

    card = open_data.dataset_card(meta, docs)
    assert card.startswith("---\nlicense: cc-by-4.0")
    assert "  - config_name: cities\n    data_files: cities.parquet" in card
    assert "| `cities` | 2 | Parquet, CSV | One row per city. Twenty cities. |" in card
    assert "| `city_name_ur` | VARCHAR | City name in Urdu. |" in card
    assert "NASA FIRMS" in card and "Copernicus" in card  # sources are credited


def test_push_is_skipped_without_a_public_repo(monkeypatch):
    monkeypatch.delenv("HF_OPEN_REPO", raising=False)
    assert open_data.main(["push"]) == 99  # Airflow shows the task as skipped


def test_deprecated_tables_name_a_published_replacement_and_a_date():
    from datetime import date

    for old, (new, until) in open_data.DEPRECATED.items():
        assert old in open_data.TABLES and new in open_data.TABLES
        assert date.fromisoformat(until) > date(2026, 12, 16)


def test_dataset_card_warns_about_deprecated_tables_and_lists_changes():
    meta = {
        "refreshed_at_utc": "2026-12-16T00:00:00+00:00",
        "tables": {
            "upwind_smoke_daily": {"rows": 1, "columns": [], "csv": True},
            "fire_attribution_daily": {"rows": 1, "columns": [], "csv": True},
        },
    }
    card = open_data.dataset_card(meta, {})
    assert "**Deprecated: use `upwind_smoke_daily`; published until 2027-03-31.**" in card
    assert "## Changes" in card and "upwind smoke risk" in card
