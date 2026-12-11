"""Tests for the configuration loader.

The real cities.yaml is tested too, so a typo in the city list breaks CI
before it can break the pipeline.
"""

import textwrap

import pytest

from airtrace.common.config import ConfigError, get_settings, load_cities


def write_yaml(tmp_path, body: str):
    path = tmp_path / "cities.yaml"
    path.write_text(textwrap.dedent(body), encoding="utf-8")
    return path


VALID_CITY = """
  - code: LHE
    name: Lahore
    name_ur: لاہور
    province: Punjab
    lat: 31.52
    lon: 74.36
"""


# ---------- the real project file ----------


def test_project_cities_file_is_valid():
    config = load_cities()
    assert len(config.cities) == 20


def test_project_covers_all_chapter1_regions():
    provinces = {c.province for c in load_cities().cities}
    assert {"ICT", "Punjab", "Sindh", "KP", "Balochistan"} <= provinces


def test_every_city_is_inside_firms_bbox():
    config = load_cities()
    west, south, east, north = config.firms_bbox
    for city in config.cities:
        assert west <= city.lon <= east and south <= city.lat <= north, city.name


def test_lookup_by_code():
    assert load_cities().by_code("LHE").name == "Lahore"


# ---------- validation rules ----------


def test_rejects_duplicate_codes(tmp_path):
    path = write_yaml(tmp_path, f"cities:{VALID_CITY}{VALID_CITY}firms_bbox: [60, 23, 78, 37]\n")
    with pytest.raises(ConfigError, match="Duplicate"):
        load_cities(path)


def test_rejects_swapped_coordinates(tmp_path):
    swapped = VALID_CITY.replace("lat: 31.52", "lat: 74.36").replace("lon: 74.36", "lon: 31.52")
    path = write_yaml(tmp_path, f"cities:{swapped}firms_bbox: [60, 23, 78, 37]\n")
    with pytest.raises(ConfigError, match="outside Pakistan"):
        load_cities(path)


def test_rejects_unknown_province(tmp_path):
    bad = VALID_CITY.replace("Punjab", "Narnia")
    path = write_yaml(tmp_path, f"cities:{bad}firms_bbox: [60, 23, 78, 37]\n")
    with pytest.raises(ConfigError, match="province"):
        load_cities(path)


def test_rejects_bad_bbox(tmp_path):
    path = write_yaml(tmp_path, f"cities:{VALID_CITY}firms_bbox: [78, 23, 60, 37]\n")
    with pytest.raises(ConfigError, match="firms_bbox"):
        load_cities(path)


# ---------- settings ----------


def test_missing_key_gives_helpful_error(monkeypatch):
    monkeypatch.setenv("FIRMS_MAP_KEY", "")
    with pytest.raises(ConfigError, match="FIRMS_MAP_KEY"):
        get_settings().require("firms_map_key")


def test_rejects_unknown_storage_backend(monkeypatch):
    monkeypatch.setenv("STORAGE_BACKEND", "dropbox")
    with pytest.raises(ConfigError, match="STORAGE_BACKEND"):
        get_settings()
