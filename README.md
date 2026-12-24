# AirTrace

[![CI](https://github.com/ZoyaJabeen468/AirTrace/actions/workflows/ci.yml/badge.svg)](https://github.com/ZoyaJabeen468/AirTrace/actions/workflows/ci.yml)
[![Pipeline](https://github.com/ZoyaJabeen468/AirTrace/actions/workflows/pipeline.yml/badge.svg)](https://github.com/ZoyaJabeen468/AirTrace/actions/workflows/pipeline.yml)

**A transparent air quality data platform for Pakistan: what people actually breathe in 20 cities, how
far each data source can be trusted, and how good the forecasts really are.**

- **Live dashboard (English / اردو):** https://airtrace-pakistan.streamlit.app
- **Open dataset (CC BY 4.0):** https://huggingface.co/datasets/ZoyaJabeen/airtrace-open

AirTrace collects air quality, weather, ground-sensor and satellite fire data twice a day, processes it
through a Bronze → Silver → Gold pipeline and publishes the result as a documented open dataset and a
bilingual dashboard.

## What it adds to public tools

| Analytic | What it does |
|---|---|
| **Best-estimate PM2.5** | Low-cost sensors calibrated per brand against reference monitors (error −32 % to −38 % on held-out data); the CAMS model adjusted to sensor data where there are none (−21 % in a leave-one-city-out test). Every value says what it is (● sensor measured, ● calibrated, ◐ partly estimated, ○ computer estimate) and how fresh its newest sensor reading is; cities with only 1–2 sensors now show those sensors (tested: still about twice as close as the estimate). [Method and results](docs/CALIBRATION.md), [labels and limits](docs/DATA_QUALITY.md) |
| **Source reliability score** | Monthly 0–100 score per sensor and model: completeness, validity (stuck / outlier checks) and agreement with the best ground truth |
| **Upwind smoke risk** | Satellite fires upwind of each city in the last 48 h, weighted by fire power and distance. A warning sign, not proof of cause: it adds only a small signal beyond today's pollution (stated on the site with the numbers) |
| **Forecast scorecard** | LightGBM, LSTM and their average (the published forecast) for the next 2 days, walk-forward backtested against CAMS and "tomorrow = today": the average beats "tomorrow = today" by 10.5% (next day) and 13.5% (day after). Also scored by input quality (open table `forecast_quality`): that edge holds when the issue day has its own sensor data; without it, misses are about 24% larger on matched days (range 7–46%) and the edge is no longer clear. City by city (`forecast_city_skill`) it is clearly better in 10 of 14 cities for the next day; Quetta, Sukkur and Hyderabad show no clear gain. Live results are still too few to judge ([details](docs/DATA_QUALITY.md)) |
| **Daily smog alerts** | Twice a day, every city whose air is expected to be Unhealthy or worse today or tomorrow gets one message in Urdu and English with what to do: free phone notifications via [ntfy](https://ntfy.sh) (topic `airtrace-pk` or e.g. `airtrace-pk-lahore`), a banner on the site, and an RSS/JSON feed in the open dataset. Once per city and day, again only if it gets worse. Every message carries a code that the site's "Is this alert real?" check confirms, because free ntfy topics accept posts from anyone ([SECURITY.md](docs/SECURITY.md)) |
| **Real-time alerts** | Kafka + Spark Structured Streaming: rolling averages, EPA threshold alerts in Urdu and English in under 10 s |

## Architecture (zero-cost)

| Layer | Technology |
|---|---|
| Ingestion | Python (Open-Meteo / CAMS, ERA5, OpenAQ, NASA FIRMS) |
| Data lake (Bronze / Silver) | Parquet on Hugging Face Hub (private) |
| Processing | Apache Spark (PySpark) |
| Warehouse (Gold) | dbt on BigQuery (sandbox) and DuckDB; 115 data tests + 4 unit tests |
| Orchestration | Apache Airflow DAG, run twice a day on GitHub Actions, with retries and run records |
| Forecasting | LightGBM, PyTorch LSTM |
| Streaming + alerts | Apache Kafka, Spark Structured Streaming, Telegram bot |
| Serving | Open dataset on Hugging Face; Streamlit dashboard on Streamlit Community Cloud |

## Repository

```
src/airtrace/      ingestion, Spark jobs, warehouse loaders, forecasting, streaming, calibration, publishing
dbt/               staging -> intermediate -> gold models, tests, seeds (sensor calibration)
airflow/dags/      the batch pipeline DAG
dashboard/         Streamlit app (11 pages, English / Urdu, phone-friendly)
tests/             pytest suite (run in CI with the Airflow DAG checks)
docs/              PLAN (roadmap + fixes), SETUP, CALIBRATION (generated report), LEARNING (notes)
```

Start with [docs/SETUP.md](docs/SETUP.md). The roadmap and the list of fixes are in [docs/PLAN.md](docs/PLAN.md).

## Known limits

- Reference monitors stopped reporting in Feb 2026, so the sensor calibration cannot be re-checked until they return.
- 3 of the 20 cities have no ground sensors and several have only a few, so their values are often the adjusted model (labelled as such).
- The upwind smoke score does not model smoke transport or plume height, and cannot see fires hidden by cloud.
- Urdu text and health advice still await review by a native speaker and a doctor.
- A student project, not an official air quality advisory.

## Data sources and licences

Air quality and weather data by Open-Meteo.com (CC BY 4.0); contains modified Copernicus Atmosphere
Monitoring Service and Climate Change Service information. Ground sensors via OpenAQ: AirGradient and
Hawa Nama (CC BY 4.0), Clarity (CC0), AirNow (US public domain); the StateAir monitors have no stated
licence, so their readings are used only inside aggregates. Fires: NASA FIRMS. Each provider's licence is
re-checked against OpenAQ on every run (`dbt/seeds/provider_licence.csv`). Full credits are in the
[dataset card](https://huggingface.co/datasets/ZoyaJabeen/airtrace-open). AirTrace is non-commercial.
