# AirTrace Learning Guide

This guide grows with the project. Every phase adds:
1. **What we built**, in plain words
2. **Why** it was built this way, and what the alternatives were
3. **Key terms**, added to the glossary below
4. **Interview questions** you should be able to answer about it

Learning rule: before moving to the next phase, you should be able to explain the current one **out loud in 2 minutes** without notes.

---

## Part 1: The big picture (start here)

### What is data engineering?
Data science asks *"what does the data tell us?"* Data engineering makes sure the data **arrives, is correct, is organised and is ready to use**, every day and automatically. Most real-world time goes into data engineering.

### AirTrace in one paragraph (your elevator pitch)
> "AirTrace collects air quality, weather and satellite fire data for 20 Pakistani cities every hour. The raw data lands unchanged in a data lake (Bronze). Spark cleans and joins it (Silver). dbt then builds tested, documented analytics tables in BigQuery (Gold). Airflow schedules everything daily, and Kafka handles live readings for real-time smog alerts. On top of that I built three things existing tools don't have: a reliability score for each data source, a fire attribution score that uses wind direction, and a scorecard showing how accurate smog forecasts really are."

### The journey of one PM2.5 reading
```
Open-Meteo API ──(Python ingestion)──► Bronze: raw JSON, never changed
     ──(Spark: clean, fix units, deduplicate)──► Silver: tidy Parquet tables
     ──(dbt: model + test)──► Gold: fct_air_hourly in BigQuery
     ──► Dashboard / forecast model / reliability score
Airflow runs these steps in order every day and retries any that fail.
```

---

## Part 2: Glossary

Each term has a plain explanation and an **interview line**: one sentence you can say confidently.

### Pipelines and architecture

| Term | Plain meaning | Interview line |
|---|---|---|
| **Data pipeline** | A chain of automated steps that moves data from where it is created to where it is used. | "My pipeline goes from public APIs to a lake, then a warehouse, then a dashboard, with no manual steps." |
| **ETL vs ELT** | Extract-Transform-Load cleans data *before* storing it. Extract-Load-Transform stores raw data first and transforms it inside the warehouse. | "I use ELT: raw data is kept, so I can always re-transform it if my logic changes." |
| **Batch vs streaming** | Batch processes data in chunks on a schedule (daily). Streaming processes each event as it arrives (seconds). | "Batch builds history and analytics; streaming powers alerts that need under-60-second latency." |
| **Ingestion** | The step that pulls data into your system. | — |
| **Data lake** | Cheap storage for files of any shape (JSON, CSV, Parquet), usually object storage like GCS or S3. | — |
| **Data warehouse** | A database designed for analytical queries over large tables (BigQuery, Snowflake). | "The lake stores files cheaply; the warehouse makes them fast to query with SQL." |
| **Medallion architecture** | Three layers. **Bronze** is raw data exactly as received. **Silver** is cleaned and standardised. **Gold** is business-ready tables. | "Bronze lets me replay history, Silver is the single cleaned truth, Gold answers questions." |
| **Idempotent** | Running a job twice gives the same result as running it once (no duplicates). | "All my jobs are idempotent, so retries and re-runs are safe." |
| **Backfill** | Loading historical data for past dates. | "I backfilled about 4 years of hourly data once, then switched to daily increments." |
| **Incremental load** | Processing only the new data since the last run, not everything again. | — |
| **Partitioning** | Splitting data into folders or table segments by a key (usually date), so a query reads only what it needs. | "Bronze is partitioned by source and date, so a daily job reads one folder, not all of history." |
| **Schema** | The structure of the data: column names and types. | — |
| **Data lineage** | A map of where each table's data came from. | "dbt generates a lineage graph, so every Gold number can be traced to its source." |

### File formats

| Term | Plain meaning | Interview line |
|---|---|---|
| **JSON / CSV** | Text formats: easy to read, slow and large for analytics. | — |
| **Parquet** | A compressed **columnar** file format. It stores each column together, so reading 2 of 20 columns is fast. | "Silver is Parquet: about 10x smaller than CSV and much faster for analytical scans." |
| **Row vs columnar storage** | Row storage suits apps that read whole records. Columnar storage suits analytics that aggregate a few columns. | — |

### Apache Spark (big data processing)

| Term | Plain meaning |
|---|---|
| **Spark** | An engine that splits a big dataset into pieces and processes them in parallel, across cores or machines. |
| **DataFrame** | A table in Spark, similar to a pandas DataFrame but distributed. |
| **Driver / Executor** | The driver plans the work; executors do it. In local mode, both run on your machine. |
| **Lazy evaluation** | Spark only *plans* until you ask for a result (write, count), then optimises the whole plan at once. |
| **Partition (Spark)** | A chunk of data that one core processes. More partitions means more parallel work. |
| **Shuffle** | Moving data between partitions (for joins and group-bys). It is the most expensive operation. |
| **Structured Streaming** | Spark's streaming API: treats a live stream as a table that keeps growing. |
| **Window** | A time bucket for streaming aggregates, e.g. "average PM2.5 over the last 15 minutes". |
| **Watermark** | How long to wait for late events before closing a window. |

> **Interview line:** "Spark gives me parallel processing and one API for batch and streaming. I run it in local mode on 4 cores, but the same code would run on a cluster unchanged."

### Apache Kafka (event streaming)

| Term | Plain meaning |
|---|---|
| **Event / message** | One record, e.g. `{city: LHE, pm25: 210, time: ...}`. |
| **Topic** | A named channel of messages, e.g. `sensor-readings` and `smog-alerts`. |
| **Producer / Consumer** | A producer writes messages; a consumer reads them. |
| **Broker** | A Kafka server that stores topics. |
| **Partition (Kafka)** | A topic is split into partitions for parallelism; order is guaranteed within one partition. |
| **Offset** | A message's position in a partition. Consumers remember offsets so they can resume after a crash. |
| **Consumer group** | Several consumers sharing the work of one topic. |
| **KRaft** | Kafka's built-in coordination mode; it replaces the older ZooKeeper. |

> **Interview line:** "Kafka decouples producers from consumers. Sensors don't need to know who reads their data, and if the alert service goes down, messages wait in Kafka instead of being lost."

### Apache Airflow (orchestration)

| Term | Plain meaning |
|---|---|
| **Orchestration** | Running many tasks in the right order, on schedule, with retries and monitoring. |
| **DAG** | Directed Acyclic Graph: tasks plus arrows showing which must finish first, with no loops. |
| **Task / Operator** | A task is one step; an operator is the template for it (PythonOperator, BashOperator). |
| **Scheduler** | The Airflow process that starts DAG runs on time. |
| **Retries** | Automatically re-running a failed task, e.g. 3 times, 5 minutes apart. |
| **Catchup** | Airflow can automatically run missed past dates. |

> **Interview line:** "Airflow turns my pipeline from 'scripts I run by hand' into a scheduled, monitored system: if an API times out at 2 AM, it retries and logs the failure, and I don't lose data."

### dbt (data build tool)

| Term | Plain meaning |
|---|---|
| **dbt** | Lets you write transformations as SQL `SELECT` files; dbt turns them into tables in the right order. |
| **Model** | One `.sql` file that becomes one table or view. |
| **Source / ref()** | `source()` points to raw tables; `ref()` points to other models. dbt uses these to build the dependency graph. |
| **Staging, intermediate, marts** | The usual layers: rename and type-fix, then combine, then final tables. |
| **Materialisation** | How a model is stored: view, table or incremental. |
| **Tests** | Automatic checks: `not_null`, `unique`, `accepted_values`, `relationships`, plus custom ranges. |
| **dbt docs** | An auto-generated website with table descriptions and a lineage graph. |

> **Interview line:** "dbt brings software engineering to SQL: version control, tests that run on every build, and auto-generated documentation."

### Data modelling (warehouse design)

| Term | Plain meaning | AirTrace example |
|---|---|---|
| **Fact table** | Measurements or events: many rows, mostly numbers. | `fct_air_hourly` |
| **Dimension table** | Descriptions you filter or group by. | `dim_city`, `dim_source` |
| **Grain** | What one row means. | "one row = one city, one source, one hour" |
| **Star schema** | A fact table in the middle with dimension tables around it. | — |
| **Surrogate key** | An artificial ID column used for joins. | `city_key` |

### Data quality

| Dimension | Question it asks | AirTrace check |
|---|---|---|
| **Completeness** | Is anything missing? | Every city has 24 hours per day |
| **Uniqueness** | Any duplicates? | One row per city + source + hour |
| **Validity** | Are values possible? | PM2.5 between 0 and 2000 µg/m³ |
| **Consistency** | Do sources agree? | Open-Meteo vs OpenAQ difference |
| **Freshness** | Is the data recent? | Latest reading is under 3 hours old |

### Cloud and DevOps

| Term | Plain meaning |
|---|---|
| **GCS (Google Cloud Storage)** | Google's object storage, where the lake lives. |
| **BigQuery** | Google's serverless warehouse. You pay per data *scanned*, so partitioning saves money. |
| **Serverless** | No servers to manage; the cloud scales automatically. |
| **Docker image / container** | An image is a packaged app with its dependencies; a container is a running copy, isolated from your system. |
| **Docker Compose** | One file that starts several containers together (Kafka + Airflow + Postgres). |
| **CI (Continuous Integration)** | Tests run automatically on every code push (GitHub Actions). |
| **IaC / Terraform** | Creating cloud resources from code files instead of clicking in a console. |
| **Secrets** | API keys and passwords. They are never committed to Git; they live in `.env` or GitHub Secrets. |

### Machine learning and evaluation

| Term | Plain meaning |
|---|---|
| **Forecast horizon** | How far ahead you predict (24 h, 48 h). |
| **Persistence baseline** | "Tomorrow equals today." Any model that cannot beat this is useless. |
| **MAE / RMSE** | Average error, and an average error that punishes big misses more. Both are in µg/m³. |
| **Data leakage** | Accidentally using future information in training, which makes results look falsely good. |
| **Time-series split** | Train on the past and test on the future, never randomly shuffled. |
| **Gradient boosting (XGBoost)** | Many small decision trees, each correcting the previous one's errors. |
| **LSTM** | A neural network designed for sequences (time series). |
| **SHAP** | Explains which features pushed a prediction up or down. |

### Air quality domain

| Term | Plain meaning |
|---|---|
| **PM2.5 / PM10** | Particles smaller than 2.5 / 10 micrometres. PM2.5 reaches deep into the lungs. |
| **µg/m³** | Micrograms per cubic metre, the concentration unit. |
| **AQI** | Air Quality Index: converts concentrations to a 0–500 health scale. |
| **NO₂, O₃** | Nitrogen dioxide (traffic) and ozone. |
| **NASA FIRMS** | Satellite fire detections (MODIS/VIIRS) with location, time and **FRP** (Fire Radiative Power, i.e. intensity). |
| **Upwind** | In the direction the wind comes *from*, so smoke from an upwind fire travels toward the city. |
| **Bearing** | The compass direction from the city to a fire (0° = north). |
| **Haversine distance** | Distance between two points on Earth's surface. |
| **Model-based vs ground-based** | Open-Meteo values are estimates from an atmospheric model (CAMS); OpenAQ values come from physical sensors. |

---

## Part 3: Design decision, building with zero budget

**Likely interview question:** *"You had no cloud budget. How did you build a cloud data platform?"*

**Answer structure:**
1. **Separate the design from the vendor.** The architecture (lake, warehouse, orchestrator, stream) is the same as in industry; only the products behind each layer changed.
2. **Pick the free equivalent for each layer.** The lake is Hugging Face Hub instead of GCS. The warehouse is the BigQuery sandbox instead of paid BigQuery. GitHub Actions provides the compute and schedule that run the Airflow DAG.
3. **Keep it swappable.** All file access goes through one storage interface (`fsspec`). Moving from HF to GCS is one configuration value, not a rewrite.
4. **Know the trade-offs.** No incremental loads in the sandbox, so tables are rebuilt in full. That is fine at about 1M rows but wouldn't scale to billions. Streaming runs on demand, not 24/7.

**Terms this introduces:**

| Term | Meaning |
|---|---|
| **Vendor lock-in** | Code so tied to one provider that switching is expensive. A storage abstraction avoids it. |
| **fsspec** | A Python library that gives one file API for local disk, GCS, S3, HF and others. |
| **Sandbox** | A free, limited version of a service for learning and prototyping. |
| **Full refresh vs incremental** | Rebuilding a whole table each run, versus adding only new rows. Full refresh is simpler; incremental is cheaper at scale. |
| **Cron** | The classic syntax for schedules, e.g. `0 * * * *` means "every hour at minute 0". |
| **Runner** | The temporary virtual machine GitHub Actions starts for a job, then deletes afterwards. |
| **Codespace** | A cloud development machine with your repo and Docker, opened in the browser. |

---

## Part 4: Phase learning notes
*(Filled in as each phase is built.)*

### Phase 0: Foundation

**What we built:** an empty but professional project skeleton. That means a Python package, a validated city configuration, a safe way to handle secrets, automated tests, and CI that runs them on GitHub.

**Files and why each exists:**

| File | Purpose | Why it matters |
|---|---|---|
| `pyproject.toml` | Declares the package, its dependencies and tool settings | One standard file instead of scattered `requirements.txt` + `setup.py` |
| `src/airtrace/` | The code lives under `src/` | The "src layout" forces tests to use the *installed* package, so they catch packaging mistakes |
| `config/cities.yaml` | *What* we monitor | Adding a city needs no code change |
| `.env` / `.env.example` | *Secrets*, and a template showing which secrets exist | Keys never enter Git. Anyone can see what's needed without seeing your values |
| `.gitignore` | Files Git must never track | Protects `.env`, the local data lake and the venv |
| `.gitattributes` | Line-ending rules | Windows uses CRLF, Linux uses LF. Without this, every file looks "changed" across machines |
| `common/config.py` | Loads and **validates** configuration | Fail fast: a swapped lat/lon is caught at startup, not after a broken day of data |
| `tests/test_config.py` | 10 automated tests | Also tests the *real* `cities.yaml`, so a typo breaks CI, not the pipeline |
| `.github/workflows/ci.yml` | Runs lint + tests on every push | The green ✓ on GitHub proves the code works on a clean machine |
| `.venv/` | Project-local Python environment | Dependencies stay isolated from Windows and other projects |

