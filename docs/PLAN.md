# AirTrace: Start-up Plan

*v0.3, 11 December 2026. Organised module by module. Zero-cost, no-card, nothing installed on Windows.*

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
| Scheduled pipeline runs | Airflow scheduler | **GitHub Actions cron** runs the **Airflow DAG** with Airflow's CLI (`airflow dags test`) | The pipeline is defined once, as an Airflow DAG. Actions only provides the always-on clock and machine (4 CPU / 16 GB, Java preinstalled). Verified: Airflow 3.4.1, all 9 tasks green in 14 min (12 Dec 2026). |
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

## 4. Module-by-module roadmap

We build **one Chapter 1 module at a time**, in dependency order. A module is **done** when every feature (FE) works, has tests, and has learning notes. Each module's section in `docs/LEARNING.md` also doubles as material for the report chapters on design and implementation.

Legend: ✅ done · 🔄 in progress · ⬜ not started

| Order | Module | Features (Chapter 1) | Status |
|---|---|---|---|
| 0 | **Foundation** (repo, config, secrets, CI) | M8 FE-3 (CI) | ✅ |
| 1 | **M1 Batch Data Ingestion** | FE-1 air quality ✅ · FE-2 weather ✅ · FE-3 fires ✅ · FE-4 historical backfill ✅ (running on GitHub) · FE-5 Bronze storage ✅ | ✅ |
| 2 | **M3 Distributed Data Processing** (Spark → Silver) | FE-1 clean/units/types · FE-2 dedup + missing hours · FE-3 fire–city geospatial join · FE-4 Parquet Silver | ✅ |
| 3 | **M4 Data Warehouse & Transformation** (dbt → Gold) | FE-1 load to BigQuery ✅ · FE-2 staging/intermediate/Gold models ✅ · FE-3 docs + lineage ✅ | ✅ |
| 4 | **M5 Data Quality & Source Reconciliation** | FE-1 56 dbt tests ✅ · FE-2 cross-source comparison ✅ · FE-3 stuck/missing/outlier detection ✅ · FE-4 reliability score ✅ | ✅ |
| 5 | **M6 Wind-Aware Fire Attribution** | FE-1 fires within 50/100/300 km · FE-2 upwind fires (24–48 h) · FE-3 daily attribution score · FE-4 score vs next-day PM2.5 | ✅ |
| 6 | **M8 Orchestration & Monitoring** (Airflow) | FE-1 DAGs in order ✅ · FE-2 retries + run status ✅ · FE-3 CI ✅ | ✅ |
| 7 | **M7 Forecasting & Forecast Scorecard** | FE-1 store forecasts (CAMS + ours, append-only) ✅ · FE-2 LightGBM + LSTM, walk-forward backtest ✅ · FE-3 vs persistence (MAE/RMSE) ✅ · FE-4 by city/season/horizon ✅ | ✅ |
| 8 | **M2 Real-Time Streaming & Alerts** | FE-1 Kafka topics ✅ · FE-2 rolling averages ✅ · FE-3 alert events ✅ · FE-4 Urdu/English Telegram ✅ (dry-run until the bot secrets are set) | ✅ |
| 9 | **M9 Dashboard & Open Data** | FE-1 map/rankings/trends ✅ · FE-2 fires/attribution/forecasts ✅ · FE-3 reliability + scorecard ✅ · FE-4 open dataset ✅ (built every run; public once `HF_OPEN_REPO` is set) | ✅ |

**Why this order:**
- **M3 → M4 → M5/M6:** each needs the previous one's output (clean data, then warehouse tables, then analytics).
- **M8 (Airflow) after M6:** it orchestrates steps, so the steps must exist first.
- **M7 after M8:** the models need the full history plus daily refreshed features.
- **M2 late:** nothing depends on it, and it needs Codespaces.
- **M9 last:** it displays everything else.

## 5. M1 FE-4: historical backfill (built 11 Dec 2026)

