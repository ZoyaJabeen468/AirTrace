"""NASA FIRMS collector: satellite-detected active fires (Chapter 1, Module 1 FE-3).

FIRMS exposes several satellite instruments. We collect all of them, because
each passes over at a different time of day and none sees every fire:

* VIIRS on NOAA-20 / NOAA-21 / Suomi-NPP: 375 m pixels, finds small crop fires
* MODIS on Terra/Aqua: 1 km pixels, older but has the longest history

"NRT" = Near Real-Time (available within about 3 hours of the satellite pass).
The FIRMS key is part of the URL, so the URL is never logged or saved;
only a redacted version is.
"""

from __future__ import annotations

from airtrace.ingestion.base import Context, RawFile

AREA_URL = "https://firms.modaps.eosdis.nasa.gov/api/area/csv/{key}/{source}/{bbox}/{days}"

NRT_SOURCES = ["VIIRS_NOAA20_NRT", "VIIRS_NOAA21_NRT", "VIIRS_SNPP_NRT", "MODIS_NRT"]


def collect_fires(ctx: Context, day_range: int = 2) -> list[RawFile]:
    if not 1 <= day_range <= 5:
        raise ValueError("FIRMS day_range must be between 1 and 5")
    key = ctx.settings.require("firms_map_key")
    bbox = ",".join(str(v) for v in ctx.cities.firms_bbox)

    files = []
    for source in NRT_SOURCES:
        url = AREA_URL.format(key=key, source=source, bbox=bbox, days=day_range)
        response = ctx.session.get(url, timeout=(10, 120))
        response.raise_for_status()
        text = response.text
        # FIRMS reports some errors as a 200 response with a plain-text message
        if not text.startswith("latitude"):
            raise RuntimeError(f"{source}: unexpected FIRMS response: {text[:120]!r}")
        rows = max(len(text.strip().splitlines()) - 1, 0)
        files.append(
            RawFile(
                name=source,
                ext="csv",
                data=response.content,  # stored byte-for-byte as received
                records=rows,
                meta={"bbox": bbox, "day_range": day_range},
            )
        )
    return files