**Key terms:**

| Term | Meaning |
|---|---|
| **Virtual environment (venv)** | A private folder of Python packages for one project. |
| **Editable install (`pip install -e .`)** | Installs your package so code changes take effect immediately, without reinstalling. |
| **Linter (ruff)** | Finds bugs and bad patterns without running the code. |
| **Formatter** | Rewrites code to one consistent style, so diffs show logic changes, not spacing. |
| **Unit test** | A small automatic check of one piece of logic. |
| **CI** | Continuous Integration: every push is tested automatically on a fresh machine. |
| **Fail fast** | Detect bad input as early as possible, with a clear message. |
| **12-factor config** | An industry principle: settings and secrets come from the environment, not from code. |

**Interview questions you should be able to answer:**
1. *How do you manage secrets?* "They're in a git-ignored `.env` locally and in encrypted GitHub Secrets for CI. The code reads both the same way through environment variables. `.env.example` documents which keys exist."
2. *Why validate config?* "A wrong coordinate would silently produce wrong fire distances for months. Validation turns that into an immediate, clear error."
3. *What does your CI do?* "On every push GitHub Actions installs the project on a clean Ubuntu machine, runs the linter and formatter checks, then the test suite. A failing check blocks bad code."
4. *Why test a config file?* "Config is part of the system. If someone adds a city with a typo, the test fails before the scheduled pipeline ever runs."

### Phase 1: Ingestion into Bronze

**What we built:** collectors for four sources, and a runner that saves their raw responses to the Bronze layer twice a day on GitHub Actions, with a log (manifest) of every run.

```
GitHub Actions (cron 03:15 & 15:15 UTC)
   └─ check_keys  →  ingestion.run
         ├─ Open-Meteo air quality   1 request, 20 cities, past 3 days + 5-day forecast
         ├─ Open-Meteo weather       1 request, 20 cities, incl. wind & boundary layer
         ├─ NASA FIRMS               4 satellites, fires in Pakistan + Indian Punjab
         └─ OpenAQ                   station list + hourly PM2.5 for ~150 active sensors
               ↓ gzip, one commit per run
   Hugging Face dataset repo: bronze/<source>/ingest_date=YYYY-MM-DD/<file>__<run_id>.gz
                              bronze/_runs/ingest_date=YYYY-MM-DD/run__<run_id>.json
```

**Design decisions (and the "why" interviewers want):**

| Decision | Why | Alternative rejected |
|---|---|---|
| Store raw responses **unchanged**, wrapped with `_meta` (request + fetch time) | If cleaning logic has a bug, we fix it and re-run Silver from Bronze. Nothing is lost | Cleaning while ingesting: a bug would destroy data permanently |
| **Append-only**: every file has a unique `run_id` | Bronze is a complete history. Re-runs never overwrite | Overwriting "latest.json": the history is lost |
| **Overlapping windows** (each run re-fetches 3 days) | A failed run is covered by the next one automatically. **Duplicates are expected** and removed in Silver | Fetching exactly "since last run": fragile, because one failure leaves a permanent gap |
| Partition by **ingestion date** | A single response spans past and future hours. The fetch date is the only stable key | Partitioning by event date: would split one response across folders |
| **Hive-style** folder names `ingest_date=2026-12-11` | Spark, DuckDB and BigQuery recognise `key=value` folders as a column automatically (partition pruning) | Plain `2026/12/11/` folders need manual parsing |
| **gzip** compression | JSON compresses about 10× and is still lossless | — |
| **Partial success** + exit code 1 | One API outage doesn't block the others, and the failure is still visible as a red ✗ | All-or-nothing, which loses good data |
| **Run manifest** per run | Lineage and monitoring: what ran, row counts, duration, errors. Evidence for BO-1 | Relying on console logs, which disappear |
| Saving **forecasts every run** | The forecast scorecard needs "what was predicted *then*". APIs only serve the latest forecast | — |
| **Retries with exponential backoff** + **rate limiting** | APIs fail transiently, and OpenAQ allows 60 requests/minute | Failing on the first timeout |
| **Secret redaction** in errors | The FIRMS key is inside the URL, and error messages include URLs | — |

**Key terms:**

| Term | Meaning |
|---|---|
| **REST API** | A web address you request data from, which answers in JSON or CSV. |
| **Query parameters** | The `?latitude=..&hourly=pm2_5` part of a request. |
| **HTTP status codes** | 200 = OK, 401/403 = bad key, 429 = too many requests, 5xx = server error. |
| **Rate limit** | The maximum requests a service allows per time window. |
| **Exponential backoff** | Waiting longer after each failure (2 s, 4 s, 8 s…) before retrying. |
| **Idempotent ingestion** | Running twice causes no harm: duplicates are expected and removed downstream. |
| **Ingestion time vs event time** | When we *received* the data, versus when it *happened*. |
| **Hive partitioning** | `column=value` folder names that query engines read as columns. |
| **Partition pruning** | A query on one date only reads that date's folder. |
| **Manifest** | A metadata file describing what a run produced. |
| **Cron** | `15 3,15 * * *` = minute 15 of hours 3 and 15, every day. |
| **NRT (Near Real-Time)** | Satellite data published within about 3 h of the pass, and less refined than the later "Standard Processing" (SP) archive. |
| **Analysis vs forecast** | A model's best estimate of the past/present, versus its prediction of the future. |
| **Mocking / fakes** | Tests replace real APIs with fake ones, so they're fast, offline and deterministic. |

**Interview questions:**
1. *Why keep a raw layer at all?* "Reproducibility. Bronze is the source of truth as received. If my Silver logic changes, I rebuild from Bronze instead of re-calling APIs, which may no longer serve old data, especially past forecasts."
2. *How do you handle API failures?* "Three layers: automatic retries with backoff for transient errors; partial success, so other sources still land; and overlapping 3-day windows, so the next run fills any gap. The failed run still shows red and is recorded in the manifest."
3. *Won't overlapping windows create duplicates?* "Yes, deliberately. Bronze is append-only; Silver deduplicates on (city, source, timestamp), keeping the most recent fetch. That trade-off is simpler and safer than tracking exact watermarks."
4. *How do you avoid leaking keys?* "Keys come from environment variables, set from GitHub Secrets. FIRMS puts the key in the URL, so every error message is passed through a redaction function before it's logged or saved."
5. *How do you test code that calls external APIs?* "I inject the HTTP session. In tests it's a fake that returns canned responses, so tests run offline in under a second and cover failure cases like a 500 error or a 200 response containing an error message."

### Module 1 FE-4: historical backfill

**What we built:** a one-time job that downloads about 4.3 years of history (Aug 2022 to now) into Bronze, running on GitHub Actions with the three sources **in parallel** on separate machines.

| Source | History | Chunk size | Chunks |
|---|---|---|---|
| Open-Meteo air quality (CAMS) | from 4 Aug 2022 | 1 quarter, all 20 cities | 18 |
| Open-Meteo weather (**ERA5**) | from 4 Aug 2022 | 1 quarter, all 20 cities | 18 |
| NASA FIRMS (4 instruments) | from 4 Aug 2022 | 5 days (API maximum) | 1,225 |
| OpenAQ (497 PM2.5 sensors) | each sensor's lifetime since Aug 2022 | 40 days per sensor | 4,222 |

**Why it's built like this:**

| Decision | Why |
|---|---|
| **Chunking** | APIs limit how much one request can return (FIRMS: 5 days; OpenAQ: 1,000 rows). Small chunks also mean a failure costs one chunk, not the whole job |
| **Deterministic file names** (`…__2023-01-01_2023-03-31.json.gz`) | The same chunk always maps to the same path, so "does this file exist?" answers "is this chunk done?" |
| **Resumable** (skip existing) | GitHub jobs stop after 6 h, and APIs fail. Re-running continues where it stopped, with nothing duplicated or lost. This is **idempotency** again |
| **Batched uploads** (every 25 files) | Bounded loss on a crash, and fewer commits than one per file |
| **Separate `_history` folders** | History and live data come from slightly different products (e.g. ERA5 vs forecast-model weather), so keeping them apart keeps lineage clear. Silver merges them |
| **SP archive, then NRT** (FIRMS) | SP (Standard Processing) is NASA's refined, quality-checked version. NRT is used only for recent months where SP doesn't exist yet |
| **ERA5 for past weather** | Reanalysis: decades of observations blended into a physics model. It's the scientific standard for "what the weather actually was" |
| **Matrix job** on GitHub | Three machines in parallel: ~2.5 h total instead of ~4 h in sequence |
| **Dry-run mode** | Shows the plan (how many chunks, which paths) before spending hours fetching |

**Key terms:**

| Term | Meaning |
|---|---|
| **Backfill** | Loading historical data once, before regular incremental loads continue. |
| **Chunking** | Splitting a big job into small independent pieces. |
| **Resumable / checkpointing** | Able to stop and continue later without redoing finished work. |
| **Reanalysis (ERA5)** | Past weather reconstructed by blending observations into a model; consistent in space and time. |
| **Reference-grade monitor** | An expensive, regulated instrument (e.g. the US Embassy monitors), used as ground truth to judge low-cost sensors. |
| **Matrix build** | One CI workflow definition that runs once per value of a variable, in parallel. |
| **Dry run** | Running a job's planning without its side effects. |

**Findings from the backfill:**
- Open-Meteo: **1,526,400 hourly values** with 0 failures, in about 6 minutes.
- OpenAQ has **5 reference-grade monitors** (US Embassy Lahore & Islamabad, AirNow Karachi, Peshawar, Islamabad) with data until early 2025 or 2026. They'll anchor the reliability score in Module 5.

**Interview questions:**
1. *How did you load 4 years of history?* "A chunked, resumable backfill: about 5,500 small requests with deterministic file names. It lists the lake first and skips finished chunks, so a timeout or API failure just means re-running it. Three sources ran in parallel as a GitHub Actions matrix."
2. *Why not one big request?* "APIs cap response sizes, big requests time out, and a single failure would waste hours. Small chunks make failures cheap and progress visible."
3. *Why are history and live data stored separately?* "They come from different products: ERA5 reanalysis vs the forecast model, SP vs NRT fire data. Keeping them apart in Bronze preserves lineage, and Silver decides how to merge them, preferring the refined version where both exist."

---

## Module 3: Distributed Data Processing (Bronze → Silver with Spark)

**In one sentence:** Spark reads every raw Bronze file, flattens, cleans, deduplicates and joins it, and writes tidy, typed Parquet tables: the **Silver** layer.

### What Silver contains

| Table | One row per | Built from |
|---|---|---|
| `cities` | city | `cities.yaml` |
| `air_quality_hourly` | city × hour, **complete hourly grid** | Open-Meteo AQ (history + live past hours) |
| `air_quality_forecasts` | city × forecast issue time × target hour | Open-Meteo AQ (live future hours) |
| `weather_hourly` | city × hour, complete grid | ERA5 (history), forecast model (recent) |
| `fires` | satellite fire detection | FIRMS, 4 instruments, SP + NRT |
| `fire_city` | fire × city within 300 km, with **distance + bearing** | `fires` × `cities` |
| `openaq_hourly` | sensor × hour | OpenAQ live + history |
| `openaq_sensors` | PM2.5 sensor + nearest monitored city | OpenAQ locations |

### How each Chapter 1 feature was built

| Feature | How |
|---|---|
| **FE-1** clean, standardise units, correct types | Nested JSON flattened with `arrays_zip` + `explode`; text → `double`/`timestamp`; all times **UTC**; FIRMS instruments mapped to one schema (VIIRS l/n/h and MODIS 0–100 confidence both become low/nominal/high); OpenAQ restricted to µg/m³, negatives dropped |
| **FE-2** duplicates + missing hours | **Window function** `row_number()` keeps one row per key (latest fetch wins; ERA5 beats forecast; NASA SP beats NRT). A **complete hourly grid** makes gaps visible, gaps ≤ 3 h are **linearly interpolated**, and the `is_imputed` / `is_missing` flags say which values are real |
| **FE-3** geospatial join | Fires × cities **broadcast join**, a cheap lat/lon box filter, then **haversine** distance and compass **bearing**; distance bands 0–50 / 50–100 / 100–300 km |
| **FE-4** Parquet Silver | zstd-compressed Parquet, Hive-partitioned (`year=`, `acq_month=`), plus a `_build.json` manifest with row counts, time ranges and a duplicate-key check |

### Spark concepts you can now explain

| Concept | Where it appears in AirTrace |
|---|---|
| **Local mode** (`local[*]`) | Driver + executors as threads on one machine. The same code runs on a cluster by changing one setting |
| **Lazy evaluation** | `parse → dedup → grid → interpolate` only *builds a plan*; work happens at `count()` / write, after Spark's optimiser (Catalyst) has optimised the whole chain |
| **Schema inference / schema-on-read** | Spark discovers JSON fields while reading. A field that never appears doesn't exist, hence the `opt()` helper for optional fields |
| **explode / posexplode / arrays_zip** | Turning one JSON document with parallel arrays into many rows |
| **Window functions** | `row_number` for deduplication; `last/first(ignorenulls)` for "previous/next known value" when interpolating |
| **Broadcast join** | The small `cities` table is copied to every worker, so the big `fires` table never needs a **shuffle** |
| **Shuffle** | Moving rows between partitions (group by, join). Expensive. We set `shuffle.partitions = 8` because the data is small |
| **Caching** | `df.cache()` before profiling and writing, so each table is computed once, not twice |
| **Partitioned Parquet** | `year=2024/` folders let later queries read only the years they need (**partition pruning**) |
| **Full rebuild** | Silver is recomputed from all of Bronze each run: simple, and it can't drift from Bronze. Fine for millions of rows; at billions you'd switch to incremental processing |

### Problems met (good interview stories)

