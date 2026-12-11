# AirTrace: Start-up Plan

*v0.2, 11 December 2026. Zero-cost, no-card, nothing installed on Windows.*

## 1. Constraints

| Constraint | Decision |
|---|---|
| Solo developer, first data engineering project | Build in small vertical slices. Every phase adds learning notes to `docs/LEARNING.md`. |
| **No changes to Windows** | No WSL2, Docker Desktop, PATH or registry changes. On the laptop: only a Python virtual environment **inside the project folder**. Already installed: Python 3.12, Git, Java. |
| **No card, so no paid cloud** | Only services with a free tier that needs no card (table below). |
| 16 GB RAM laptop | Enough for editing, tests and dbt-on-DuckDB. Heavy services (Kafka, Airflow UI, Spark at scale) run in the cloud. |
| Forecasts and smog-season data can't be backfilled | The hourly/daily collector goes live first, in week 1. |

## 2. Where everything runs (all free, no card)

| Component | Chapter 1 plan | Zero-budget version | Why |
|---|---|---|---|
| Code + CI | GitHub, GitHub Actions | **Same** (public repo, which gets unlimited Actions minutes) | Public also fits the "open and reproducible" vision. API keys live in GitHub Secrets, never in code. |
| Scheduled pipeline runs | Airflow scheduler | **GitHub Actions cron** runs the **Airflow DAG** with Airflow's CLI (`airflow dags test`) | The pipeline is defined once, as an Airflow DAG. Actions only provides the always-on clock and machine (4 CPU / 16 GB, Java preinstalled). *To verify in Phase 4.* |
| Data lake (Bronze/Silver) | Google Cloud Storage | **Hugging Face Hub dataset repo** (free object storage, versioned, Parquet-native) | GCS needs a card. HF is free, built for datasets, readable directly by DuckDB/pandas/Spark, and doubles as the **open dataset** (BO-7). Storage sits behind one interface (`fsspec`), so moving to GCS later is a config change. |
| Warehouse (Gold) | BigQuery | **BigQuery sandbox** (Google login only, no card) | Same SQL and tools. Limits: 10 GB storage, 1 TB queries/month, tables expire after 60 days, no `MERGE`/`INSERT`. dbt rebuilds every table in full each day, which is fine at our data size. |
| Development warehouse | — | **DuckDB** on the laptop (a single file, no install) | Fast, offline, free. The same dbt project targets both DuckDB and BigQuery. |
| Spark | Docker cluster | **PySpark local mode** inside GitHub Actions / Codespaces | Same code; no Windows Spark setup problems. |
| Kafka + Spark Streaming + Airflow UI | Docker on laptop | **GitHub Codespaces** (cloud Linux with Docker; Student Pack gives GitHub Pro: 180 core-hours/month, i.e. about 90 h on a 2-core/8 GB machine or 45 h on 4-core/16 GB) | Started when developing or demoing, stopped afterwards. |
| Alerts | Telegram bot | **Same**, plus a fallback: the hourly batch job also sends alerts, so subscribers get them even when streaming is off | Streaming runs during demos/tests, where <60 s latency (BO-4) is measured. |
| Dashboard | Streamlit / Looker Studio | **Streamlit Community Cloud** (free, deploys from GitHub) | Public URL, no server to manage. |
| Google Drive | — | Optional: report drafts and manual backups | Not a lake: it doesn't work well with Spark or BigQuery, and it's a weak choice to defend in interviews. |

### Accounts you need (all free, none ask for a card)
1. **GitHub**: ✅ account `ZoyaJabeen468`, **Student Developer Pack active** (verified 2 Dec 2025, expires 1 Dec 2027)
2. **Hugging Face**: huggingface.co
3. **Google Cloud console with your Gmail**: console.cloud.google.com, then BigQuery. Choose the sandbox and **do not** start the free trial (the trial asks for a card).
4. **NASA FIRMS MAP_KEY**: https://firms.modaps.eosdis.nasa.gov/api/map_key/
5. **OpenAQ API key**: https://explore.openaq.org/register
6. *(Phase 7)* **Telegram** bot through @BotFather

Open-Meteo needs no account.

## 3. Changes from Chapter 1 (add to Limitations)
1. **Storage:** Hugging Face Hub replaces GCS. The design is storage-agnostic, so it can move to GCS with a configuration change.
2. **Warehouse:** the BigQuery sandbox replaces paid BigQuery. Gold tables are rebuilt in full daily instead of loaded incrementally.
3. **Scheduling:** GitHub Actions provides the scheduler and compute for the Airflow DAG. The Airflow UI runs in Codespaces for monitoring and demos.
4. **Streaming:** it runs on demand rather than 24/7. Batch alerts cover the gaps.
5. **Spark:** runs in local mode on a single machine (strengthens LI-6).
6. GitHub may delay scheduled workflows at busy times, and it disables them in repos inactive for 60 days. Pushing regularly avoids that.

