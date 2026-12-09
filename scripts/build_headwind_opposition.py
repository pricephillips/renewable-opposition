"""County local opposition by year, as Headwind Model plug-in inputs (R4).

The renewables counterpart of data-centers' local_opposition_layer.py (Price,
2026-12-03 there: "surely local opposition applies to the model"; here,
2026-12-08: "Keep building out the renewable model, use the dc one as a
template"). data-centers adds local opposition to its score as a separate
layer after its own registered test. This repository already has a standing
test for any new input: the promotion rule of the model program, stage three
(scripts/headwind_promotion.py). So the measures go in as plug-in inputs
(config/headwind_inputs.json). The monthly model inputs job then puts each
one through the rule (gain on three of four rolling years, calibration,
shuffled controls, stable signs). Nothing here enters the score unless a
measure passes the rule and a registration amendment adds it.

The measures are the ones data/processed/county_opposition_measures.csv
publishes, cut at the end of every calendar year, with the same counting
code (scripts/county_opposition_measures.py, items()):
  conflicts            contested projects dated in the county
  strong_tactics       those whose record reports a lawsuit, a petition or
                       referendum drive, or a protest or rally
  groups_same_county   named opposition groups in the county (tier 1 of
                       data/processed/opposition_groups_county.csv)
  groups_next_door     named groups in a bordering county (tier 3)
Each value counts only records dated in that year or before. A record with
no date is not counted. The plug-in loader reads the row for the year before
a county-year (lag_years 1), so nothing from the forecast year enters.

Rows. Every county in data/reference/county_covariates.csv gets a row at
BASE_YEAR with zeros (no record means none on file, not a missing value), and
then one row for each year in which one of its values changes. The loader
takes the latest row at or before the year it needs, so the file stays small.

Writes data/reference/headwind_inputs/county_opposition.csv. Run after the
build has written data/processed/ (it reads the published files only).

Usage: python scripts/build_headwind_opposition.py [--selftest]
"""
from __future__ import annotations

import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import county_opposition_measures as com  # noqa: E402
from common import PROCESSED_DIR, ROOT, read_csv, write_csv  # noqa: E402

COVARIATES_PATH = ROOT / "data" / "reference" / "county_covariates.csv"
GROUPS_PATH = PROCESSED_DIR / "opposition_groups_county.csv"
OUT_PATH = ROOT / "data" / "reference" / "headwind_inputs" / "county_opposition.csv"
MEASURES = ["conflicts", "strong_tactics", "groups_same_county", "groups_next_door"]
FIELDS = ["county_fips", "year", *MEASURES]
BASE_YEAR = 1990
GROUP_TIER = {"1": "groups_same_county", "3": "groups_next_door"}
MIN_COUNTIES_WITH_CONFLICT = 100


def _year(d: str) -> int | None:
    d = (d or "").strip()
    return int(d[:4]) if d[:4].isdigit() else None


def events(projects: list[dict], actions: list[dict], groups: list[dict]) -> dict[str, list[tuple[int, str]]]:
    """fips -> (year, measure) for every dated record that adds 1 to a measure."""
    out: dict[str, list[tuple[int, str]]] = defaultdict(list)
    for f, items in com.items(projects, actions).items():
        for it in items:
            y = _year(it["date"])
            if y is None:
                continue
            out[f].append((y, "conflicts"))
            if it["sued"] or it["drive"] or it["protest"]:
                out[f].append((y, "strong_tactics"))
    seen = set()
    for g in groups:
        col = GROUP_TIER.get((g.get("tier") or "").strip())
        f, gid, y = (g.get("fips") or "").strip(), (g.get("group_id") or "").strip(), _year(g.get("known_from"))
        if not col or not f or not gid or y is None or (f, gid, col) in seen:
            continue
        seen.add((f, gid, col))
        out[f].append((y, col))
    return out