1. **Spark can't write files on Windows without `winutils.exe`.** Instead of making a system change, `write_parquet` uses Apache Arrow on Windows (same Parquet output). On Linux (GitHub Actions) Spark writes natively.
2. **Time zones.** Spark computed in UTC, but Python showed times in Pakistan time (UTC+5), so tests saw 15:00 instead of 10:00. Lesson: store and compare times in **UTC** everywhere, and only convert for display.
3. **Missing fields.** Some OpenAQ locations have no `locality`, so Spark's inferred schema lacks it and the query fails. Fix: `opt()` returns a typed null for absent fields (defensive parsing).
4. **A window that was too wide crashed Spark.** To find the "next known value" for interpolation, the first version let every hour look at *all* later hours. That's about 38,000 × 38,000 comparisons per city (O(n²)), and Spark's JVM died. We only fill gaps of ≤ 3 hours, so a **bounded window** of 3 rows each way gives the same answer for a tiny fraction of the work. The tests didn't catch it because they used 10 rows, and the `count()` I timed didn't either, because Spark skipped the unused window columns (**column pruning**). Lesson: test with realistic data volumes, and know which parts of a query Spark actually runs.
5. **The driver ran out of room.** On Windows we write through Arrow, and `toArrow()` copies a whole table into the **driver** (the main Python/Java process). `fire_city` (every fire × every nearby city) passed Spark's 1 GB `maxResultSize` safety limit. Fix: write one month at a time. This is the classic "don't `collect()` big data to the driver" rule: on Linux, Spark's executors write the files directly, so nothing has to pass through the driver.
6. **The small-files problem.** Bronze has thousands of small files (one per backfill chunk), so downloading and opening them dominates the run time. A future improvement is **compaction**: merging small files into larger ones.

### Interview questions

1. *Why Spark for a few million rows?* "The data fits on one machine today, but Spark gives one API for batch and streaming (Module 2 uses Structured Streaming). The same code scales to a cluster unchanged, and the course is about distributed processing. I run it in local mode to stay within budget."
2. *How do you deduplicate?* "With a window function: partition by the natural key (city + hour), order by a priority (newest fetch, or better source first), and keep `row_number = 1`. The priority rule is explicit and documented, so the choice is reproducible."
3. *How do you handle missing data?* "I first make gaps explicit with a complete hourly grid, so they can't hide. Short gaps of up to 3 hours are linearly interpolated, longer gaps stay null, and every row has `is_imputed` / `is_missing` flags so analysts can filter."
4. *What's a broadcast join?* "When one side is small, like 20 cities, Spark copies it to every worker, so the big side stays where it is with no shuffle. I used it to pair fires with cities, plus a cheap bounding-box filter before the haversine maths."
5. *Why is the bearing important?* "It's the direction from the city to the fire. In Module 6, if the wind comes *from* that direction, smoke from the fire is carried towards the city: that's the 'wind-aware' part of the attribution score."

---

## Module 4: Data Warehouse & Transformation (Silver → Gold with dbt)

**In one sentence:** dbt turns the Silver tables into ready-to-use **Gold** tables with plain SQL, runs checks on them, and documents every table and column. The same project runs on **DuckDB** (laptop) and **BigQuery** (cloud).

### The three dbt layers

| Layer | Stored as | What it does | Example |
|---|---|---|---|
| **staging** (`stg_`) | views | 1:1 with Silver: clear names, chosen columns, no logic | `nitrogen_dioxide` → `no2`, `wind_direction_10m` → `wind_from_deg` |
| **intermediate** (`int_`) | views | joins and totals reused by several Gold tables | air quality + weather per city-hour; fires per city-day in 50/100/300 km rings |
| **Gold** (`dim_`, `fct_`) | tables | what the dashboard, alerts and analytics read | `fct_city_daily`, `fct_sensor_daily`, `fct_forecast_eval` |

**`dim_` vs `fct_` (star schema):** a **dimension** describes things (cities, sensors), and a **fact** records measurements of those things over time (PM2.5 per city per day). Facts link to dimensions by keys (`city_code`, `sensor_id`).

### Gold tables

| Table | One row per | Used by |
|---|---|---|
| `dim_city` | city | everything |
| `dim_sensor` | ground sensor (+ provider, reference grade, data coverage) | M5 reliability |
| `fct_city_hourly` | city × hour: air quality, weather and the EPA category | M2 alerts, M7 features |
| `fct_city_daily` | city × Pakistan-local day: PM2.5, weather, fires nearby, sensor average | dashboard, M6 |
| `fct_sensor_daily` | sensor × day, next to the CAMS model value for its city | M5 cross-source comparison |
| `fct_forecast_eval` | past forecast × target hour, next to ground-sensor truth | M7 scorecard |

### Key ideas

| Term | Meaning, and where it appears |
|---|---|
| **ELT** | Extract → Load → Transform: load the data into the warehouse first, then transform it there with SQL (dbt). The older ETL transformed before loading |
| **`ref()` and the DAG** | Models refer to each other with `{{ ref('stg_fires') }}`, so dbt knows the order to build them in and draws the **lineage graph** (which table feeds which) |
| **Materialization** | How a model is stored: a `view` (just a saved query, no storage) or a `table` (data stored, fast to read). Gold tables are tables because the dashboard reads them often |
| **Jinja macros** | Reusable SQL snippets. `local_date()` converts UTC to Pakistan time, and `pm25_category()` holds the EPA breakpoints in one place |
| **Adapter dispatch** | One macro with different SQL per database (DuckDB `ts + interval 5 hour` vs BigQuery `timestamp_add(...)`), so the same project runs on both |
| **dbt tests** | SQL that returns the rows breaking a rule: `unique`, `not_null`, `relationships` (every `city_code` exists in `dim_city`), `accepted_values`, and our own `unique_combination` (composite key). Module 5 adds many more |
| **dbt docs** | `dbt docs generate` builds a website listing every table, column description and the lineage graph |
| **Targets / profiles** | `dev` = DuckDB file, `prod` = BigQuery. Same code, different warehouse |
| **Load job** | The free way to put files into BigQuery. Queries and storage are what count against the sandbox limits |

### Decisions you can defend

1. **Local days in Pakistan time.** A "daily average" uses the Pakistan calendar day (UTC+5). Pakistan has no daylight saving, so a fixed offset is exact.
2. **Daily sensor values need ≥ 18 of 24 hours.** Otherwise a sensor that worked for 2 hours would stand for the whole day.
3. **Forecasts are checked against ground sensors, not the model's own past hours.** We found that Open-Meteo's "past hours" come from the same CAMS run as the forecast. Comparing them gave an error of exactly 0, which is fake accuracy. Truth must be independent of the thing being checked.
4. **Full rebuilds, no `MERGE`.** The BigQuery sandbox doesn't allow DML (`INSERT`, `MERGE`), so every Gold table is rebuilt in full (`CREATE OR REPLACE TABLE`). At our size that takes seconds.

### First findings from Gold

- **Lahore, Aug 2022 – Dec 2026:** 659 "Unhealthy" days, 175 "Very unhealthy", 9 "Hazardous" and only 2 "Good" days.
- **Ground sensors read about 30 µg/m³ higher than the CAMS model** on average, and even reference-grade monitors read +32. The model *under*-estimates pollution, which is the core argument for Module 5 (source reconciliation).

### Interview questions

1. *Why dbt instead of Python scripts?* "Transformations are SQL in version control, with dependencies (`ref`), tests and documentation built in. Anyone who knows SQL can read the pipeline, and the lineage graph shows exactly where a number comes from."
2. *What's the difference between staging, intermediate and marts?* "Staging is a clean 1:1 copy of each source; intermediate holds reusable joins; marts (Gold) are shaped for the people who use them. Logic lives in exactly one place, so a fix propagates everywhere."
3. *How does one project run on DuckDB and BigQuery?* "Two targets in `profiles.yml`, and adapter dispatch for the few SQL functions that differ, like timestamp arithmetic."
4. *How do you know the Gold tables are right?* "dbt tests on every build: primary keys are unique, foreign keys exist in their dimensions, categories are from an allowed list. A failing test stops the pipeline before bad data reaches the dashboard."
5. *Tell me about a data bug you found.* "The forecast error came out as exactly zero, which was too good to be true. It turned out the 'actual' values came from the same model run as the forecast, so I switched the truth to ground sensors."

---

## Module 5: Data Quality & Source Reconciliation

**In one sentence:** AirTrace checks its own data automatically. It catches broken sensor readings, compares every source against the best available truth, and gives each source a monthly **reliability score**, so users know how far to trust a number.

### The four features

| Feature | How it works | Where |
|---|---|---|
| **FE-1** automated tests | **56 dbt tests** run on every build: duplicates (`unique_combination`), missing values (`not_null`), **valid ranges** (`value_between`, e.g. humidity 0–100 %, wind 0–360°), allowed values, links between tables (`relationships`), **freshness** (`recent_data`: newest reading < 2 days old) and **minimum counts** (`min_rows_where`: at least 4 reference monitors) | `dbt/tests/generic/`, `_*.yml` |
| **FE-2** cross-source comparison | For every city and hour: CAMS model vs the **median** of low-cost sensors vs the **reference monitor**. The "best truth" is the reference monitor if there is one, else the low-cost consensus (≥ 3 sensors) | `fct_source_comparison_hourly` |
| **FE-3** stuck / missing / outlier | **Stuck:** the same value 6+ hours in a row ("gaps and islands" SQL). **Implausible:** > 1000 µg/m³. **Peer outlier:** far from the city's other sensors by a **robust z-score** (median and MAD). **Missing:** measured as completeness | `int_sensor_hourly_flags` |
| **FE-4** reliability score | Per source, city and month: **20 %** completeness + **20 %** validity + **60 %** agreement with the truth (100 × (1 − normalised mean absolute error)). Bands: High ≥ 80, Medium ≥ 60, Low; "Not enough data" under 72 compared hours | `fct_source_reliability` |

### Key ideas in plain words

| Term | Meaning |
|---|---|
| **Median vs mean** | The middle value. One broken sensor reading 999 drags the mean up a lot but barely moves the median, so it's **robust** |
| **MAD** (median absolute deviation) | A robust version of the standard deviation. A reading is an outlier if it's more than 4 × 1.4826 × MAD (and at least 50 µg/m³) from the median. The factor 1.4826 makes MAD comparable to a standard deviation |
| **Gaps and islands** | A SQL pattern for finding runs of identical consecutive values: mark where the value changes, use a running sum to number each run, then count its length |
| **Reference-grade vs low-cost** | Reference monitors (US Embassy, AirNow) are expensive regulatory instruments. Low-cost sensors (AirGradient, Hawa Nama) use laser particle counters. Cheaper and many more of them, but less accurate |
| **Schema drift** | When an upstream source changes its data format without warning (see below) |
| **Silent failure** | A job that reports success while producing wrong or empty data. Worse than a crash, because nobody notices |

### What the data says (good for the report and interviews)

- **The CAMS model under-estimates PM2.5 everywhere.** Its mean bias is −45 µg/m³ in Lahore, −48 in Peshawar and −60 in Sukkur, but only −7 in Quetta. Its reliability score is about 71 (Medium), against about 82 (High) for ground sensors.
- **Reference monitors read about 35 µg/m³ above CAMS**, and about 25 above the median of the low-cost sensors nearby.
- **Under 2 % of sensor readings are flagged** (stuck about 0.2 %, peer outliers about 1.4 %). The low-cost networks are mostly healthy.
- **The reference monitors stopped in early 2025** (the US Embassy / AirNow feeds ended), so after that the "truth" is the low-cost consensus. This is a real limitation worth stating.

### The best interview story from this module: OpenAQ changed its API

On **12 Dec 2026**, OpenAQ renamed its location fields from camelCase to snake_case (`datetimeLast` → `datetime_last`, `isMonitor` → `is_monitor`), with no announcement.

1. **Silent failure:** the collector picks "active" sensors by `datetimeLast`. That field no longer existed, so it found **0 active sensors**, collected nothing, and still reported **"ok"**.
2. **The damage spread downstream:** Silver keeps the newest copy of each location, so `is_monitor` became empty for all 585 sensors, and the reference monitors vanished from the comparison.
3. **How we caught it:** the new Module 5 test `min_rows_where(is_monitor, 4)` failed ("fewer than 4 reference monitors"). Data tests catch problems that code tests can't.
4. **Fixes:**
   - the collector and Spark both read either name (`field("datetime_last", "datetimeLast")`)
   - the collector now **fails loudly** when hundreds of locations yield 0 active sensors
   - unit tests cover the new format
   - a freshness test catches "no new data"

**Lesson:** never trust an "ok" status alone. Check the *data*: its counts, its freshness, its ranges.

### Decisions you can defend

1. **Agreement weighs 60 %.** At first I used 30/30/40, and the CAMS model scored "High" because a model never misses an hour. Being always present but often wrong is not reliable, so agreement gets the most weight.
2. **A reference monitor is judged against the low-cost consensus**, not against itself, so it gets no free 100 %.
3. **No score without evidence.** With fewer than 72 compared hours in a month, the score is left empty ("Not enough data") rather than guessed.
4. **Thresholds live in one place** (`vars` in `dbt_project.yml`): stuck hours, plausible maximum, outlier limits.

### Interview questions

1. *How do you detect a faulty sensor?* "Three rules: stuck (identical values 6+ hours, found with gaps-and-islands SQL), implausible (above 1000 µg/m³), and peer outlier (far from the city's other sensors by a median/MAD robust z-score). I use the median and MAD because the outliers I'm hunting would distort a mean and standard deviation."
2. *What is your 'ground truth' when sources disagree?* "A hierarchy: reference-grade monitor first; if none, the median of at least three low-cost sensors. Every comparison row records which truth was used."
3. *How is the reliability score built?* "20 % completeness, 20 % validity, 60 % agreement, per source, city and month. Agreement dominates because a source can be complete and still wrong. I raised it from 40 % after the model scored 'High' despite being off by about 50 %."
4. *What's the difference between a code test and a data test?* "Code tests (pytest) check my logic on fixed examples. Data tests (dbt) check the real data on every run. The OpenAQ rename passed all code tests but was caught by a data test."
5. *What happened when an upstream API changed?* Tell the OpenAQ story above: silent failure → caught by a data test → fixed both ways → made it fail loudly next time.

---

## Module 6: Wind-Aware Fire Attribution

**In one sentence:** counting fires near a city isn't enough. Smoke only reaches the city if the **wind blows from the fire towards the city**, so AirTrace checks the wind for every fire and gives each city a daily **smoke attribution score**.

### The four features

