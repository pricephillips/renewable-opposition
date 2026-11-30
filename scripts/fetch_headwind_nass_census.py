"""County cropland and farm land value from the Census of Agriculture, for the Renewable Headwind Model.

Source: USDA National Agricultural Statistics Service, Quick Stats bulk file
for the economics sector, https://www.nass.usda.gov/datasets/ (the file named
qs.economics_<date>.txt.gz). No key: it holds the same rows as the Quick
Stats API. Public domain; cite "Source: USDA National Agricultural Statistics
Service, Census of Agriculture."

The file is about 560 MB compressed and is read as a stream, so nothing
large is kept. Only Census of Agriculture county rows with no domain split
are kept, for two items:
  AG LAND, CROPLAND - ACRES                                   cropland acres
  AG LAND, INCL BUILDINGS - ASSET VALUE, MEASURED IN $ / ACRE farm land and
                                                              buildings, dollars per acre

Writes data/reference/headwind_inputs/nass_census.csv, one row per county and
census year (2002, 2007, 2012, 2017, 2022): cropland acres, the cropland
share of the county's land area (land_sqmi in
data/reference/county_covariates.csv, 640 acres a square mile, capped at 1),
and the value per acre. A value NASS withholds, (D) or (Z), is left blank.

The census comes out about a year and a half after its reference year, so the
config reads it with lag_years 2. The next census (2027) is due in 2029; until
then a rerun gives the same file.

Guards before anything is written: the 2012, 2017 and 2022 censuses each have
at least 2,500 counties with cropland, and each year's median cropland share
lies between 0.02 and 0.6. A failure writes nothing.

Usage: python scripts/fetch_headwind_nass_census.py [--selftest | --dry-run | --file PATH]
"""
from __future__ import annotations

import csv
import gzip
import io
import re
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ROOT, read_csv, write_csv  # noqa: E402

INDEX_URL = "https://www.nass.usda.gov/datasets/index.php"
FILE_RE = re.compile(r"/sites/default/files/datasets/qs\.economics_\d{8}\.txt\.gz")
OUT_PATH = ROOT / "data" / "reference" / "headwind_inputs" / "nass_census.csv"
COVARIATES_PATH = ROOT / "data" / "reference" / "county_covariates.csv"
FIXTURE = ROOT / "tests" / "fixtures" / "headwind_inputs" / "nass_census_sample.txt"
CROPLAND = "AG LAND, CROPLAND - ACRES"
VALUE = "AG LAND, INCL BUILDINGS - ASSET VALUE, MEASURED IN $ / ACRE"
GUARD_YEARS, MIN_COUNTIES = (2012, 2017, 2022), 2500
FIELDS = ["county_fips", "year", "cropland_acres", "cropland_share", "land_value_per_acre"]
USER_AGENT = ("renewable-opposition-pipeline/0.1 "
              "(research; contact: github.com/pricephillips/renewable-opposition)")


def _num(v: str) -> float | None:
    try:
        return float(v.replace(",", "").strip())
    except ValueError:
        return None  # (D), (Z), (NA): withheld or not available


def parse(lines) -> dict[tuple[str, int], dict]:
    """(fips, year) -> {cropland_acres, land_value_per_acre} from the bulk file's lines."""
    reader = csv.reader(lines, delimiter="\t")
    head = next(reader)
    ix = {h: i for i, h in enumerate(head)}
    out: dict[tuple[str, int], dict] = {}
    for row in reader:
        if len(row) < len(head):
            continue
        short = row[ix["SHORT_DESC"]]
        if short not in (CROPLAND, VALUE) or row[ix["SOURCE_DESC"]] != "CENSUS" \
                or row[ix["AGG_LEVEL_DESC"]] != "COUNTY" or row[ix["DOMAIN_DESC"]] != "TOTAL":
            continue
        cc = row[ix["COUNTY_ANSI"]].strip()
        if not cc:
            continue  # "other (combined) counties"
        key = (row[ix["STATE_FIPS_CODE"]].zfill(2) + cc.zfill(3), int(row[ix["YEAR"]]))
        out.setdefault(key, {})["cropland_acres" if short == CROPLAND else "land_value_per_acre"] = \
            _num(row[ix["VALUE"]])
    return out


