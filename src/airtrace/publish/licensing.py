"""Licences of the ground-sensor data we republish (Fix 4).

    python -m airtrace.publish.licensing check   # compare OpenAQ's live records with the seed

OpenAQ passes on data from many providers and asks users to follow each provider's terms.
It records a licence on every location. The reviewed licence of each provider is kept in
dbt/seeds/provider_licence.csv. On every run this module compares that file with the
locations just collected:

- a provider whose licence CHANGED  -> error: the export stops until a person re-reviews it
- a provider that is NEW            -> warning: dbt marks it not republishable until reviewed
- a provider without a stated licence stays can_republish = false

It also gathers the monitor owners named in each licence's attribution, for the credits.
"""

from __future__ import annotations

import csv
import gzip
import json
import sys
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

from airtrace.common.config import PROJECT_ROOT, get_settings
from airtrace.common.logging import get_logger

log = get_logger("licensing")

SEED = PROJECT_ROOT / "dbt" / "seeds" / "provider_licence.csv"
NOT_STATED = "not stated"
# placeholder owner names seen on OpenAQ that are not real attributions
PLACEHOLDERS = {"unknown person", "unknown governmental organization", "openaq admin",
                "homer simpson", "sensor"}  # fmt: skip


@dataclass
class Observed:
    licences: dict[str, set[str]] = field(default_factory=lambda: defaultdict(set))
    owners: dict[str, set[str]] = field(default_factory=lambda: defaultdict(set))
    locations: dict[str, int] = field(default_factory=lambda: defaultdict(int))


def reviewed(path: Path = SEED) -> dict[str, dict]:
    with path.open(encoding="utf-8") as fh:
        return {r["provider"]: r for r in csv.DictReader(fh)}


def observe(locations: list[dict]) -> Observed:
    obs = Observed()
    for loc in locations:
        provider = (loc.get("provider") or {}).get("name") or "?"
        obs.locations[provider] += 1
        lics = loc.get("licenses") or []
        if not lics:
            obs.licences[provider].add(NOT_STATED)
        for lic in lics:
            obs.licences[provider].add(lic.get("name") or NOT_STATED)
            owner = ((lic.get("attribution") or {}).get("name") or "").strip()
            if owner and owner.lower() not in PLACEHOLDERS:
                obs.owners[provider].add(owner)
    return obs


def compare(obs: Observed, seed: dict[str, dict]) -> tuple[list[str], list[str]]:
    """(errors, warnings) of the live records against the reviewed licences."""
    errors, warnings = [], []
    for provider, lics in sorted(obs.licences.items()):
        if provider not in seed:
            warnings.append(
                f"new provider {provider!r} ({obs.locations[provider]} locations, licence "
                f"{sorted(lics)}): not republished until added to {SEED.name}"
            )
        elif lics != {seed[provider]["licence"]}:
            errors.append(
                f"{provider}: OpenAQ now records {sorted(lics)}, reviewed licence is "
                f"{seed[provider]['licence']!r}. Re-review it and update {SEED.name}."
            )
    return errors, warnings


def latest_locations(bronze: Path) -> list[dict] | None:
    files = sorted((bronze / "openaq").rglob("locations__*.json.gz"), key=lambda p: p.name)
    if not files:
        return None
    body = json.loads(gzip.open(files[-1]).read())["response"]
    return body.get("results", body) if isinstance(body, dict) else body


def check(bronze: Path | None = None) -> tuple[int, Observed | None]:
    """0 = fine (or nothing to check), 1 = a reviewed licence changed."""
    locations = latest_locations(bronze or get_settings().data_dir / "bronze")
    if locations is None:
        log.warning("No OpenAQ locations collected on this machine: licence check skipped")
        return 0, None
    obs = observe(locations)
    errors, warnings = compare(obs, reviewed())
    for w in warnings:
        log.warning(w)
    for e in errors:
        log.error(e)
    if not errors:
        log.info("Licences match the reviewed list for %d providers", len(obs.licences))
    return (1 if errors else 0), obs


def credits_markdown(obs: Observed | None, seed: dict[str, dict] | None = None) -> str:
    """The ground-sensor part of the dataset card's credits."""
    seed = seed or reviewed()
    lines = [
        "### Ground sensors (via OpenAQ)",
        "",
        "Accessed through the [OpenAQ](https://openaq.org) API; OpenAQ asks for attribution "
        "to OpenAQ and to each original provider. Licences as OpenAQ records them, checked "
        "on every run:",
        "",
        "| Provider | Licence | Published per sensor? | Credit |",
        "|---|---|---|---|",
    ]
    for provider, r in sorted(seed.items()):
        lic = f"[{r['licence']}]({r['licence_url']})" if r["licence_url"] else r["licence"]
        pub = (
            "yes"
            if r["can_republish"].lower() == "true"
            else "**no** (used only inside aggregates)"
        )
        owners = sorted((obs.owners.get(provider) if obs else None) or [])
        credit = provider + (f"; monitor owners: {', '.join(owners)}" if owners else "")
        lines.append(f"| {provider} | {lic} | {pub} | {credit} |")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    args = argv if argv is not None else sys.argv[1:]
    if args != ["check"]:
        print("usage: python -m airtrace.publish.licensing check")
        return 2
    return check()[0]


if __name__ == "__main__":
    sys.exit(main())