| Feature | How it works | Where |
|---|---|---|
| **FE-1** fires within 50 / 100 / 300 km | Spark measures the distance and compass bearing from every city to every fire (haversine), done in M3/M4 | `stg_fire_city`, `int_fires_city_daily` |
| **FE-2** upwind fires, previous 24–48 h | A fire seen on day F can affect the city on day F and day F+1. It counts as **upwind** if (1) the 48-hour mean wind comes from the fire's direction, within **±45°**, and (2) that wind could carry smoke that far in 48 h (distance ≤ speed × 48 h) | `int_city_wind_48h`, `int_fire_upwind` |
| **FE-3** daily smoke attribution score | Each upwind fire adds a **smoke weight** = fire power (FRP, MW) × cos(angle off the wind) × e^(−distance/100 km). The day's sum is the **smoke load**. The **score (0–100)** is the load's percentile among all city-days with upwind fire. Bands: None / Low / Moderate / High / Severe | `fct_fire_attribution_daily` |
| **FE-4** score vs next-day PM2.5 | Per city and season: correlation of ln(1 + load) with **tomorrow's** PM2.5, and with the **change** from today to tomorrow, plus average PM2.5 tomorrow on no-smoke vs high-smoke days | `fct_attribution_vs_pm25` |

### Key ideas in plain words

| Term | Meaning |
|---|---|
| **Upwind / downwind** | Upwind = the side the wind comes *from*. Smoke travels downwind, so only upwind fires can send smoke to the city |
| **Wind "from" direction** | Weather data gives where the wind comes FROM (a "north wind" blows from the north). So a fire is upwind when the wind's from-direction ≈ the bearing from the city to the fire |
| **Vector averaging** | You can't average angles directly: the mean of 350° and 10° is north (0°), not south (180°). Turn each hour's wind into an arrow (u = east–west, v = north–south), average the arrows, turn the result back into an angle with `atan2` |
| **Wind steadiness** | Length of the average arrow ÷ average speed. 1 = the wind kept one direction; near 0 = it kept changing (smoke direction is unclear) |
| **FRP** (fire radiative power) | How much heat a fire gives off, measured by satellite. A rough stand-in for how much smoke it makes |
| **Exponential decay** | The weight falls to 37 % every 100 km, so near fires matter more than far ones |
| **Percentile score** | Score 90 = more upwind smoke than 90 % of the days that had any. Easy to explain, and no arbitrary units |
| **Persistence** | Polluted today usually means polluted tomorrow. Comparing against tomorrow's **change** removes this |
| **Confounder** | A third thing that drives both. Fire season (Oct–Nov) is also when winter inversions trap air, so fires and smog rise together even on days the wind blows the smoke away |

### What the data says (honest results)

- **Between cities, it works:** in rice-stubble season (Oct–Nov), across all cities, the smoke load correlates with next-day PM2.5 at **r = 0.52**. Average PM2.5 the next day is **34 µg/m³ with no upwind smoke vs 87 on High/Severe days**. The cities with the most upwind smoke (Kasur, Faisalabad, Lahore) are also the most polluted.
- **Day to day within one city, it's weak:** average within-city r ≈ **0.06**. In Lahore in Oct–Nov, 301 of 305 days have *some* upwind fire, so the score barely separates days, and the weather (inversions, low wind) drives most daily change.
- **Example:** Lahore, 1 Nov 2024: 1,483 upwind fires in 48 h with a north-westerly wind (300°, from Indian and Pakistani Punjab). PM2.5 jumped from 45 to 94 µg/m³ the next day.
- **Limits:**
  - The "truth" PM2.5 here is the CAMS model, which itself includes fire emissions.
  - The straight-line wind is a simplification of real smoke paths (HYSPLIT trajectories would be better).
  - Fires beyond 300 km are not counted.

### Decisions you can defend

1. **Straight-line wind rule instead of a full trajectory model:** free, fast, explainable SQL that runs on both DuckDB and BigQuery. Thresholds (±45°, 100 km decay) live in `dbt_project.yml` `vars` to tune.
2. **48-hour vector mean wind:** matches the "previous 24–48 hours" requirement and smooths hour-to-hour noise.
3. **Low-confidence fire detections left out:** they're often false alarms (hot roofs, sun glint).
4. **Log scale for the correlation:** a few gigantic fire days would otherwise dominate.
5. **Reporting both "level" and "change" correlations:** separates "fires happen in polluted season" from "fires made tomorrow worse".

### Interview questions

1. *How do you decide if a fire affected a city?* "It must be upwind: the 48-hour mean wind comes from within 45° of the fire's bearing, and the wind is fast enough to carry smoke that distance in 48 hours. Each upwind fire is weighted by its power, alignment and distance."
2. *Why not just average the wind direction?* "Angles wrap around, so the average of 350° and 10° would come out as 180°. I average wind vectors instead and convert back with atan2."
3. *Does your score predict pollution?* "Across cities in fire season, yes (r ≈ 0.5). Day to day within one city, only weakly (r ≈ 0.06), because weather dominates and in peak season there are upwind fires almost every day. I report both, honestly."
4. *What is a confounder here?* "Winter. Fire season coincides with temperature inversions and low wind, which raise PM2.5 on their own. That's why I also test against the day-to-day change, not just the level."
5. *How would you improve it?* "Use real back-trajectories (HYSPLIT), add rain washout and boundary-layer height, and train a model where the score is one feature next to weather, which is Module 7."

---

## Module 8: Orchestration & Monitoring

**In one sentence:** one **Airflow DAG** now describes the whole batch pipeline: which steps exist, in what order, how often to retry. Every run leaves a **status record**, and every code change is checked by **CI**.

### The three features

| Feature | How it works | Where |
|---|---|---|
| **FE-1** DAG in the right order | `airtrace_batch` has 9 tasks: check_keys → collect_bronze → pull_bronze → build_silver → (push_silver, dbt_build_duckdb) → (dbt_docs, load_bigquery → dbt_build_bigquery) | `airflow/dags/airtrace_batch.py` |
| **FE-2** retries + run status | Every task retries once, waiting longer each time (exponential backoff); network tasks retry twice (collect waits 5 min). After each run, `record_run.py` reads Airflow's database and saves every task's state, tries and duration as JSON in the lake (`runs/pipeline/`) and as a table in the GitHub job summary. A CI check proves retries work: a task fails on purpose on try 1 and must succeed on try 2 | `airflow/record_run.py`, `airtrace_retry_check.py` |
| **FE-3** CI on every change | Every push (any branch) and pull request runs ruff, pytest, the dbt parse check and the Airflow checks (DAGs import, retry test) | `.github/workflows/ci.yml` |

### Key ideas in plain words

| Term | Meaning |
|---|---|
| **Orchestration** | Deciding *what runs when, in which order, and what happens on failure*. The orchestrator doesn't do the work itself; it directs it, like a conductor |
| **DAG** (directed acyclic graph) | The pipeline as boxes and arrows. "Directed" = arrows have a direction; "acyclic" = no loops, so it always finishes |
| **Task / operator** | A task is one box. An operator is the kind of box: `BashOperator` runs a shell command |
| **`>>`** | Airflow's arrow: `a >> b` means "b starts only after a succeeded" |
| **Retry with exponential backoff** | Try again after 1 min, then 2, then 4…: gives a busy API time to recover |
| **Trigger rule / upstream_failed** | If a task fails, the tasks after it are marked `upstream_failed` and don't run, so no half-finished data is published |
| **Skip (exit code 99)** | Without a BigQuery key, `load_bigquery` exits 99, which Airflow treats as *skipped* (grey), not failed (red) |
| **Quality gate** | dbt on DuckDB must pass all tests *before* anything goes to BigQuery |
| **Idempotent** | Running a task twice gives the same result. Our steps rebuild or overwrite instead of appending, so a retry can't create duplicates |
| **Metadata database** | Where Airflow stores every run, task state and try count. Here it's a throw-away SQLite file, so we copy the status out to the lake after every run |
| **CI** (continuous integration) | Automatic checks on every code change, so a broken change is caught within minutes |

### Why Airflow runs on GitHub Actions (a design decision to defend)

- Airflow needs Linux, and an always-on Airflow server costs money. Instead, **GitHub Actions is the clock and the machine** (a free 4-CPU / 16 GB Linux runner, twice a day), and **Airflow is the brain**: `airflow dags test airtrace_batch` runs one complete DAG run inside the job.
- The same DAG file runs unchanged under a full Airflow scheduler + web UI (e.g. in a Codespace) for a demo.
- **Airflow lives in its own virtual environment.** Airflow pins hundreds of package versions; Spark and dbt need others. Tasks call the project with `$AIRTRACE_PYTHON -m airtrace...`, so they can never break each other. This is the same idea as Airflow's `ExternalPythonOperator` or running tasks in containers.
- **Trade-off:** no permanent Airflow UI or history database. That's why FE-2 saves each run record to the lake.

### Interview questions

1. *What is a DAG and why acyclic?* "A graph of tasks with arrows for dependencies. Acyclic means no loops, so Airflow can always work out an order and the run is guaranteed to end."
2. *How do you handle a flaky API?* "Retries with exponential backoff at task level, plus retries inside the collector for single requests. The collect task also re-fetches 3 days back, so a missed run loses nothing. All steps are idempotent, so retrying is safe."
3. *How do you know your retries actually work?* "CI runs a small DAG whose task fails on purpose on the first try, then checks Airflow recorded 2 tries and success."
4. *Airflow vs cron?* "Cron only starts things on time. Airflow knows dependencies, retries, skips, timeouts and history, and shows them in one place. Here cron (GitHub's schedule) starts Airflow, and Airflow does the rest."
5. *Why separate environments for Airflow and the project?* "Dependency conflicts. Airflow pins its dependencies with a constraints file; dbt and Spark have their own. Separate venvs mean upgrading one can't break the other."

### What happened on the first runs (a good interview story)

1. **Run 1 failed in 12 seconds:** OpenAQ's API returned **HTTP 500** (their server error). `check_keys` treated that as "key broken" and failed, and Airflow marked all 8 later tasks **upstream_failed**. The monitoring worked exactly as designed: the status table showed the red task and that nothing else had run.
2. **The fix was a design change, not a retry:** an outage says nothing about whether a key is valid.
   - `check_keys` now fails only on a **missing or rejected** key (401/403); a server error, rate limit (429) or no connection is a **warning**.
   - The collector got `--allow-partial`: if at least one source worked, the pipeline goes on, so fresh weather, fire and CAMS data still reach Gold. The outage is flagged as a yellow warning.
3. **Run 2 succeeded:** all 9 tasks green in **14 minutes** (pull 5.6 min, Spark 2.8 min, push 1.8 min, BigQuery load + dbt 2.4 min), with OpenAQ still down.

**Lesson:** decide on purpose which failures should **stop** a pipeline and which should **degrade** it. Failing on everything makes a pipeline fragile; ignoring everything hides problems.

Since this module, **the scheduled job is the Airflow pipeline** (`pipeline.yml`, 08:15 and 20:15 PKT). The old `collect.yml` and `silver.yml` stay as manual fallbacks, and all three share one concurrency group (`lake-writer`), so two jobs never write the lake at once.

---

## Module 7: Forecasting & Forecast Scorecard

**In one sentence:** AirTrace forecasts the **daily PM2.5 for tomorrow and the day after** in each city with two models (LightGBM and an LSTM), stores every forecast **before** the truth is known, and scores every forecast (ours and CAMS) against the ground sensors and the simplest possible baseline.

### The four features

| Feature | How it works | Where |
|---|---|---|
| **FE-1** store forecasts daily | CAMS forecasts are stored twice a day since M1 (`air_quality_forecasts`). Now our models also **issue** forecasts on every pipeline run, saved append-only in the lake (`forecast/issued/issue_date=…/`). A forecast is never overwritten after the fact | `forecast/predict.py`, `int_cams_forecast_daily` |
| **FE-2** train + evaluate models (24–48 h) | **LightGBM** (gradient-boosted trees) and an **LSTM** (PyTorch). Target = observed daily mean PM2.5 on D+1 and D+2. Evaluated with a **walk-forward backtest**: Nov 2025 → Dec 2026, retrained every month on past data only | `forecast/models.py`, `forecast/backtest.py` |
| **FE-3** compare vs observed + persistence, MAE / RMSE | Every forecast is joined to the observed value of its target day **and** to the persistence forecast ("tomorrow = today") for the very same rows | `fct_forecast_scorecard_daily` |
| **FE-4** accuracy by city, season, horizon | MAE, RMSE, bias and **skill vs persistence** per model × city (or ALL) × season × lead day | `fct_forecast_scorecard` |

### Key ideas in plain words

| Term | Meaning |
|---|---|
| **Ground truth ("observed")** | The Module 5 best truth: the reference monitor if there is one, else the median of 3+ low-cost sensors, averaged over a local day with 18+ hours |
| **Persistence baseline** | "Tomorrow will be like today." Free, and surprisingly hard to beat for air pollution, because smog lasts for days. Any model must beat it to be worth anything |
| **MAE** (mean absolute error) | The average miss in µg/m³. Easy to explain: "on average we're 15 µg/m³ off" |
| **RMSE** (root mean squared error) | Squares the misses first, so big misses count more. A 100 µg/m³ miss on a smog day matters more than ten small ones |
| **Skill score** | 100 × (1 − model MAE / persistence MAE). 10 % = the model's misses are 10 % smaller than persistence's. Negative = worse than doing nothing clever |
| **Feature** | An input column: yesterday's PM2.5, the 7-day mean, CAMS, weather, fire smoke, day of year… |
| **Lag feature** | A past value used as input: `truth_lag1` = PM2.5 the day before the issue day |
| **Data leakage** | Accidentally letting a model see the future during training. The #1 reason forecasts look great in a notebook and fail in real life |
| **Walk-forward backtest** | Pretend to live through the past: train on everything before month M, forecast month M, move on. The honest way to test a time-series model (a random train/test split would leak the future) |
| **Gradient boosting (LightGBM)** | Many small decision trees, each one fixing the errors of the ones before. The usual winner on tabular data |
| **LSTM** | A neural network that reads a sequence (here the last 14 days) and remembers what matters. Needs much more data than trees |
| **Log transform** | Models train on log(1 + PM2.5) so a few 400+ days don't dominate; predictions are converted back |
| **Early stopping** | Stop adding trees when the error on the most recent 60 days (held out) stops improving: prevents over-fitting |