def build(projects: list[dict], actions: list[dict], groups: list[dict], counties: list[str]) -> list[dict]:
    ev = events(projects, actions, groups)
    rows = []
    for f in sorted(set(counties) | set(ev)):
        rows.append({"county_fips": f, "year": BASE_YEAR, **{m: 0 for m in MEASURES}})
        by_year: dict[int, list[str]] = defaultdict(list)
        for y, m in ev.get(f, []):
            by_year[max(y, BASE_YEAR)].append(m)
        totals = {m: 0 for m in MEASURES}
        for y in sorted(by_year):
            for m in by_year[y]:
                totals[m] += 1
            if y == BASE_YEAR:
                rows[-1].update(totals)
            else:
                rows.append({"county_fips": f, "year": y, **totals})
    return rows


def guard(rows: list[dict], minimum: int = MIN_COUNTIES_WITH_CONFLICT) -> list[str]:
    n = len({r["county_fips"] for r in rows if int(r["conflicts"]) > 0})
    return [] if n >= minimum else [f"{n} counties with a dated contested project, fewer than {minimum}"]


def run() -> int:
    counties = [r["county_fips"] for r in read_csv(COVARIATES_PATH)]
    rows = build(read_csv(PROCESSED_DIR / "contested_projects.csv"), read_csv(com.ACTIONS),
                 read_csv(GROUPS_PATH), counties)
    bad = guard(rows)
    if bad:
        print("build_headwind_opposition: nothing written: " + "; ".join(bad))
        return 1
    write_csv(OUT_PATH, rows, FIELDS)
    print(f"County opposition inputs: {len({r['county_fips'] for r in rows})} counties, "
          f"{len(rows)} rows written to {OUT_PATH.relative_to(ROOT)}")
    return 0


def _selftest() -> int:
    projects = [
        {"county_fips": "19113", "state": "IA", "event_date_text": "2021-04", "technology": "solar",
         "description": "Residents launched a petition against the rezoning."},
        {"county_fips": "19113", "state": "IA", "event_date_text": "2023", "technology": "wind",
         "description": "A hearing.", "has_litigation": "no"},
        {"county_fips": "19113", "state": "IA", "event_date_text": "", "technology": "wind", "description": "x"},
        {"county_fips": "19001", "state": "IA", "event_date_text": "1985", "technology": "wind",
         "description": "Neighbors held a rally."},
    ]
    groups = [{"fips": "19113", "group_id": "g1", "tier": "1", "known_from": "2021-04"},
              {"fips": "19113", "group_id": "g1", "tier": "1", "known_from": "2021-04"},
              {"fips": "19113", "group_id": "g2", "tier": "3", "known_from": "2024-01"},
              {"fips": "19113", "group_id": "g3", "tier": "4", "known_from": "2024-01"}]
    rows = build(projects, [], groups, ["19113", "19001", "19003"])
    by = defaultdict(dict)
    for r in rows:
        by[r["county_fips"]][r["year"]] = r
    a = by["19113"]
    assert sorted(a) == [BASE_YEAR, 2021, 2023, 2024], a
    assert a[BASE_YEAR]["conflicts"] == 0
    assert (a[2021]["conflicts"], a[2021]["strong_tactics"], a[2021]["groups_same_county"]) == (1, 1, 1), \
        "a petition is a strong tactic, and a group listed twice counts once"
    assert (a[2023]["conflicts"], a[2023]["strong_tactics"]) == (2, 1), "values are cumulative"
    assert a[2024]["groups_next_door"] == 1 and a[2024]["conflicts"] == 2, "tier 4 groups are not counted"
    assert sorted(by["19001"]) == [BASE_YEAR] and by["19001"][BASE_YEAR]["conflicts"] == 1, \
        "a record before the base year is folded into the base row"
    assert by["19003"][BASE_YEAR] == {"county_fips": "19003", "year": BASE_YEAR, "conflicts": 0,
                                      "strong_tactics": 0, "groups_same_county": 0, "groups_next_door": 0}, \
        "a county with no record is 0, not missing"
    assert guard(rows, 2) == [] and guard(rows, 3), "the guard counts counties with a conflict"
    print("build_headwind_opposition selftest: ok")
    return 0


if __name__ == "__main__":
    sys.exit(_selftest() if "--selftest" in sys.argv[1:] else run())
