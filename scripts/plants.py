"""The published plants entity: solar, wind and storage plants from EIA-860M.

One row per plant and status in data/reference/facilities.csv
(scripts/fetch_facilities.py) whose source is EIA-860M: plants operating,
under construction, planned, or canceled or postponed, each with its place.
Retired plants are left out, and so are the USWTDB and USPVDB rows, which
describe the same plants again. build_seed_outputs.py calls build() and writes
data/processed/plants.csv, so the client portal can map a county's plants
beside its contested projects (Jared Dubnow asked for a renewables project map
like the data center one, 2026-11-20).

Every row is a U.S. government record (public domain), cited to the EIA-860M
release it came from. No row carries an outcome, a score or a cause.

    python scripts/plants.py --selftest
"""
from __future__ import annotations

import csv
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FACILITIES_PATH = ROOT / "data" / "reference" / "facilities.csv"
SOURCE_URL = "https://www.eia.gov/electricity/data/eia860m/"
SOURCE = "eia860m"
STATUSES = ("operating", "under_construction", "planned", "canceled_or_postponed")
OUT_FIELDS = [
    "id", "plant_id", "name", "operator", "state", "county", "county_fips", "technology", "status",
    "capacity_mw", "year", "latitude", "longitude", "release", "source_url",
]
FIPS_RE = re.compile(r"^\d{5}$")


def _coord(v: str, limit: float) -> str:
    try:
        x = float(v)
    except (TypeError, ValueError):
        return ""
    return v.strip() if abs(x) <= limit else ""


def build(rows: list[dict]) -> list[dict]:
    """The published rows, in id order. A row with no county or no place is
    left out: the map needs both."""
    out = []
    for r in rows:
        if r.get("source") != SOURCE or r.get("status") not in STATUSES:
            continue
        lat, lon = _coord(r.get("latitude", ""), 90), _coord(r.get("longitude", ""), 180)
        fips = (r.get("county_fips") or "").strip()
        if not lat or not lon or not FIPS_RE.match(fips):
            continue
        out.append({
            "id": r.get("facility_id", ""), "plant_id": r.get("eia_plant_id") or r.get("plant_id", ""),
            "name": r.get("name", ""), "operator": r.get("operator", ""), "state": r.get("state", ""),
            "county": r.get("county", ""), "county_fips": fips, "technology": r.get("technology", ""),
            "status": r["status"], "capacity_mw": r.get("capacity_mw", ""), "year": r.get("year", ""),
            "latitude": lat, "longitude": lon, "release": r.get("release", ""), "source_url": SOURCE_URL,
        })
    out.sort(key=lambda x: x["id"])
    return out


def load(path: Path = FACILITIES_PATH) -> list[dict]:
    if not path.exists():
        return []
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _selftest() -> int:
    base = {"source": "eia860m", "release": "EIA-860M August 2026", "name": "A", "operator": "B",
            "state": "KY", "county": "Nicholas", "technology": "solar", "capacity_mw": "45"}
    rows = [
        dict(base, facility_id="eia:2:planned", eia_plant_id="2", status="planned", county_fips="21181",
             latitude="38.3", longitude="-84.0"),
        dict(base, facility_id="eia:1:operating", eia_plant_id="1", status="operating", county_fips="21181",
             latitude="38.2", longitude="-84.1"),
        dict(base, facility_id="eia:3:retired", status="retired", county_fips="21181", latitude="38", longitude="-84"),
        dict(base, facility_id="uspvdb:9", source="uspvdb", status="operating", county_fips="21181",
             latitude="38", longitude="-84"),
        dict(base, facility_id="eia:4:planned", status="planned", county_fips="", latitude="38", longitude="-84"),
        dict(base, facility_id="eia:5:planned", status="planned", county_fips="21181", latitude="", longitude="-84"),
        dict(base, facility_id="eia:6:planned", status="planned", county_fips="21181", latitude="98", longitude="-84"),
    ]
    out = build(rows)
    assert [r["id"] for r in out] == ["eia:1:operating", "eia:2:planned"], out
    assert out[0]["plant_id"] == "1" and out[0]["source_url"] == SOURCE_URL
    assert list(out[0]) == OUT_FIELDS
    print("plants selftest: ok")
    return 0


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        sys.exit(_selftest())
    print(f"{len(build(load()))} plants")