### Results (walk-forward backtest, Nov 2025 – Dec 2026, 14 cities, ~4,600 forecasts per horizon)

| Model | Next day: MAE | RMSE | Skill | Day after: MAE | RMSE | Skill |
|---|---|---|---|---|---|---|
| Persistence | 16.7 | 27.6 | 0 % | 22.3 | 36.2 | 0 % |
| **LightGBM** | **15.3** | **25.1** | **+8 %** | **19.8** | **32.1** | **+11 %** |
| LSTM | 17.3 | 28.4 | −4 % | 20.3 | 33.2 | +9 % |

- **LightGBM beats persistence** in every season (+7 to +15 %) and in 13 of 15 city groups. It helps most two days ahead, where "same as today" gets worse.
- **The LSTM loses to persistence for the next day**, but beats it two days ahead. With ~9,000 days of truth, deep learning has too little data. A known result: on small tabular data, gradient boosting usually wins.
- **Hardest season: winter** (MAE 28 µg/m³ next day); easiest: monsoon (6 µg/m³).
- **CAMS** forecasts are stored since 11 Dec 2026, so their scorecard row grows day by day. CAMS reads about 30 µg/m³ too low against sensors (Module 5), so expect a poor score until bias-corrected.

### Decisions you can defend

1. **Target = ground sensors, not CAMS.** People breathe the real air. Scoring CAMS against itself would be circular (it was 0 error in M4).
2. **Only information known by the end of day D.** Tomorrow's real weather is NOT a feature (not known yet). Using a weather *forecast* would be the next improvement.
3. **Persistence on the same rows.** Every skill number compares models on exactly the same city-days.
4. **Live forecasts are append-only.** Storing them before the truth exists makes the scorecard honest: no re-writing history.
5. **Backtest weekly, forecast every run.** Retraining LightGBM takes seconds; the 2-model backtest ~5 minutes, so Sundays only (an Airflow skip + `none_failed` trigger rule).
6. **LightGBM's core API, no scikit-learn.** Windows' Application Control blocks scikit-learn's compiled files on this laptop. LightGBM's own API works the same on Windows and Linux, with no security setting changed.

### A bug worth telling: the time-zone trap

My first quick check gave different errors from the dbt scorecard (persistence 17.9 vs 16.7). The cause: DuckDB converts a timestamp to a **date in the session's time zone**. dbt runs in UTC, but my ad-hoc connection used Pakistan time, so every "local day" shifted by 5 more hours. The scorecard was right and the check was wrong. Now every connection sets `TimeZone = 'UTC'` first.

### Interview questions

1. *How did you avoid data leakage?* "Features only use data up to the issue day. Targets are shifted forward. The backtest is walk-forward: for each test month the model is retrained on earlier data only, and any training row whose target falls in the test month has its target hidden. There's a unit test for exactly that."
2. *Why compare with persistence?* "Because PM2.5 is very persistent. A model that's 15 µg/m³ off sounds fine until you see 'tomorrow = today' is 16.7 off. Skill vs persistence shows the real value added."
3. *MAE or RMSE?* "Both. MAE is the typical miss and easy to explain. RMSE punishes big misses, which matter most on smog days. LightGBM improves both."
4. *Why did the LSTM lose to LightGBM?* "About 9,000 labelled days is small for a neural network. Trees handle missing values and mixed features natively and need little tuning. I kept the LSTM because the comparison itself is a result."
5. *How would you improve it?* "Add weather forecasts for the target day (wind, rain, boundary layer), correct CAMS's bias and use its forecast as a feature, train on hourly data, and forecast all 20 cities using nearby cities' sensors."

---

## Module 2: Real-Time Streaming & Alerts

**In one sentence:** readings flow through **Kafka** as they happen. **Spark Structured Streaming** keeps rolling 15-minute and 1-hour averages per city, raises an **alert event** when the air crosses an EPA danger level, and a bot turns each alert into an **Urdu + English** message with practical advice, in about **7 seconds**.

### The four features

| Feature | How it works | Where |
|---|---|---|
| **FE-1** live + simulated readings → Kafka | Live: Open-Meteo's current PM2.5 for all 20 cities (one request every 5 min) → topic `airtrace.readings.live`. Simulated: 3 virtual street sensors per city, a reading every 5 s, drifting around the live value → `airtrace.readings.sim`. A `--smog CITY:SECONDS` switch starts a fake smog episode to test the whole path | `streaming/producer.py`, `kafka_io.py` |
| **FE-2** rolling averages | Spark reads both topics, parses the JSON and computes per-city **sliding windows** on event time: 15 min (updated every minute) and 1 hour (every 5 min), with a watermark. Every update → topic `airtrace.rolling` (+ Parquet) | `streaming/stream_job.py` |
| **FE-3** threshold breaches → alerts topic | Every 5-second micro-batch, each city's trailing 15-min average is checked against EPA levels (Unhealthy 55.5, Very unhealthy 125.5, Hazardous 225.5). New alerts → topic `airtrace.alerts` | `stream_job.py`, `alerts.py` |
| **FE-4** Urdu + English bot | A Kafka consumer reads `airtrace.alerts` and sends one message per alert, **Urdu first, then English**, with advice per level, via the Telegram Bot API (dry-run without its secrets). It records the latency | `streaming/alert_bot.py`, `report.py` |

### Key ideas in plain words

| Term | Meaning |
|---|---|
| **Kafka** | A durable, ordered message log. Producers append messages; consumers read at their own pace and Kafka remembers how far each **consumer group** has read |
| **Topic / partition / key** | A topic is a named stream. It is split into partitions for parallelism. Messages with the same **key** (here the city) always go to the same partition, so each city stays in order |
| **Producer / consumer** | Writer / reader of a topic. Ours: the reading producer, Spark (consumer + producer), the bot (consumer) |
| **Batch vs streaming** | Batch = process yesterday's pile of data at once. Streaming = process each piece within seconds of its arrival |
| **Micro-batch** | Spark Structured Streaming collects what arrived in the last 5 seconds and processes it as a tiny batch. Same DataFrame code as batch |
| **Event time vs processing time** | When the reading was *measured* vs when Spark *saw* it. Windows use event time, so a late message still lands in the right window |
| **Sliding window** | "Last 15 minutes", recomputed every minute: 10:00–10:15, 10:01–10:16, … (a *tumbling* window would not overlap) |
| **Watermark** | How long Spark waits for late data before forgetting a window. Bounds memory. Ours is 70 min because live readings carry the model's hourly timestamp |
| **Output mode `update`** | Only windows that changed in this micro-batch are emitted |
| **`foreachBatch`** | Run normal batch code on each micro-batch: here write to Kafka and Parquet and apply the alert rules |
| **Checkpoint** | Spark saves its progress (Kafka offsets, window state), so a restarted job continues where it stopped |
| **Hysteresis** | A level must fall 10 % below its threshold before it counts as dropped, so a value hovering on the line doesn't flip alert / all-clear every few seconds |
| **End-to-end latency** | Time from a reading entering Kafka to the message being delivered (BO-4: under 60 s) |

### First run (GitHub Actions, Kafka 4.3.2 as a service container)

