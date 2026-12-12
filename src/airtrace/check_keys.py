"""Check that every API key in .env works, without ever printing a key.

Run:  .venv\\Scripts\\python -m airtrace.check_keys

Each check makes one tiny request to the real service and reports OK / FAIL.
Error messages are kept generic on purpose: an exception can contain the
request URL, and for FIRMS the key is part of the URL.

A service that is DOWN (HTTP 5xx, 429 or no connection) is only a warning: it says
nothing about the key, and the collector already copes with one source failing.
Only a missing or rejected key fails the check (exit code 1).
"""

from __future__ import annotations

import re
import sys

import requests

from airtrace.common.config import get_settings

TIMEOUT = 20


class ServiceDown(RuntimeError):
    """The service didn't answer properly; the key may still be fine."""


def _get(url: str, **kwargs) -> requests.Response:
    try:
        r = requests.get(url, timeout=TIMEOUT, **kwargs)
    except requests.RequestException as exc:  # never echo the URL (may hold a key)
        raise ServiceDown(f"network error ({type(exc).__name__})") from None
    if r.status_code >= 500 or r.status_code == 429:
        raise ServiceDown(f"service unavailable (HTTP {r.status_code})")
    return r


def check_open_meteo(_settings) -> str:
    r = _get(
        "https://air-quality-api.open-meteo.com/v1/air-quality",
        params={"latitude": 31.52, "longitude": 74.36, "hourly": "pm2_5", "forecast_days": 1},
    )
    r.raise_for_status()
    values = [v for v in r.json()["hourly"]["pm2_5"] if v is not None]
    return f"no key needed; Lahore PM2.5 forecast today up to {max(values):.0f} µg/m³"


def check_firms(settings) -> str:
    key = settings.require("firms_map_key")
    r = _get(f"https://firms.modaps.eosdis.nasa.gov/mapserver/mapkey_status/?MAP_KEY={key}")
    if r.status_code != 200 or "transaction_limit" not in r.text:
        raise RuntimeError(f"key rejected (HTTP {r.status_code})")
    data = r.json()
    return (
        f"key valid; used {data.get('current_transactions')} of "
        f"{data.get('transaction_limit')} requests in the current 10-minute window"
    )


def check_openaq(settings) -> str:
    key = settings.require("openaq_api_key")
    r = _get(
        "https://api.openaq.org/v3/locations",
        params={"iso": "PK", "limit": 1},
        headers={"X-API-Key": key},
    )
    if r.status_code in (401, 403):
        raise RuntimeError(f"key rejected (HTTP {r.status_code})")
    r.raise_for_status()
    results = r.json().get("results", [])
    sample = results[0]["name"] if results else "none"
    return f"key valid; Pakistan stations available (e.g. '{sample}')"


def check_hf(settings) -> str:
    token = settings.require("hf_token")
    repo = settings.require("hf_dataset_repo")
    r = _get(
        "https://huggingface.co/api/whoami-v2",
        headers={"Authorization": f"Bearer {token}"},
    )
    if r.status_code == 401:
        raise RuntimeError("token rejected (HTTP 401)")
    r.raise_for_status()
    data = r.json()
    user = data.get("name")
    role = data.get("auth", {}).get("accessToken", {}).get("role", "unknown")
    owner = repo.split("/")[0]
    problems = []
    if role not in ("write", "fineGrained"):
        problems.append(f"token type is '{role}', needs 'write'")
    if owner.lower() != str(user).lower():
        problems.append(f"HF_DATASET_REPO owner '{owner}' differs from your username '{user}'")
    if problems:
        raise RuntimeError("; ".join(problems))
    return f"token valid for user '{user}' (type: {role}); lake repo will be '{repo}'"


def check_gcp(settings) -> str:
    project = settings.require("gcp_project_id")
    if not re.fullmatch(r"[a-z][a-z0-9-]{4,28}[a-z0-9]", project):
        raise RuntimeError(f"'{project}' doesn't look like a project ID")
    return f"project ID '{project}' is well-formed (login is checked in Phase 3)"


CHECKS = [
    ("Open-Meteo", check_open_meteo),
    ("NASA FIRMS", check_firms),
    ("OpenAQ", check_openaq),
    ("Hugging Face", check_hf),
    ("GCP project", check_gcp),
]


def main() -> int:
    settings = get_settings()
    failures = down = 0
    for name, check in CHECKS:
        try:
            print(f"  OK    {name:<13} {check(settings)}")
        except ServiceDown as exc:
            down += 1
            print(f"  WARN  {name:<13} {exc}; key not checked, continuing")
        except Exception as exc:  # report and keep checking the others
            failures += 1
            print(f"  FAIL  {name:<13} {exc}")
    if failures:
        print(f"\n{failures} check(s) failed.")
    elif down:
        print(f"\nNo key problems; {down} service(s) unavailable right now.")
    else:
        print("\nAll keys work.")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
