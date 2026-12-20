# AirTrace Setup Guide

Everything here stays **inside the project folder**. Nothing is installed system-wide, and no Windows settings change. Deleting the `AirTrace` folder removes it all.

## 1. Python environment (already done)

A virtual environment lives in `.venv/` inside the project. We **don't "activate" it**: on Windows that can require changing PowerShell's script policy, which is a system setting. Instead we call its Python directly:

```powershell
.venv\Scripts\python -m pytest
```

If you ever need to recreate it:

```powershell
python -m venv .venv
```
```powershell
.venv\Scripts\python -m pip install -e ".[dev]"
```

## 2. Your API keys go in `.env`

1. Copy the template: `copy .env.example .env`
2. Open `.env` in any text editor and paste your values after the `=` signs.
3. `.env` is listed in `.gitignore`, so **it will never be uploaded to GitHub**.

| Variable | Where to get it | Needed from |
|---|---|---|
| `FIRMS_MAP_KEY` | Email from NASA FIRMS | Phase 1 |
| `OPENAQ_API_KEY` | explore.openaq.org, then Account, then API Key | Phase 1 |
| `HF_TOKEN` | huggingface.co/settings/tokens, then *Create new token*, type **Write** | Phase 1 |
| `HF_DATASET_REPO` | `<your-hf-username>/airtrace-lake` (created in Phase 1) | Phase 1 |
| `GCP_PROJECT_ID` | BigQuery console, the project name at top-left (e.g. `airtrace-123456`) | Phase 3 |

**Never paste keys into chat, code files or screenshots.** If a key leaks, revoke it on the provider's website and create a new one.

## 3. Same keys on GitHub (for scheduled runs)

GitHub Actions can't read your `.env`. On GitHub open the repo, then **Settings → Secrets and variables → Actions → New repository secret**, and add each variable above with the same name. Secrets are encrypted, and they stay hidden even in a public repo.

## 4. Daily commands

| Task | Command |
|---|---|
| Run tests | `.venv\Scripts\python -m pytest` |
| Check code style | `.venv\Scripts\python -m ruff check .` |
| Auto-format code | `.venv\Scripts\python -m ruff format .` |
| Download the lake (Bronze) | `.venv\Scripts\python -m airtrace.common.lake_sync pull bronze` |
| Build Silver (Spark, ~12 min) | `.venv\Scripts\python -m airtrace.silver.build` |
| Build Gold (dbt on DuckDB, seconds) | `.venv\Scripts\python -m airtrace.warehouse.dbt_run build` |
| dbt docs + lineage page | `.venv\Scripts\python -m airtrace.warehouse.dbt_run docs generate --static`, then open `dbt\target\static_index.html` |

## 5. BigQuery access for GitHub Actions (Module 4, one time, about 5 minutes)

GitHub needs its own login to put tables into your BigQuery sandbox. That login is a
**service account** (a robot user) with a **JSON key**. It's free and needs no card.

1. Open console.cloud.google.com and make sure the project at the top is **airtrace-517413**.
2. Menu → **IAM & Admin → Service Accounts** → **Create service account**. Name: `airtrace-ci`. Click **Create and continue**.
3. Add two roles: **BigQuery Data Editor** and **BigQuery Job User**. Click **Done**.
4. Click the new account → **Keys** tab → **Add key → Create new key → JSON**. A `.json` file downloads.
   Treat it like a password: don't put it in the project folder, don't screenshot it, don't paste it in chat.
5. Put it in GitHub Secrets from PowerShell in the project folder (replace the path with yours):

   ```powershell
   Get-Content "$HOME\Downloads\airtrace-517413-xxxxxxxx.json" -Raw | gh secret set GCP_SA_KEY
   ```

6. Delete the downloaded file (or keep it outside the repo and set `GCP_SA_KEYFILE` to its path in `.env` if you want to load BigQuery from the laptop).