def rows_from(found: dict, land_sqmi: dict[str, float]) -> list[dict]:
    rows = []
    for (f, y), v in sorted(found.items()):
        acres, land = v.get("cropland_acres"), land_sqmi.get(f)
        share = min(acres / (land * 640), 1.0) if acres is not None and land else None
        rows.append({"county_fips": f, "year": y,
                     "cropland_acres": "" if acres is None else round(acres),
                     "cropland_share": "" if share is None else round(share, 4),
                     "land_value_per_acre": "" if v.get("land_value_per_acre") is None
                     else round(v["land_value_per_acre"])})
    return rows


def guard(rows: list[dict], years=GUARD_YEARS, min_counties: int = MIN_COUNTIES) -> list[str]:
    out = []
    for y in years:
        s = [float(r["cropland_share"]) for r in rows if r["year"] == y and r["cropland_share"] != ""]
        if len(s) < min_counties:
            out.append(f"{y}: {len(s)} counties with cropland, fewer than {min_counties}")
        elif not 0.02 <= statistics.median(s) <= 0.6:
            out.append(f"{y}: median cropland share {statistics.median(s)} out of range (layout changed?)")
    return out


def land_area() -> dict[str, float]:
    out = {}
    for c in read_csv(COVARIATES_PATH):
        try:
            out[c["county_fips"]] = float(c["land_sqmi"])
        except (KeyError, ValueError):
            pass
    return out


def _selftest() -> int:
    found = parse(io.StringIO(FIXTURE.read_text(encoding="utf-8")))
    assert set(found) == {("01001", 2017), ("01001", 2022), ("01003", 2022)}, found
    assert found[("01001", 2022)] == {"cropland_acres": 60000.0, "land_value_per_acre": 3500.0}, found
    assert found[("01003", 2022)]["land_value_per_acre"] is None, "a withheld (D) value is blank"
    rows = rows_from(found, {"01001": 600.0, "01003": 1600.0})
    assert rows[1]["cropland_share"] == round(60000 / (600 * 640), 4), rows[1]
    assert guard(rows, [2022], 2) == [] and guard(rows, [2022], 3), "the guard counts counties per year"
    print("fetch_headwind_nass_census selftest: ok")
    return 0


def main() -> int:
    if "--selftest" in sys.argv:
        return _selftest()
    if "--dry-run" in sys.argv:
        print(f"[dry-run] {INDEX_URL} -> qs.economics_<date>.txt.gz -> {OUT_PATH.relative_to(ROOT)}")
        return 0
    try:
        if "--file" in sys.argv:
            path = Path(sys.argv[sys.argv.index("--file") + 1])
            with gzip.open(path, "rt", encoding="latin-1", newline="") as f:
                found = parse(f)
        else:
            import requests
            page = requests.get(INDEX_URL, headers={"User-Agent": USER_AGENT}, timeout=60)
            page.raise_for_status()
            m = FILE_RE.search(page.text)
            if not m:
                raise ValueError("no qs.economics file named on the datasets page")
            with requests.get("https://www.nass.usda.gov" + m.group(0), headers={"User-Agent": USER_AGENT},
                              stream=True, timeout=600) as resp:
                resp.raise_for_status()
                resp.raw.decode_content = False
                with gzip.open(resp.raw, "rt", encoding="latin-1", newline="") as f:
                    found = parse(f)
    except Exception as exc:  # noqa: BLE001 - any download failure writes nothing
        print(f"Download failed, nothing written: {exc}", file=sys.stderr)
        return 1
    rows = rows_from(found, land_area())
    bad = guard(rows)
    if bad:
        print("Guard failed, nothing written:\n  " + "\n  ".join(bad), file=sys.stderr)
        return 1
    write_csv(OUT_PATH, rows, FIELDS)
    print(f"fetch_headwind_nass_census: {len(rows)} county-years -> {OUT_PATH.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