- **Open-Meteo air quality + weather:** hourly data from 4 Aug 2022 to the present, all 20 cities, fetched in yearly chunks.
- **NASA FIRMS archive (SP + NRT):** same period, 5-day windows, 4 instruments.
- **OpenAQ history:** a best-effort fetch for active sensors (many are new, so history is short).
- Written to `bronze/<source>_history/…` and recorded in a backfill manifest. It's **resumable**: chunks that already exist are skipped.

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
- **ERA5 `boundary_layer_height` is empty for Jan–Jun 2024** (all 20 cities; every other weather variable is complete). Found in the first Silver build. Silver leaves it null (6 months can't be interpolated). Action: re-fetch those two backfill chunks later; if it's still empty, Module 6 falls back to wind speed only for that period.
- **OpenAQ renamed its location fields to snake_case on 12 Dec 2026** (`datetimeLast` → `datetime_last`, `isMonitor` → `is_monitor`). The 12 Dec 07:45 collection got 0 sensors while reporting "ok", and Silver lost the reference-monitor flag. Fixed: the collector and Spark read both names, the collector fails loudly on 0 active sensors, and dbt tests check freshness and the reference-monitor count. The 12 Dec morning OpenAQ readings are recovered by the next collections (72-hour look-back).
- **Reference monitors stop: StateAir Lahore/Islamabad in Feb–Mar 2025, AirNow in Feb 2026.** After that, sources are judged against the *calibrated* low-cost consensus (Fix 1).

## 9. Professional-grade fixes (after Chapter 1, from Dec 2026)

A review of the finished project listed its flaws; they are fixed one at a time, each built,
checked against data, tested, documented and deployed before the next.

| # | Fix | Status |
|---|---|---|
| 1 | **Best-truth PM2.5:** calibrate low-cost sensors per provider against reference monitors, adjust CAMS to sensor data, make the best estimate the headline everywhere ([CALIBRATION.md](CALIBRATION.md)) | ✅ 16 Dec 2026 |
| 2 | Native-speaker review of Urdu text; doctor review of health advice | ⬜ (needs people) |
| 3 | **Upwind smoke risk:** rename "fire attribution", measure what it adds beyond today's PM2.5, state its limits on the site; old tables deprecated until 31 Mar 2027 | ✅ 16 Dec 2026 |
| 4 | **Licences:** each provider's licence recorded (seed), checked against OpenAQ every run (export stops on a change), unlicensed readings not republished per sensor, required Copernicus / Open-Meteo / OpenAQ / FIRMS notices in card and site | ✅ 16 Dec 2026 |
| 5 | **Growth + freshness:** measured first (compute steady; storage and downloads grow); deterministic Silver files (unchanged partitions cost nothing), Bronze cached between runs, weekly history squash + monthly snapshot tags; freshness check every 3 h opens/closes a GitHub issue; dashboard warns when data is old | ✅ 16 Dec 2026 |
| 6 | **Daily smog alerts without Telegram:** today/tomorrow per city from our forecast (or corrected CAMS, marked as estimate); Urdu + English with advice; free phone notifications via ntfy (per-city topics, no account), site banner + "Get alerts" page, RSS/JSON feed; once per city and day, again only if worse; Telegram still used if a bot is ever added | ✅ 20 Dec 2026 |
| P0-1 | **Secure the public alerts:** free ntfy topics accept posts from anyone (verified) and reserving them costs money, so every message now carries a code checked against the write-protected official feed on the site ("Is this alert real?"); token-authenticated publishing ready (`NTFY_TOKEN`, fail-closed `NTFY_REQUIRE_AUTH`); 401/403 fails the run; no secrets in logs; no duplicates on retry ([SECURITY.md](SECURITY.md)) | ✅ 20 Dec 2026 (detection; prevention needs a paid plan) |
| P0-2 | **Data transparency:** every value labelled sensor measured / calibrated / partly estimated / computer estimate / no data, with sensor counts and freshness from the observation time (Fresh ≤ 16 h, Delayed ≤ 28 h, Old ≤ 7 days); 1–2 sensors now used for the displayed value (Abbottabad regression; leave-one-out: 1 sensor 14.4 vs estimate 23.7–27.2 µg/m³) while the 3-sensor consensus stays the truth for forecasts and scores; new `city_status` table; ranking filter, hollow map rings for estimates, gaps instead of filled days; dbt unit tests ([DATA_QUALITY.md](DATA_QUALITY.md)) | ✅ 20 Dec 2026 |
| P0-2b | **Alert safeguard and disagreeing sensors:** the 7-day CAMS multiplier for smog alerts uses a day's own value only when it is sensor-checked (monitor, 3+ sensors, 2 agreeing sensors in 75 %+ of hours) or a pure estimate, else CAMS × the 3+-sensor ratio; national ratio below 3 usable days; feed shows the multiplier and its basis. 2 sensors that disagree (> 2× and > 30 µg/m³ apart, set from 133k pair-hours) are flagged per hour and day and shown on the dashboard. City page shows raw CAMS and the alert's corrected estimate side by side; banner marks estimates; Urdu filter keeps its choice; data column visible in Urdu ([DATA_QUALITY.md §4](DATA_QUALITY.md)) | ✅ 21 Dec 2026 |
| P0-3.1 | **Forecast input provenance:** every newly issued forecast records `issued_at_utc`, `truth_latest_date`, `truth_age_days`, `truth_hours_on_issue_day`, `cams_hours_on_issue_day`, `weather_source` (era5 / forecast_model / mixed) and `input_day_status` (complete / partial / stale / unavailable); published in `forecasts_latest`, older forecasts shown as `not_recorded`. Describes inputs only: predictions identical before and after (66 of 66). Steps 2–8 of P0.3 await approval | ✅ 22 Dec 2026 |
| P0-3.2 | **Stale forecast protection (display only):** the public city page withholds our forecast when the newest qualifying sensor truth is more than 2 days old or inputs were unavailable (reason shown, raw CAMS kept and labelled as a model estimate); partial days and 2-day-old truth are shown with a warning; complete ones with when and from what they were made; older forecasts say freshness was "not recorded" (never classed as stale). The experts' page keeps every model value with input state, sensor-data age and what the public sees. Rules in `dashboard/forecast_rules.py`; models, values, CAMS, alerts and schedule unchanged. Steps 3–8 await approval | ✅ 22 Dec 2026 |
| P0-3.2b | **Alert provenance transparency (approach B of the alert audit):** alert days and outlook rows that use our forecast carry its recorded inputs (`forecast_input_day_status`, `forecast_truth_latest_date`, `forecast_truth_age_days`, `forecast_issued_at_utc`, `forecast_input_note`); new messages, the smog banner, the "Get alerts" page and the city page say when it was made from stale, unavailable, partial or not-recorded inputs, in English and Urdu. Alert values, levels, source choice, multipliers and repeat rules unchanged: rebuilt from the same published inputs, old and new code give identical results | ✅ 23 Dec 2026 |
| P0-3.3 | **Forecast scoring by input quality (evaluation only):** `forecast/quality.py` and the open table `forecast_quality` score backtest (input state reconstructed) and live forecasts (state as recorded; older ones `not_recorded`) by input group, first-issued and latest-issued versions apart, every model and raw CAMS against persistence known at issue time on the same rows, with week-block bootstrap ranges and an evidence label; compact table on the experts' Forecasts page. Finding: without the issue day's own truth, backtest forecasts miss by ~24 % more than on matched days (same city, month, lead day; range 7–46 %); the raw 65 % gap is inflated by Sukkur's winter; the exact 2-day line is neither supported nor refuted; live evidence insufficient. Models, forecasts, thresholds and alerts unchanged. | ✅ 23 Dec 2026 |
| P0-3.4 | **Per-city forecast skill (evaluation only):** `quality.city_skill` and the open table `forecast_city_skill` say for each city, model and lead day whether the forecast beats persistence, with a week-block range and an evidence label; on the experts' Forecasts page, weakest city first. Backtest: better in 10 of 14 cities (next day) and 9 of 14 (day after), worse in none; Quetta, Sukkur and Hyderabad show no clear difference, Abbottabad has too little data; live too few everywhere. Models, forecasts, thresholds and alerts unchanged. | ✅ 23 Dec 2026 |
| P0-3.5 | **Range and track record on the city page:** under our forecast, a range from past errors (new open table `forecast_ranges`) and the average past miss next to that of repeating the last sensor day. A range is shown only where it passed a check on months it had not seen, October to December included: 16 of 28 city and day combinations pass. Neither appears for withheld or warned forecasts; no confidence figures. Models, forecasts, thresholds and alerts unchanged. Steps 6–8 await approval | ✅ 24 Dec 2026 |
| P0-3.6 | **Clear forecast labels (display only):** each forecast card says it is a prediction, for which day (today / tomorrow, from the reader's date in Pakistan, never from the lead day), when it was made and up to which day it had qualifying sensor data; the experts' table has the same three columns. Only what was recorded is shown: older forecasts and CAMS get no invented issue time. Withheld forecasts explain why newer readings from 1–2 sensors do not count. Values, rules and alerts unchanged (60 cards of 20 cities identical before and after, both languages). Steps 7–8 await approval | ✅ 24 Dec 2026 |
| P0-3.7 | **Test period and sample-size warning:** forecasts issued from 21 Dec 2026 on only judge, nothing is tuned on them. The past-year test now stops before that day (it had no end date and had begun to take in the new days); a test fails if the forecast method or a limit for judging changes unnoticed. The experts' page says when there are too few real forecasts for the chosen day, how many there are and how many it takes (50 over at least 4 weeks), and shows the test period on its own. Models, forecast values, alerts, thresholds, schedule and schemas unchanged ([DATA_QUALITY.md](DATA_QUALITY.md)). Step 8 awaits approval | ✅ 26 Dec 2026 |
| UI-1 | **Professional design (presentation only):** shared design tokens (`dashboard/style.py`, `theme.py`) and components (`components.py`); navy header with a fixed language switch; Today page with a 20-city strip, clickable map and city rows; city, comparison, fires, alerts and experts' pages rebuilt on the same parts; measured, partly estimated, estimated and predicted values look different; Urdu fully right-to-left; phone and tablet layouts. Tests cover colours, contrast, chart settings and untranslated text. Forecasts, alerts, sensor rules, thresholds and schemas unchanged | ✅ 24 Dec 2026 |
| 7 | **LSTM fixed and combined:** learns the change from today, early stopping, 3 networks averaged: −6.3% → +7.1% vs persistence (next day). Alone still just behind LightGBM, so the site shows the **average of both**: +10.5% / +13.5% (beats both models, 10–11 of 14 months) | ✅ 19 Dec 2026 |