None of these changes the objectives BO-1 to BO-7.

## 4. Phases

| # | Phase | Deliverables | Ch.1 link | Done when |
|---|---|---|---|---|
| 0 | **Foundation** | Accounts, Git repo, project venv, repo layout, `cities.yaml`, `.env` handling, CI (lint + tests) | M8 FE-3 | CI is green on GitHub |
| 1 | **Ingestion to Bronze** | Collectors: Open-Meteo AQ, weather, **AQ forecast snapshots**, FIRMS, OpenAQ. Raw files partitioned `source=/date=` on HF Hub. Hourly + daily Actions schedules. | M1 FE-1,2,3,5 | Bronze grows on its own every day |
| 1b | **Backfill** | Open-Meteo history from about mid-2022, FIRMS archive | M1 FE-4, BO-2 | 3+ years per city |
| 2 | **Spark to Silver** | Clean, units, dedup, hourly gaps, fire-to-city distance/bearing join, Parquet | M3 | Silver passes schema and row-count checks |
| 3 | **dbt to Gold** | Staging, intermediate, marts (`fct_air_hourly`, `fct_air_daily`, `fct_fire_impact`, `dim_city`, `dim_source`), 30+ tests, docs | M4, M5 FE-1, BO-3 | `dbt build` passes on DuckDB **and** BigQuery sandbox |
| 4 | **Airflow** | DAG (ingest, Spark, dbt, analytics), retries, run log. Executed daily by Actions; UI in Codespaces. | M8 FE-1,2, BO-1 | 7 days in a row with no manual steps |
| 5 | **Analytics** | Source reliability score, wind-aware fire attribution | M5 FE-2–4, M6, BO-5 | Daily scores per city |
| 6 | **ML + scorecard** | Persistence baseline, XGBoost, then LSTM, with SHAP; scorecard | M7, BO-6 | Scorecard + model report |
| 7 | **Streaming + alerts** | Simulated sensors, Kafka, Structured Streaming, alerts topic, Telegram (Urdu/English) | M2, BO-4 | <60 s latency measured |
| 8 | **Dashboard + open data** | Streamlit Cloud app, dataset card on HF | M9, BO-7 | Public URLs work |

Phases 0 and 1 are urgent because of the smog season. The rest follows at your pace.

## 5. Phase 0 checklist

**You:** create the accounts in section 2 (items 1–5).
**Claude:** builds the repo skeleton and CI; writes `docs/SETUP.md` (creating the venv, where each key goes); writes Phase 0 learning notes.

## 6. Repository layout

```
AirTrace/
├── config/cities.yaml          # 20 cities + FIRMS bounding box
├── src/airtrace/
│   ├── common/                 # config, logging, storage (local / HF / GCS)
│   ├── ingestion/              # open_meteo.py, firms.py, openaq.py
│   └── streaming/              # producers, simulator, alert bot
├── spark_jobs/                 # Bronze → Silver
├── dbt/                        # dbt project (duckdb dev / bigquery prod)
├── airflow/dags/
├── ml/
├── dashboard/                  # Streamlit app
├── docker/                     # compose file used in Codespaces
├── .devcontainer/              # Codespaces definition
├── data/                       # local lake for development (git-ignored)
├── tests/
├── docs/                       # PLAN, SETUP, LEARNING
└── .github/workflows/          # ci.yml, collect.yml, pipeline.yml
```

## 7. Open items
- **Deadline / milestones:** still needed for a weekly schedule.
- **OpenAQ coverage:** probably only Lahore, Islamabad, Karachi and Peshawar. To be verified in Phase 1.
- **City list:** draft in `config/cities.yaml`. Review it.

## 8. Known data issues (found during Phase 1, 11 Dec 2026)
- **OpenAQ HTTP 500 on about 31 of 151 active PK sensors** (newer sensor IDs, ≥ 15.9M). Every endpoint fails for them, including sensor metadata, so it's a server-side problem. The collector skips them and records the error in the run manifest; coverage is about 79%. Re-check periodically.
- **VIIRS_SNPP_NRT** has had no data since 2 Nov 2026. It's kept in the collector (it returns 0 rows), and NOAA-20/21 + MODIS cover the gap.
