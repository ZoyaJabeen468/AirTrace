# AirTrace

**A transparent air quality data platform for Pakistan, with source reliability scoring and smoke attribution.**

AirTrace automatically collects air quality, weather and satellite fire data for 20 Pakistani cities and processes it through a Bronze → Silver → Gold (medallion) pipeline. On top of that it adds three analytics that public tools don't offer:

- **Source reliability score**: how far each data source can be trusted, per city
- **Wind-aware fire attribution**: which crop fires were upwind of a city, not just nearby
- **Forecast scorecard**: how accurate published smog forecasts have really been

## Architecture (zero-cost version)

| Layer | Technology |
|---|---|
| Ingestion | Python (Open-Meteo, NASA FIRMS, OpenAQ) |
| Data lake (Bronze/Silver) | Parquet on Hugging Face Hub |
| Processing | Apache Spark (PySpark) |
| Warehouse (Gold) | BigQuery (sandbox) + dbt; DuckDB for development |
| Orchestration | Apache Airflow, scheduled on GitHub Actions |
| Streaming + alerts | Apache Kafka, Spark Structured Streaming, Telegram |
| Dashboard | Streamlit |

## Status

Phase 0: foundation. See [docs/PLAN.md](docs/PLAN.md) for the roadmap and [docs/SETUP.md](docs/SETUP.md) to get started.

## Data sources

Open-Meteo (CC BY 4.0), NASA FIRMS, OpenAQ. Full attribution will be listed in the dataset card.
