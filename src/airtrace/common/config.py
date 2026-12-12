"""Configuration: the list of monitored cities and the runtime settings.

Two kinds of configuration, kept apart on purpose:

* **cities.yaml**: *what* we monitor. Not secret, so it is committed to Git.
* **environment variables / .env**: *how* we run, including API keys. Secret,
  so it is never committed. Locally the values come from a `.env` file; on
  GitHub Actions they come from repository Secrets.

Interview point: "configuration lives outside the code". Adding a city or
switching the storage backend is a config change, not a code change.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

import yaml
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_CITIES_FILE = PROJECT_ROOT / "config" / "cities.yaml"

VALID_PROVINCES = {"ICT", "Punjab", "Sindh", "KP", "Balochistan", "GB", "AJK"}

# Rough bounding box of Pakistan (lon_min, lat_min, lon_max, lat_max).
# Used to catch typos such as swapped latitude/longitude.
PAKISTAN_BBOX = (60.5, 23.5, 77.9, 37.1)


class ConfigError(ValueError):
    """Raised when a configuration file contains invalid values."""


@dataclass(frozen=True)
class City:
    code: str
    name: str
    name_ur: str
    province: str
    lat: float
    lon: float
    openaq_expected: bool = False


@dataclass(frozen=True)
class CityConfig:
    cities: tuple[City, ...]
    firms_bbox: tuple[float, float, float, float]  # west, south, east, north

    def by_code(self, code: str) -> City:
        for city in self.cities:
            if city.code == code:
                return city
        raise KeyError(f"Unknown city code: {code}")


def _validate_city(raw: dict, index: int) -> City:
    required = ("code", "name", "name_ur", "province", "lat", "lon")
    missing = [key for key in required if key not in raw]
    if missing:
        raise ConfigError(f"City #{index} is missing fields: {missing}")

    city = City(
        code=str(raw["code"]).upper(),
        name=str(raw["name"]),
        name_ur=str(raw["name_ur"]),
        province=str(raw["province"]),
        lat=float(raw["lat"]),
        lon=float(raw["lon"]),
        openaq_expected=bool(raw.get("openaq_expected", False)),
    )

    if len(city.code) != 3 or not city.code.isalpha():
        raise ConfigError(f"{city.name}: code must be 3 letters, got {city.code!r}")
    if city.province not in VALID_PROVINCES:
        raise ConfigError(f"{city.name}: unknown province {city.province!r}")
    lon_min, lat_min, lon_max, lat_max = PAKISTAN_BBOX
    if not (lat_min <= city.lat <= lat_max and lon_min <= city.lon <= lon_max):
        raise ConfigError(
            f"{city.name}: ({city.lat}, {city.lon}) is outside Pakistan "
            "- are latitude and longitude swapped?"
        )
    return city


def load_cities(path: Path | str = DEFAULT_CITIES_FILE) -> CityConfig:
    """Read and validate cities.yaml. Fails loudly on bad data (fail fast)."""
    with open(path, encoding="utf-8") as fh:
        raw = yaml.safe_load(fh)

    cities = tuple(_validate_city(c, i) for i, c in enumerate(raw.get("cities", [])))
    if not cities:
        raise ConfigError("No cities defined")

    codes = [c.code for c in cities]
    duplicates = {code for code in codes if codes.count(code) > 1}
    if duplicates:
        raise ConfigError(f"Duplicate city codes: {sorted(duplicates)}")

    bbox = tuple(float(v) for v in raw.get("firms_bbox", []))
    if len(bbox) != 4 or not (bbox[0] < bbox[2] and bbox[1] < bbox[3]):
        raise ConfigError("firms_bbox must be [west, south, east, north]")

    return CityConfig(cities=cities, firms_bbox=bbox)  # type: ignore[arg-type]


@dataclass(frozen=True)
class Settings:
    """Runtime settings read from environment variables."""

    firms_map_key: str | None
    openaq_api_key: str | None
    hf_token: str | None
    hf_dataset_repo: str | None
    storage_backend: str
    gcp_project_id: str | None
    data_dir: Path
    gcp_sa_keyfile: str | None = None  # path to a BigQuery service-account JSON key

    def require(self, name: str) -> str:
        """Return a setting, or explain clearly which key is missing."""
        value = getattr(self, name)
        if not value:
            raise ConfigError(
                f"Setting '{name}' is empty. Add {name.upper()} to your .env file "
                "(locally) or to the repository Secrets (GitHub Actions)."
            )
        return value


def get_settings() -> Settings:
    load_dotenv(PROJECT_ROOT / ".env")  # does nothing if .env is absent (e.g. CI)

    def env(name: str) -> str | None:
        value = os.getenv(name, "").strip()
        return value or None

    backend = (env("STORAGE_BACKEND") or "local").lower()
    if backend not in {"local", "hf", "gcs"}:
        raise ConfigError(f"STORAGE_BACKEND must be local, hf or gcs, got {backend!r}")

    return Settings(
        firms_map_key=env("FIRMS_MAP_KEY"),
        openaq_api_key=env("OPENAQ_API_KEY"),
        hf_token=env("HF_TOKEN"),
        hf_dataset_repo=env("HF_DATASET_REPO"),
        storage_backend=backend,
        gcp_project_id=env("GCP_PROJECT_ID"),
        data_dir=Path(env("AIRTRACE_DATA_DIR") or PROJECT_ROOT / "data"),
        gcp_sa_keyfile=env("GCP_SA_KEYFILE"),
    )