- **8,700 readings** in 12 minutes (60 live + 8,640 simulated), **78,900** rolling-window updates.
- **19 alerts**: on 12 Dec, 16 cities were really at Unhealthy or worse in the first batch (it's smog season). The simulated Lahore episode escalated in order: Unhealthy (93) → Very unhealthy (127) → Hazardous (226).
- **Latency: median 7.5 s, max 7.6 s**, so **BO-4 is met** with a big margin. Most of it is the 5-second trigger interval.
- **Flaw found:** Abbottabad hovered at 55–56 µg/m³ and got "alert" then "all clear" 5 seconds apart. Fixed with **hysteresis**, plus a unit test.

### Decisions you can defend

1. **Kafka in a GitHub Actions service container, on demand.** An always-on broker needs a paid server. Streaming runs as a demo or test (with a latency report), and the batch pipeline keeps everything else fresh. `docker-compose.yml` runs the same broker in a Codespace.
2. **Simulated sensors next to real data.** Real readings update hourly at best, too slow to show streaming. The simulator anchors on the live values and can inject a smog episode, so the alert path is tested end to end every time.
3. **The 15-minute average for alerts, not single readings:** one spike from one sensor shouldn't alarm a city. It's stricter than the official 24-hour average on purpose (an early warning).
4. **Alert on rises, cool-down for repeats, hysteresis for drops:** useful alerts without spam.
5. **The same Spark functions run on batch data in unit tests**, so the window logic is tested without Kafka.
6. **Urdu first:** most people affected read Urdu. The footer says it is not an official advisory (Chapter 1 scope).

### Interview questions

1. *Why Kafka between the producer and Spark?* "It decouples them. Producers don't wait for Spark, Spark can restart and continue from its checkpointed offsets, and several consumers (Spark, a dashboard) can read the same stream."
2. *Event time vs processing time?* "Windows use when a reading was measured. If a message arrives late, it still counts in the right 15 minutes, as long as it's within the watermark."
3. *What is a watermark for?* "Spark can't keep every window open forever. The watermark says how late data may be; older windows are finalised and their state freed."
4. *How do you avoid alert spam?* "Alert only when the level rises, repeat the same level only after 3 hours, and use hysteresis so a value on the line doesn't flap. I found the flapping in the first real run."
5. *How did you measure latency?* "Each reading carries `produced_at`. The alert carries the newest `produced_at` of its window. The bot subtracts that from the delivery time: median 7.5 s against a 60 s target."

## Module 9: Dashboard & Open Data

**In one sentence:** every pipeline run exports the Gold tables as a documented **open
dataset** (Parquet + CSV + a dataset card), and a **Streamlit** dashboard reads *exactly
those files*, so what people see on the website is what they can download.

### The four features

| Feature | What you see | Where |
|---|---|---|
| **FE-1** map, rankings, trends | **Overview** tab: a map of the 20 cities coloured by EPA category, a ranking table (English + Urdu names, today and 7-day average), and a trend chart per city with the CAMS model and ground sensors over the EPA colour bands | `dashboard/app.py` |
| **FE-2** fires, attribution, forecasts | **Fires & smoke**: 14 days of satellite fire hotspots, today's attribution score per city, a 120-day score history, and the seasonal finding. **Forecasts**: tomorrow's and the day after's PM2.5 from LightGBM, LSTM and CAMS side by side | `app.py` |
| **FE-3** reliability + scorecard | **Data reliability**: this month's score for reference monitors, low-cost sensors and CAMS, per city, and how far CAMS reads below the sensors. **Forecasts → Scorecard**: error of every model vs persistence, by season and city | `app.py` |
| **FE-4** open dataset | 13 tables, ~33 MB: Parquet for all, CSV for the smaller ones. `README.md` is a Hugging Face **dataset card**: every table and column with type and description, sources, licences, last refresh time. **Open data** tab links to every file | `publish/open_data.py`, DAG tasks `export_open_data` → `publish_open_data` |

### Key ideas in plain words

| Term | Meaning |
|---|---|
| **Streamlit** | A Python library that turns a script into a web app. Every click re-runs the script top to bottom; `st.cache_data` stops it re-downloading data each time |
| **Streamlit Community Cloud** | Free hosting: point it at a GitHub repo and a file, it installs `requirements.txt` and gives a public URL. No server to manage |
| **Serving layer** | The part of a data platform that users touch (dashboards, files, APIs). Here: the open dataset + the dashboard on top of it |
| **Dataset card** | The README of a dataset on Hugging Face: what it is, how it was made, licence, columns. The YAML at the top lets HF show a table preview for each file |
| **Data contract (light)** | The published column names, types and meanings are a promise to users. Changing them silently breaks someone's notebook |
| **Single source of documentation** | Column descriptions are written once in dbt's YAML and copied into the dataset card from `manifest.json`, so the two can't disagree |
| **Parquet vs CSV** | Parquet: compressed, typed, columnar, ~6× smaller here (city_daily: 1.1 MB vs 6.6 MB). CSV: opens in Excel. We give both where the file is small |
| **Atomic publish** | `upload_folder(delete_patterns="**")` replaces every file in **one** commit, so nobody ever downloads half-old, half-new tables |
| **Attribution / licence** | CAMS, ERA5, OpenAQ and FIRMS data are free but must be credited (CC BY 4.0). Re-publishing means passing that credit on |

### What the first version showed (data of 11 Dec 2026)

- **11 of 20 cities Unhealthy or worse**; Faisalabad the worst at **110 µg/m³**, the median city **4×** the WHO daily guideline.
- **4,266 fire detections** in the last 14 days, mostly Punjab.
- Forecasts for 12–13 Dec from all three models side by side (ours for the 11 cities with ground sensors, CAMS for all 20).
- **Two dashboard problems caught by looking at it, not by tests:**
  - CAMS issues its forecast a day later than our models, so a "per lead day" table was half empty. Fixed by lining models up by the **day being forecast**.
  - Reference monitors stopped reporting in Feb 2026, so "this month" showed a blank. It now shows their **last month with data**, labelled.

### Version 2 of the dashboard (your design choices)

You asked for a new look, Urdu/English and more pages. What changed:

| Change | How it works |
|---|---|
| **8 pages in a top menu** | Overview · City detail · Compare cities · Fires & smoke · Forecasts · Data reliability · Live alerts · Open data. `st.navigation` with fixed URLs (`/city`, `/compare`, …), so links still work in either language |
| **English / اردو switch** | Every label lives once in `dashboard/i18n.py` as (English, Urdu). In Urdu the page flips **right-to-left** and uses the Nastaliq font. Numbers with units are wrapped in Unicode *isolate* marks, so "7.6 s" doesn't turn into "s 7.6" |
| **City detail** | Today's value with its category badge and advice, 7-day average, × WHO limit, the trend, the next days' forecasts, today's smoke attribution, and a **heatmap** of month × hour of day |
| **Compare cities** | Up to 4 cities: daily lines (labelled at their ends), days spent in each EPA category, summary table. Each city keeps its colour when you add or remove another |
| **Live alerts** | The alerts the streaming runs sent, in the reader's language, with delivery time. Clearly marked as **test runs** with a simulated smog city. The streaming workflow now saves its alerts in the lake (`alerts/`), and the open dataset includes `alerts_recent` |
| **Clean light look** | White cards, one accent colour, the official air-quality colour order used only for air quality, and the category name always written next to the colour |

**Found while checking it by eye:** in Urdu, mixed text like "PM2.5 226 · 12 Dec 18:42" came out in scrambled order.
The fix was the Unicode bidirectional algorithm's isolates (`<bdi>` in HTML, U+2066/U+2069 in plain text). This is a real
problem in every right-to-left product, so it's a good interview story.

**Interview question:** *How do you add a second language to a data app?*
Keep every string in one table keyed by name, never inside the page code. Translate data *values* too (categories,
seasons, month names), not only labels. Test that every string has both versions with the same placeholders.
For right-to-left scripts, flip the layout direction and isolate numbers, dates and units.

### Version 3: phones and health advice

| Change | How it works |
|---|---|
| **Works on phones** | CSS *media queries* (rules that apply only below 640 px wide): the number cards sit two per row, headings shrink, and the page menu becomes a swipeable row of buttons, because Streamlit hides its top menu on small screens. Phones also get a closer map and a 3-column ranking. Phones are detected from the browser's *User-Agent* |
| **Health advice page** | All 6 EPA levels, worst first: the PM2.5 range, who is at risk, what to do, and which cities are at that level today. Then tips on masks, home and warning signs (Rescue 1122). Based on US EPA AirNow and WHO guidance and labelled "not medical advice". Text in `dashboard/health_text.py`, tested to cover every level in both languages |

**Responsive design in one line:** one page, different layout rules per screen width. Design for the
narrowest screen first, because in Pakistan most people will open the link on a phone.

### Forecast labels: say which day, when made, from what (24 Dec 2026)

A forecast needs four facts next to it: that it is a prediction, the day it is for, when it was made,
and how recent its data was. One trap: our "lead day 1" is counted from the last complete day of
data, so a forecast made on the 24th from data of the 23rd has lead day 1 for **today**, not
tomorrow. The word on the card therefore comes from the reader's date in Pakistan.
Where the issue time was never recorded, the card leaves it out instead of guessing.

### Version 4: a design system (24 Dec 2026)

The site worked, but it looked like a default Streamlit app: emojis as icons, colours chosen page by
page, plain tables, and charts with different styles. Nothing about the data changed in this
version, only how it is shown.

| Term | Meaning, and where it lives |
|---|---|
| **Design tokens** | Named values (`navy`, `ink`, `teal`, `line`…) used everywhere instead of colour codes typed into each page. One change updates the whole site. `TOKENS` in `dashboard/style.py` |
| **Shared components** | One function per repeated piece: tile row, city row, legend, range bar, table. Pages call them, so a tile looks the same on every page. `dashboard/components.py` |
| **Colour with one job** | Navy = structure. Teal = things you can click, and our predictions. Green to maroon = air quality only. If teal also meant "good air", readers would misread it |
| **Contrast ratio** | How far text stands out from its background. The accessibility rule (WCAG AA) asks for at least 4.5 : 1. A test calculates it for our text colours and air-level labels |
| **Showing uncertainty in the design** | Solid = measured, striped or hollow = not fully measured, dashed border = computer estimate, teal tag = prediction. The reader sees the difference before reading a word |
| **Right-to-left layout** | In Urdu the whole page mirrors, but charts, maps and number tables stay left-to-right, because time still runs left to right on their axes |

**Mistake worth remembering:** a chart setting (`padding`) given as one number passed every Python test
but broke all charts in the browser. Automated page tests check the data sent to the browser, not what
the browser draws, so a design change also needs someone to look at it. A test now guards that setting.

**Interview question:** *How do you redesign a live product without breaking it?*
Keep the data and decision code untouched, move styling into shared tokens and components, change
one page at a time, compare the values shown before and after, then check each page at phone, tablet
and desktop width in both languages.

### Decisions you can defend

- **The dashboard reads the open files, not the warehouse.** One source of truth for the site and the download; the app needs no credentials; it works even when BigQuery is off.
- **Hugging Face for the open data.** Free, versioned, built for datasets, readable by pandas/DuckDB straight from a URL. The private lake and the public dataset are separate repos, so working files never leak.
- **Publishing is opt-in.** The export runs on every pipeline run; publishing waits for one variable (`HF_OPEN_REPO`). Making data public is a human decision.
- **Colour is never alone.** Every air-level colour on the map also appears as a category name (tooltip, table), so colour-blind users lose nothing.
- **Honest labels.** The site says "not an official advisory", gives units and time zone, and the scorecard compares every model against the simplest baseline.

### Interview questions

1. *Why does the dashboard read exported files instead of querying BigQuery?*
   One source of truth for the site and the download; no credentials in the app; no query cost; the site keeps working if the warehouse is down. The trade-off: data is as fresh as the last pipeline run (twice a day), which is fine for daily air quality.
2. *How do you keep documentation in sync with the data?*
   Descriptions live once in dbt YAML. The export reads dbt's `manifest.json` and writes them into the dataset card, and the types come from the exported files themselves.
3. *What can go wrong when you publish a dataset that others use?*
   Renamed or retyped columns break users (so treat columns as a contract), half-updated files (so publish atomically), and missing licence credit (so cite every source).
4. *Why both Parquet and CSV?*
   Parquet is typed, compressed and fast for analysts. CSV opens anywhere, for journalists and students. CSV is skipped for the hourly tables (764,000 rows), where it would be many times bigger than the 16 MB Parquet file.
5. *How would you scale this to many users?*
   Static files on a CDN-backed hub already scale. Next steps: partition big tables by month, add a small API (DuckDB over Parquet), and pre-aggregate what the site shows.

## Fix 1: Best-truth PM2.5 (calibration)

**In one sentence:** the dashboard used to show the CAMS model, which reads far too low in
smog; now every headline value is the **best available estimate**: official monitor, else
*calibrated* low-cost sensors, else CAMS *adjusted* to sensor data, and the site says which.

### What was wrong

- Lahore on 15 Dec: CAMS said **93 (Unhealthy)**, the city's 27 sensors said **168 (Very unhealthy)**.
  CAMS made 16 unhealthy cities look like 11.
- The low-cost sensors were also off, each brand in its own way, compared with the official
  monitors (same city, same hour): AirGradient **+13 µg/m³ too high**, Clarity **−44 too low**,
  Hawa Nama **−21 too low**.

### What was built

| Piece | What it does | Where |
|---|---|---|
| Calibration script | Pairs each provider's hourly median with official monitors (2022–Feb 2026), fits `a·raw + c·humidity + b` on the first 70 % of hours, tests on the last 30 % | `src/airtrace/quality/calibration.py` |
| Seed | The chosen coefficients, versioned in git | `dbt/seeds/sensor_calibration.csv` |
| Calibrated readings | Every sensor hour: `pm25_raw` and calibrated `pm25` | `int_sensor_hourly_calibrated` |
| CAMS ratio | ground truth ÷ CAMS over the last 30 days, per city and nationally, clamped to 0.5–3 | `int_cams_ratio_daily` |
| Best estimate | `pm25_best` + `pm25_best_source` hourly; `pm25_best_mean` + source daily | `fct_city_hourly`, `fct_city_daily` |
| Report | All test results, regenerated by the script | `docs/CALIBRATION.md` |

### Results (held-out data)

- AirGradient error **44.6 → 30.4** µg/m³ (−32 %), Clarity **65.4 → 40.4** (−38 %).
- Hawa Nama: best gain only 9 % with a physically odd humidity term on 1,700 hours, so it is **left raw**. The rule
  ("must beat raw by 10 % on unseen hours") is written in code and tested.
- CAMS adjusted with other cities' ratio, tested by hiding each city: **30.1 → 23.8** (−21 %), better in 11 of 14
  cities; worse in Faisalabad, Multan and Sialkot, where CAMS already reads closer to the ground.
- The US EPA PurpleAir formula was worse than the local fit for every brand.

### Key ideas in plain words

| Term | Meaning |
|---|---|
| **Calibration / co-location** | Put a cheap sensor next to an accurate one, learn the formula that turns the cheap reading into the accurate one |
| **Held-out (out-of-sample) test** | Judge a formula only on data it never saw. Split by **time**, so it is tested on the future, like in real use |
| **Model selection rule** | Decide *before* looking at results what counts as "better" (here ≥ 10 % lower error; simpler model if within 2 %) |
| **Ratio of sums** | Σtruth ÷ ΣCAMS: big smoggy hours weigh more and one odd hour can't swing it, unlike the mean of hourly ratios |
| **Leave-one-city-out** | Test a method meant for cities *without* sensors by hiding one sensor city at a time |
| **dbt seed** | A small CSV in the repo that dbt loads as a table; good for reference data that changes rarely |
| **Data contract** | New columns were *added* (`pm25_best_*`); `pm25_mean` still means CAMS, so nobody's code breaks |
| **Lineage of a number** | Every value carries `pm25_best_source`, so a reader knows if it was measured or estimated |

### Interview questions

1. *How do you correct low-cost sensors?* Co-locate with reference monitors, fit a per-brand formula (with humidity,
   which makes particles swell), test on later data, apply only if it clearly helps.
2. *Why not just use the EPA formula?* It was built for PurpleAir in the US; tested here it was worse than a local fit.
   Always validate a borrowed formula on your own data.
3. *What do you show where there are no sensors?* The model scaled by the recent ground/model ratio, and say so.
   Tested by pretending sensor cities had none: −21 % error, but worse in 3 cities, which is documented.
4. *Your references stopped in 2026. Is the calibration still valid?* It's fixed in a seed with its fit date. Drift
   can't be checked until references return, a stated limit; re-run the script when they do.
5. *Why didn't you overwrite the old column?* Changing what a published column means silently breaks users. Add new
   columns, document them, keep the old meaning.

## Fix 3: Upwind smoke risk (honest naming)

**In one sentence:** "fire attribution" claimed more than it showed, so it is now **upwind smoke risk**:
a warning sign that smoke *could* reach a city, with its real strength measured and written on the site.

### What the data says

| Test (rice-stubble season, Oct–Nov) | Result |
|---|---|
| Next-day PM2.5 after no upwind smoke vs High / Very high smoke | **64 vs 162 µg/m³** |
| Correlation of smoke load with next-day PM2.5 (all cities pooled) | 0.46 |
| Same, after removing what **today's** PM2.5 already predicts (typical city) | **0.10**, positive in **19 of 20** cities |

The big gap is mostly *confounding*: smoky days are also polluted winter days with still air. What
smoke adds on top is small but consistent: a weak warning sign, not proof of cause.

### What changed

- New Gold tables `fct_upwind_smoke_daily` (`smoke_risk_score`, `smoke_risk_band`: None / Low / **Elevated** /
  High / **Very high**, so no band shares a name with an EPA category) and `fct_smoke_vs_pm25` (adds
  `corr_load_beyond_today`), both on the best-estimate PM2.5 from Fix 1.
- The old tables keep their exact old meaning and are **deprecated**: dbt `deprecation_date: 2027-03-31`
  (dbt warns anyone who still builds on them) and a dated notice plus a "Changes" log in the dataset card.
- The Fires page explains the score and opens with "What this score can and cannot tell you".
- The README was rewritten to match the finished project.

### Key ideas in plain words

| Term | Meaning |
|---|---|
| **Confounding** | A third thing (winter, still air) causes both smoky days and dirty air, making the link look stronger than it is |
| **Partial / residual correlation** | Remove what a known factor (today's PM2.5) explains, then see what's left. The honest test of "does X add anything?" |
| **Deprecation** | Announce that something will be removed, say what replaces it and when, keep it working until then |
| **Changelog** | A dated list of what changed for users |

### Interview questions

1. *Your project said "fire attribution". Why did you rename it?* The data showed only a weak link once today's pollution
   is accounted for. Calling it attribution implied cause; the name should promise what the evidence supports.
2. *How did you test it?* Correlation with tomorrow's PM2.5 after removing what today's level predicts, per city:
   0.10, positive in 19 of 20 cities.
3. *How do you rename a column people already use?* Add the new table, keep the old one with its old meaning, mark it
   deprecated with a date, log the change, then remove it after the date.

## Fix 4: Data licences

**In one sentence:** before, the dataset said "all CC BY 4.0" without checking; now every source's terms
are recorded, checked on every run, and the dataset only republishes what each licence allows.

### What was found

| Source | Licence / terms | What AirTrace does |
|---|---|---|
| AirGradient, Hawa Nama (OpenAQ) | CC BY 4.0 on every location | republish; credit provider and named monitor owners (e.g. The Urban Unit, PAQI) |
| Clarity | CC0 | republish |
| AirNow | US public domain | republish |
| **StateAir Lahore / Islamabad** | **no licence recorded** | use only inside aggregates and calibration; **per-sensor readings not published** |
| OpenAQ itself | follow each provider's terms; credit OpenAQ | credit added |
| Open-Meteo | CC BY 4.0; free API is **non-commercial** | AirTrace is non-commercial (stated) |
| Copernicus (CAMS, ERA5) | free; notice "Contains modified Copernicus ... information [year]" + "neither the EC nor ECMWF is responsible" | exact notices in card and site footer |
| NASA FIRMS | open, as-is; acknowledge FIRMS | standard acknowledgement added |

### How it stays true

- `dbt/seeds/provider_licence.csv`: the reviewed licence of each provider, with `can_republish`.
- `dim_sensor` gains `licence` and `can_republish`; an unknown provider defaults to **not** republishable.
- `python -m airtrace.publish.licensing check` compares OpenAQ's live licence records with the seed on
  every export: a **changed** licence stops the export (a person must re-review); a **new** provider is a
  warning and stays unpublished.

### Interview questions

1. *Can you republish data you got from an API?* Only within each source's licence. An aggregator like OpenAQ
   passes data from many owners; you follow each one's terms.
2. *What if a licence changes later?* The pipeline compares the live licence with the reviewed one every run
   and refuses to publish until a person re-reviews: "fail closed".
3. *What about data with no licence?* No licence is not permission. Keep it out of what you republish.

## Fix 5: Growth and stale-data alerts

**In one sentence:** measure what really grows before optimising: it was storage and downloads, not
computing, so those were fixed, and the pipeline now raises an alarm when the public data goes stale.

### What the measurement showed (last 8 runs)

| Step | Time | Growing? |
|---|---|---|
| Build Silver (Spark, full rebuild) | 2.5–3.5 min | no, steady |
| dbt on DuckDB | ~20 s | no |
| Pull Bronze from the lake | 1.7–6.4 min | **yes**: downloads all of Bronze every run |
| Lake storage on the Hub | **1.7 GB used for 356 MB of files** after 5 days | **yes**: every run's commit keeps old file versions |
| Open dataset storage | ~30 MB more per publish | **yes** |

So a full Silver rebuild was kept on purpose: it's cheap, and it can never drift from Bronze.

### What was built

| Problem | Fix |
|---|---|
| Unchanged Silver partitions re-uploaded every run | Spark output made **deterministic**: one file per partition, rows sorted by key, stable names. Same rows → identical bytes → the Hub stores it once (content-addressed) |
| All Bronze downloaded every run | GitHub Actions **cache** keeps Bronze between runs; only new files are downloaded (Bronze is immutable, so a cache can't go wrong) |
| History growing forever | Sunday task `compact_repos` **squashes** the history of both repos; the first publish of each month is **tagged** (`snapshot-2026-12`) so users can still pin a version |
| Nobody told when data stops | `freshness.yml` every 3 h reads the *public* dataset: published age, newest CAMS hour, newest sensor reading, share of sensors reporting, newest fire. Stale → opens a GitHub issue (you get an e-mail), fresh again → closes it |
| Old numbers shown as today's | Dashboard shows a warning when data is older than 26 h |
| Streaming job could write during a squash | Streaming joined the `lake-writer` concurrency group |

### Checking the fix found a second bug

After two runs, **all 125 Silver files had still changed**, although rows and metadata were identical.
Comparing two versions byte by byte: only 30 bytes in the file footer differed. Spark's Parquet writer
lists each column's encodings from a hash set, in an order that changes every run. Each file is now
rewritten once with pyarrow, which writes the same bytes for the same rows. Two runs later:
**119 of 125 files identical**; only the current year's files and the build log changed.

Lesson: *"deterministic" must be checked on the bytes, not assumed from the code.*

### Key ideas in plain words

| Term | Meaning |
|---|---|
| **Measure before optimising** | Time each step over several runs; fix what grows, not what you assume is slow |
| **Incremental vs. full rebuild** | Incremental processes only new data (fast, but can drift); full rebuild recomputes everything (simple, always correct). Choose by cost |
| **Deterministic output** | Same input → byte-identical files, which makes caching, deduplication and "did anything change?" possible |
| **Content-addressed storage** | Files are stored by their hash, so identical files are stored once |
| **Data freshness / SLA** | A promise about how old data may be, checked automatically |
| **Alert hygiene** | One issue that opens, updates and closes itself, instead of a flood of e-mails |

### Interview questions

1. *Why not make Silver incremental?* Measured: the rebuild is steady at ~3 min, and incremental Spark adds drift risk.
   The real growth was storage and transfer, which deterministic files and caching fixed.
2. *How do you know the data is stale?* Check what the user sees (the published files), per source, with a limit
   and a reason for each, including "published on time but one source silently stopped".
3. *Isn't squashing history dangerous?* Bronze is append-only, so the current files hold everything; Silver can be
   rebuilt; monthly tags keep versions for users; only run while no other job writes.


## Plain language for the public (after Fix 5)

**Why:** the first version of the website spoke in the builders' words (CAMS, calibrated, EPA category,
backtest, MAE). Accurate, but a parent in Lahore can't act on words they don't understand.

| Before | After |
|---|---|
| Best estimate | Our number |
| CAMS model | Computer estimate (CAMS) |
| EPA category | Air level |
| Calibrated ground sensors | Air sensors in the city |
| Upwind smoke risk | Smoke from fires blowing this way |
| Backtest / Mean absolute error | Tested on the past year / Average miss |

- The menu has two groups: **For everyone** (Today, My city, Health advice, Compare cities, Smoke from
  fires, Words explained) and **For experts** (forecast accuracy, which data to trust, test alerts, download).
  Expert pages open with a note pointing ordinary readers back to Today / My city.
- A **Words explained** page defines every term in one or two plain sentences, in English and Urdu.
- Times on the site are now all in Pakistan time (the "updated" time used to be UTC).
- A test keeps jargon out of the titles of the pages for everyone.

**Interview angle:** *data products fail on communication more often than on computation.* Know your
audience, lead with the meaning (good/bad, what to do), and keep the method one click away for experts.

## Fix 7: Fix the LSTM, or drop it

**In one sentence:** the LSTM was worse than "tomorrow = today"; three changes made it useful, and
averaging it with LightGBM gives a forecast better than either model.

### Results (walk-forward test Nov 2025 – Dec 2026, same 4,617 days × cities for every model)

Skill = how much smaller the average miss is than "tomorrow = today" (higher is better).

| Model | Tomorrow | Day after | Smog season miss (tomorrow) |
|---|---|---|---|
| LightGBM | +8.7% | +11.3% | 15.0 |
| Old LSTM | **−6.3%** | +5.9% | 22.2 |
| + learn the change from today | −9.7% | −2.5% | 17.3 |
| + early stopping | +4.7% | +8.9% | 15.3 |
| + 3 networks, dropout (**new LSTM**) | +7.1% | +11.0% | 14.9 |
| **Average of LightGBM and new LSTM** (published) | **+10.5%** | **+13.5%** | **14.5** |

### What each change does

| Change | Plain meaning | Why it helps |
|---|---|---|
| **Residual target** | Predict "how much will it change from today", not the level | Today's level is the best single clue; the network no longer has to rediscover it |
| **Early stopping** | Hold out the last 60 days; keep the training round that did best there | Stops learning noise (overfitting); on its own, residual + fixed 40 rounds was *worse* |
| **Seed averaging** | Train 3 networks from different random starts and average them | Neural nets vary a lot between runs on small data; averaging removes that noise |
| **Ensemble** | Average two different models | Trees and recurrent nets make *different* mistakes, so they partly cancel |

### How we knew it was real, not luck

- Every model was scored on **exactly the same rows**.
- **Bootstrap over days**: resample whole days 1,000–2,000 times. The gain of the average over LightGBM
  stayed above zero: 95% interval 0.07–0.38 (tomorrow) and 0.18–0.56 µg/m³ (day after).
- **Stable over time**: the average beat LightGBM in 10 and 11 of 14 test months.
- The decision rule was set before the test: keep the LSTM only if it adds value over both baselines.

### Interview questions

1. *Your deep model lost to a naive baseline. What did you do?* Diagnosed (target choice, no early
   stopping, seed noise), changed one thing at a time on a fixed walk-forward test, and kept a step only if
   it helped. One step (residual alone) made it worse until early stopping was added.
2. *Why publish an average instead of the best model?* It was better than both, consistently across
   months and with a bootstrap interval excluding zero. And it's simple, with nothing extra to fit.
3. *Why bootstrap over days, not rows?* Forecasts for different cities on the same day share weather, so
   rows aren't independent; resampling days keeps that correlation.

## Fix 6: Daily smog alerts (without Telegram)

**In one sentence:** after every pipeline run, AirTrace decides per city whether today or tomorrow will
be Unhealthy or worse and tells people where they already are: a phone notification, a banner on the
site and a public feed, in Urdu and English.

### How it works

| Step | Pipeline task | What happens |
|---|---|---|
| Decide | `build_alerts` (after `export_open_data`) | Today and tomorrow per city: our forecast (average of the two models), else CAMS corrected with the city's last 7 days (marked "computer estimate"). Alert at PM2.5 ≥ 55.5 (EPA "Unhealthy") |
| Remember | (same) | Reads last run's public `alerts_daily.json`: each city and day is announced **once**, again **only if it gets worse**. Morning run: today + tomorrow; after 6 pm Pakistan time: tomorrow only |
| Publish | `publish_open_data` | `alerts_daily.json` (30-day history + outlook) and `alerts.xml` (RSS) go out with the dataset |
| Send | `send_alerts` (only after publishing worked) | One ntfy notification per city topic (`airtrace-pk-lahore` ...) and one summary to `airtrace-pk` |

### Why these choices

| Choice | Reason |
|---|---|
| **ntfy** instead of Telegram/WhatsApp/SMS | Free, open source, no account for us or the reader, one HTTP request to send. WhatsApp and SMS cost money per message |
| **Send after publish** | The published history is the memory. If publishing fails, nothing is sent, so the next run can't announce the same thing twice (no "exactly-once" infrastructure needed) |
| **Once per city and day; repeat only if worse** | Alert fatigue: people mute a channel that repeats itself |
| **Mark estimates** | 9 cities have no forecast of our own; their message says it is a computer estimate |

### Interview questions

1. *How do you avoid duplicate alerts without a database?* The published feed is the state: read the
   last version, compare per (city, day, level), write the new version, send only after the write succeeded.
2. *What happens if sending fails?* The alert is already in the history, so it isn't retried: at-most-once
   delivery, on purpose, because a late or repeated smog alert is worse than a missed one, and the
   site banner and feed still show it.
3. *Why per-city topics?* People only care about their own city; one national topic gives a daily summary.


## P0-1: Securing the public alerts

**In one sentence:** free ntfy topics let anyone post, and the fix that blocks strangers costs
money, so AirTrace makes every real alert **checkable** instead, and is ready for real access
control the day it is approved.

### Terms

| Term | Plain meaning |
|---|---|
| **Authentication** | Proving who you are (a token, a password) |
| **Authorization** | What you are then allowed to do (read a topic, write to it) |
| **Spoofing** | Sending a message that pretends to come from someone else |
| **Fail closed** | When something is wrong (no token), do nothing rather than carry on unsafely |
| **Bearer token** | A secret sent in the `Authorization` header; whoever holds it is let in, like a ticket |
| **Source of truth** | The one place whose copy counts when copies disagree: here the write-protected `alerts_daily.json` |
| **Prevention vs detection** | Stopping the bad action vs making it easy to spot. Without a paid plan we can only do detection |

### What was found

* Publishing to an unreserved ntfy.sh topic with no credentials returned **200**; with a wrong
  token, **401**. Tested on a throwaway topic, never on ours.
* ntfy.sh's own plan list: the free plan has **0 reserved topics**; protected topics start at
  $6/month for 3. AirTrace has 21 topics.
* A second leak was found on the way: a Telegram error was logged with the exception text, which
  contains the request URL, which contains the bot token. Now only the error type is logged.

### What was built

| Piece | Why |
|---|---|
| Alert codes (`LHE-2612200815`) + "Is this alert real?" on the site | Turns "trust the channel" into "trust the site", whose data only the pipeline can write (anonymous write test: 401) |
| `NTFY_TOKEN` / `NTFY_URL` / `NTFY_REQUIRE_AUTH` | Real authorization the moment topics are reserved or self-hosted; https only; refuse to send without a token when required |
| 401/403 fails the run | A rejected credential, or someone reserving our topic name, is a security event, so it must be seen |
| Errors logged as topic + status only | Secrets can hide in URLs and exception messages |
| Sent-ledger | A retried task doesn't send the same message twice |
| Test that scans tracked files for token patterns | Catches a committed secret in CI |

### Interview questions

1. *Is a secret topic name enough?* No. It's a password that is shared with every subscriber and
   printed on the website. Real protection needs write permission tied to a credential.
2. *You couldn't block fake messages. What did you do?* I was honest about it (detection, not
   prevention), moved trust to a write-protected source of truth, made each message carry a code
   that can be checked there, and built the authenticated path so turning it on is a config change.
3. *How do you keep tokens out of logs?* Never log request URLs, headers or raw exception text from
   HTTP clients; raise your own error with only safe fields; and test it by asserting the token is
   absent from captured logs.
4. *How do retries interact with deduplication?* Across runs the published feed prevents repeats.
   Within a run, a small ledger of delivered messages lets a retry send only what failed.

## P0-2: Saying what each number is

**In one sentence:** a number from a sensor and a number from a computer model looked the same on
the site, so every value now carries a label (measured, calibrated, partly estimated, computer
estimate, no data) and the age of its newest real reading.

### Terms

| Term | Plain meaning |
|---|---|
| **Data provenance** | Where a value came from and what was done to it on the way |
| **Lineage** | The chain of tables a value passed through (Bronze → Silver → Gold) |
| **Reference-grade** | An accurate, certified instrument (official monitor). Calibrated low-cost sensors are *not* this |
| **Calibration** | Correcting a sensor brand's known error using times it stood next to a reference monitor |
| **Coverage / completeness** | Share of hours that have a value at all; share of those that came from sensors |
| **Freshness** | Age of the newest *observation*, not of the page or the pipeline run |
| **Leave-one-out test** | Hide one part of the data, predict it from the rest, measure the error. Here: hide sensors, compare 1 sensor with the median of the others |
| **Silent imputation** | Filling a missing value without saying so (e.g. drawing a line across a missing day). Banned here: gaps stay gaps |
| **dbt unit test** | A test of one model's SQL on a few hand-written input rows with the expected output, run before the model is built |

### What was found and changed

* Abbottabad showed the model almost all the time while 1–2 real sensors were reporting: the
  3-sensor rule meant "robust truth", and it was being used for display as well.
* The rule was **tested, not just lowered**: one sensor 14.4 µg/m³ off, the adjusted model
  23.7–27.2. So the *display* uses 1–2 sensors (named `sensors_limited`), while the *truth used
  for judging* forecasts and scores keeps 3+. Two jobs, two rules.
* New `fct_city_status`: sensors active / reporting, newest reading, 7-day sensor share.
* Dashboard: labels everywhere, empty map rings for estimates, a "sensor-measured only" ranking,
  one dot per day in charts with gaps for missing days, a warning box on estimated city pages.

### Interview questions

1. **Why keep a 3-sensor rule for training truth but allow 1 sensor for display?** Display asks
   "what is the best value we have?"; training and scoring ask "what can we treat as truth?".
   One noisy device is fine for the first (it still beats the model), not for the second.
2. **How did you test that one sensor is good enough?** Leave-one-out on city-hours with 5+
   sensors: compare one sensor, two, and the model with the median of the remaining sensors.
3. **Why not reject single readings far from the model?** Because the model is the worse source:
   such a gate rejected readings that were still closer to the truth than the model.
4. **Why measure freshness from the observation time?** A pipeline can run on time and still
   publish old data (a sensor stops). Users care how old the air reading is.
5. **How do you avoid misleading charts?** No interpolation over missing days, a mark per day
   showing its source, dashed lines for estimated cities, and the label next to every number.
6. **How did you keep older data and consumers working?** New columns only (nothing renamed),
   a fallback that derives the label from the old source column, a changelog entry.

## P0-2b: When two sensors disagree, and keeping alerts safe

**What went wrong.** P0-2 let 1–2 sensors set the *displayed* value. The smog alerts for
cities without a forecast correct CAMS with "our number ÷ CAMS" over 7 days, so that change
quietly fed one sensor (Hyderabad, Larkana) or two disagreeing ones (Abbottabad) into the
alerts: the multiplier jumped from about 1.4 to as much as 3.0, and alerts went out. The lesson:
**a change in one table can change every consumer of it**. The deployment check caught it.

**Terms.**
* *Downstream consumer*: anything that reads a table (dashboard, alerts, models). Changing a
  column's meaning changes them all.
* *Corroboration*: a reading confirmed by an independent one (a monitor, 3+ sensors, or a second
  sensor that agrees).
* *Safeguard / fallback*: when the evidence is too weak, use a known, conservative value (here,
  CAMS × the 3+-sensor ratio, else the national ratio) instead of the raw input.

**What was done.**
* `fct_source_comparison_hourly` keeps the lowest and highest sensor; `fct_city_hourly` labels
  each hour `consensus`, `agree`, `disagree`, `single`; `fct_city_daily` gets `sensor_check`.
* The disagreement rule (> 2× and > 30 µg/m³) came from a study of 133,462 sensor pairs judged
  against the other sensors in the same hour, not from a guess.
* The value shown is not changed (the pair mean still beats the model); it is labelled.
* The alert multiplier uses only trusted days; the feed says which basis was used.

### Interview questions

1. **Why did a display change affect alerts?** The alert code reused the displayed value as
   "ground truth" for its multiplier. Find every reader of a column before changing what it means.
2. **How can you detect a bad sensor when there are only two?** You can't tell *which* is bad, only
   that they disagree. Mark it, don't guess, and don't let it drive decisions.
3. **Why not just take the lower reading?** No evidence says the lower one is right; under-warning
   in smog is also a harm. Falling back to an independent, checked ratio is defensible.
4. **How did you choose 2× and 30 µg/m³?** Leave-one-out on hours with 5+ sensors: error of the
   pair mean by how far apart the pair was; the rule flags the 6 % of pairs with large errors.
5. **How did you check the fix?** Unit tests for every case (no sensor to 3+, too few days,
   clamping, old data), and a 90-day replay of the multiplier and alert days before and after.

## P0-3 step 1: Recording what each forecast could see

**Why.** The P0.3 investigation found forecasts made from 16-day-old sensor truth, evening
forecasts made from a day that had not ended, and live weather from a different source
(forecast model) than training (ERA5). None of this was visible, because a forecast file held
only the numbers. You cannot judge, or explain, a prediction without knowing its inputs.

**Terms.**
* *Provenance / lineage*: where a value came from and what it was built on.
* *Train/serve skew*: the model sees different kinds of input when it is used than when it was
  trained (here ERA5 vs forecast-model weather).
* *Not recorded vs unavailable*: "we did not write it down" (old files) is different from "the
  data did not exist". Mixing them up would make old forecasts look broken.

**What was done.** `forecast/predict.py` adds seven columns to every new forecast, computed
only from data on or before the issue day; `forecasts_latest` publishes them (typed NULLs and
`not_recorded` for older files); the BigQuery loader now merges the columns of all forecast
files, so an old file read first cannot drop the new columns.

**How we proved nothing else changed.** The current code was run twice on the same data
(identical: it is deterministic), then the new code: all 66 predictions identical. A test adds
an unfinished next day with absurd values and checks the forecasts do not move.

### Interview questions

1. **Why store input metadata with each prediction instead of recomputing it later?** Data is
   revised (late sensor readings, ERA5 replacing forecast weather); only a snapshot taken at
   prediction time tells you what the model actually saw.
2. **How did you make sure a "metadata only" change didn't change the model?** Same data, same
   seeds, compare every prediction before and after; plus a test that future data cannot reach
   the features.
3. **How do you add columns to an append-only dataset without rewriting history?** Read with
   union-by-name, fill missing columns with typed NULLs, and label them "not recorded".

## P0-3 step 2: Not showing forecasts we have reason to distrust

**Why.** Step 1 made each forecast say what it was built on. Four cities were being forecast
from sensor data 16 days old, and in backtests such forecasts missed by much more. Showing them
as "Our forecast" next to good ones would tell people they are equally trustworthy.

**Terms.**
* *Graceful degradation*: when an input is missing, fall back to something honest (the raw
  CAMS estimate, labelled as a model, plus the reason) instead of a confident-looking number.
* *Presentation layer vs model layer*: the model still runs and its numbers are kept (experts'
  page, open dataset); only what ordinary visitors see changes. Easy to undo, easy to audit.
* *Single source of truth for rules*: one pure module (`forecast_rules.py`) decides for every
  page, so the city page and the experts' table cannot drift apart. A test renders both pages
  for every state and checks they agree; it caught a real mismatch while building.

### Interview questions

1. **Why withhold a forecast instead of just adding a warning?** People read the number and skip
   the warning. When we know the inputs are far out of date (and tests show such forecasts are
   worse), not showing it is the honest choice; experts can still see it.
2. **Why is "not recorded" different from "stale"?** Old forecasts never wrote down their
   inputs. Judging them with today's data would invent history; we say we don't know.
3. **How do you test a UI rule without a browser?** Streamlit's AppTest runs the real page code
   in-process with fake data; assert on the rendered elements.

## P0-3: Alert transparency without changing the alerts

**Why.** The city page stopped showing stale forecasts, but the smog alerts still used them.
The alert audit found that removing them would have lowered Faisalabad's alert while its own
cross-checked sensors showed Very unhealthy air. For a public-health warning, a missed alert
costs more than an over-careful one, so the alerts stay as they are and say what they rest on.

**Terms.**
* *Provenance travels with the value*: the alert copies the input record of the exact forecast
  it used, so an alert sent on Monday still says what Monday's forecast knew, even after newer
  forecasts arrive. Nothing is recomputed later from today's data.
* *Behaviour-preserving change*: proven by rebuilding the feed from the same inputs with the
  old and the new code and comparing every value, level, source and alert (only new fields and
  an appended note may differ).
* *One rule, two languages of code*: the feed (Python package) and the website use the same
  classification; a test checks they agree for every case.

### Interview questions

1. **Why not just drop alerts based on stale forecasts?** It can turn a correct warning into a
   missed one; we measured that it would have here. Disclose first, change policy on evidence.
2. **How do you prove a "labels only" change did not change behaviour?** Run old and new code
   on identical inputs and diff everything except the new fields.
3. **How do you keep an append-only alert history honest when you add fields?** Never backfill
   old records; new records carry the new fields; readers treat missing as "not recorded".

## P0-3 step 3: Scoring forecasts by the quality of their inputs

**Why.** Step 2 hides forecasts made from old sensor data. That rule should rest on evidence:
are such forecasts really worse, and from what age? This step measures it, without changing a
single forecast.

**Terms.**
* *Point-in-time evaluation*: judge a forecast only with what was known when it was made. The
  live forecasts recorded their inputs; the backtest's had to be *reconstructed* from today's
  rebuilt data, which is close but not exact (late data, revised weather), so it is labelled so.
* *First-issued vs latest-issued*: a forecast can be reissued later the same day with more
  data. Scoring only the latest version flatters the model; scoring the first measures what
  readers saw first. Each version is counted once, never as extra forecasts.
* *A fair baseline*: persistence ("the last sensor day stays the same") must use the last day
  known at issue time, and every model is scored on exactly the same rows as the baseline;
  otherwise a model can look better just by being scored on easier days.
* *Week-block bootstrap*: days in one week share weather, so they are not independent.
  Resampling whole weeks gives honest ranges; a skill whose range includes 0 is not proof.
* *Evidence thresholds set in advance*: "insufficient" below 50 forecasts or 4 weeks was fixed
  before looking at results, so the labels cannot be bent to fit them.
* *Selection effect*: a forecast can be scored only when its target day has truth, so the worst
  stale periods (no truth for weeks) are missing from the stale group.

* *Confounding and leave-one-out*: the raw result said "65 % worse". Dropping one city (Sukkur)
  cut that to 12 %, because its gaps fall in winter smog, when every forecast is harder.
  Comparing like with like (same city, month, lead day) gave 24 %. Always ask whether one group
  carries the result before believing an average.

### Interview questions

1. **How do you test whether stale inputs hurt a forecast without leakage?** Classify each
   forecast by what it could see when made (recorded, or reconstructed with the same rule),
   build persistence from the same information, score both on the same rows.
2. **Why report first-issued and latest-issued forecasts separately?** Reissues have more data;
   mixing them, or counting each as a forecast, overstates accuracy and sample size.
3. **Your skill is +20 % on 6 forecasts. Is the model good?** Not known: one week, no range;
   label it insufficient and wait for the prospective period to grow.

## P0-3 step 4: Is the forecast useful in *my* city?

**Why.** "12 % better on average" is no help to someone in Quetta if the forecast adds nothing
there. Scoring each city alone shows where it helps and where it is not shown to.

**Terms.**
* *Heterogeneity*: one average made of different local results. Always look at the parts.
* *No clear difference is not "bad"*: the range includes 0, so the data fits a small gain, no
  gain or a small loss. Absence of proof is not proof of absence.
* *Multiple comparisons*: test 26 city results at 95 % and one or so can look real by luck.
  Repeating the check with a stricter range shows which labels survive.
* *External validity*: Faisalabad's good score comes from days with fresh sensors. Its sensors
  have stopped counting since, so the score does not describe today's forecast.

### Interview questions

1. **Your model wins on average. What next?** Break it down by city, season and input quality,
   with ranges, and report the groups where it does not win.
2. **Why not hide a city with an unclear result?** Users there would assume the average applies.
3. **How do you avoid false wins over many cities?** Fix the rule first, count the comparisons,
   and check which results survive a stricter range.

## P0-3 step 5: How wrong might this forecast be?

**Why.** "185" looks exact. "Range from past tests: 128 to 232" shows how far off such forecasts
have been, using history instead of an invented confidence figure.

**Terms.**
* *Prediction interval*: a range meant to hold a stated share of real values (here 8 in 10).
* *Coverage*: the share it really held. Always measure it on data the range did not learn from.
* *Walk-forward check*: judge each month using earlier months only, as in real use.
* *Conditional coverage*: coverage inside a group, such as smog season. A range can hold 82 % on
  average yet only 63 % in smog season, by being too wide in summer and too narrow in autumn.
* *Heteroscedasticity*: errors grow with the level. Being 20 off matters little at 200 and a lot
  at 30, so a range that scales with the forecast fits better than a fixed plus or minus.

### Interview questions

1. **How did you validate the intervals?** Learned on earlier months, tested on later ones, with
   the pass limits written down first, overall and for smog season alone.
2. **What if a city fails?** The page says no range is shown and why. A wrong range is worse than
   none.
3. **Why not say "80 % confident"?** The figure describes past forecasts as a group. It is not the
   chance that this one is right.

## UI-10: Updating a site while people are using it

**Why.** All visitors share one running Python. When new code arrived, one visitor's page load
threw the old code out of memory while other pages were still loading it. In a test with five
visitors and seven updates, most page loads failed or mixed two versions.

**What changed.** `dashboard/fresh.py` loads the site's own code as one set. `app.py` only starts
the site, and the frame around the pages moved to `dashboard/frame.py`.

**Terms.**
* *Race condition*: a result that depends on who happens to be first. It comes and goes, so it
  rarely shows when one person tries the site alone.
* *Lock*: only one thread may pass at a time; the others wait. Here: one visitor loads the new
  code, and the rest then use it.
* *Atomic*: all or nothing. A visitor gets the whole old version or the whole new one.
* *Mutation check*: take one protection out on purpose and see whether a test fails. If none
  does, that protection is untested.

### Interview questions

1. **How did you find it?** By reading the reload code, then proving it: a script updated a copy
   of the site while visitors kept loading pages, and counted errors and mixed versions.
2. **Why not just restart the site?** A restart also works, but someone has to remember it and
   everyone waits. It stays the fallback.
3. **What does a page do that is already open?** It keeps the version it started with until its
   next full load.

## P0-3 step 7: A test nobody studies for

**Why.** We picked our models with the past-year test. If we also use it as the final grade, we
grade ourselves on questions we have already seen. New days from 21 December 2026 are the real
exam, and early marks from a handful of days must not be read as a result.

**What changed.** The past-year test stops before 21 December. The page for experts says how many
real forecasts have been checked and how many it takes. A test in the code fails if someone
changes the forecast method or the limits without writing it down.

**What we found.** The past-year test had no end date. Every Sunday it would have taken in more
of the exam days, without any error or warning.

**Terms.**
* *Holdout (test) period*: data kept aside that no decision may use.
* *Data leakage*: information from the test reaching the model or the choices behind it. Results
  then look better than real use.
* *Prospective evaluation*: judging forecasts that were issued before the outcome was known.
* *Sample size*: how many cases a result rests on. Days in a row are alike, so 50 forecasts from
  one week say less than 50 from four weeks. That is why we ask for both.
* *Fingerprint (hash)*: a short code worked out from a text. Change the text and the code changes,
  so a test can notice it.

### Interview questions

1. **Your live skill was +18 %. Why not advertise it?** It rested on 46 forecasts from two weeks.
   In the test period alone, the next day looked better and the day after slightly worse. Neither
   can be judged yet.
2. **Do the models stand still during the test period?** No. They learn from each new day, as in
   real use. The method stands still: same features, settings and limits.
3. **What if you must fix a bug in it?** Write down what changed and when, and judge the results
   before and after apart.
