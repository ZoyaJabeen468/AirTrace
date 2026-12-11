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

## 5. GitHub Student Pack ✅

Active until **1 December 2027**. It gives GitHub Pro: 180 Codespaces core-hours and 20 GB of Codespaces storage per month. Always **stop** a Codespace when you finish (it also auto-stops after 30 minutes idle), so hours aren't wasted.