From the next "Build Silver + Gold" run, the workflow loads Silver into the `airtrace_silver`
dataset and dbt builds `airtrace_staging`, `airtrace_intermediate` and `airtrace_gold` in BigQuery.

## 6. Telegram alerts (Module 2, optional, about 5 minutes)

Without these two secrets the alert bot runs in **dry-run** mode: it builds every message
and measures latency, but sends nothing. To receive real alerts:

1. In Telegram, open **@BotFather** (the blue tick one) → send `/newbot` → choose a name
   (e.g. *AirTrace Alerts*) and a username ending in `bot`. BotFather replies with a
   **token**. Treat it like a password: don't paste it in chat or commit it.
2. Create a Telegram **channel** (e.g. *AirTrace Smog Alerts*), open its settings →
   Administrators → add your bot as an admin (it only needs "Post messages").
3. The chat ID of a public channel is its username, e.g. `@airtrace_alerts`.
4. Save both as GitHub secrets (in PowerShell, from the project folder):

   ```powershell
   gh secret set TELEGRAM_BOT_TOKEN
   ```

   ```powershell
   gh secret set TELEGRAM_CHAT_ID
   ```

   Each command asks you to paste the value; it isn't shown or saved in history.
5. Run **Actions → Streaming (Kafka + Spark) → Run workflow**. Alerts arrive in the channel.

## 6b. Protected alert publishing (optional, needs approval: paid ntfy plan)

Free ntfy topics accept messages from anyone, so every alert carries a code the site can
check. To block strangers completely, the topics must be reserved on a paid ntfy plan
(or a self-hosted ntfy server). The steps, settings (`NTFY_TOKEN`, `NTFY_URL`,
`NTFY_REQUIRE_AUTH`) and the check that it worked are in [SECURITY.md](SECURITY.md).
Without them, nothing changes: alerts are published anonymously as before.

## 7. Publish the open dataset and the dashboard (Module 9, about 10 minutes)

Until you do this, the pipeline still builds the open dataset every run (`data/open/`),
but the **publish** task is skipped, and the dashboard only runs on your laptop:

```powershell
.venv\Scripts\python -m streamlit run dashboard/app.py
```

Making the data public is your decision. It contains only public-source data (no keys,
no personal data), but once public, others can copy it.

1. **Public dataset repo.** On huggingface.co → **New dataset** → name `airtrace-open` →
   **Public** → Create. (Keep `airtrace-lake` private: it is the working lake.)
2. **Tell the pipeline its name** (a GitHub *variable*, not a secret, because it is public):

   ```powershell
   gh variable set HF_OPEN_REPO --body "ZoyaJabeen/airtrace-open"
   ```

   The next pipeline run uploads every table + the dataset card (`README.md`) in one
   commit. Your existing `HF_TOKEN` secret needs **write** access to this repo too.
3. **Dashboard.** Go to share.streamlit.io → sign in with GitHub → **Create app** →
   repository `ZoyaJabeen468/AirTrace`, branch `main`, file `dashboard/app.py`.
   Under **Advanced settings → Secrets** paste:

   ```toml
   AIRTRACE_DATA_URL = "https://huggingface.co/datasets/ZoyaJabeen/airtrace-open/resolve/main"
   ```

   (The theme is in `.streamlit/config.toml` at the repository root, where the cloud reads it.)
   Deploy. The app reads the public files, so it needs no token, and it refreshes by
   itself (cached 1 hour) after every pipeline run.

   The language switch (English / اردو) is at the top right. Before going public, ask a
   native Urdu reader to check `dashboard/i18n.py` and the advice texts in
   `dashboard/style.py` and `dashboard/health_text.py` (ideally a doctor checks the health page too).

## 8. GitHub Student Pack ✅

Active until **1 December 2027**. It gives GitHub Pro: 180 Codespaces core-hours and 20 GB of Codespaces storage per month. Always **stop** a Codespace when you finish (it also auto-stops after 30 minutes idle), so hours aren't wasted.
