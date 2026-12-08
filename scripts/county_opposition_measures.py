"""County measures of local opposition to solar, wind and storage, as of a
date (R4, R2).

The renewables counterpart of data-centers' county_history_measures.py
(Price, 2026-12-04 and 2026-12-08: track, sort and measure local
opposition, and keep adding forms of it that can be counted). The code is
this repository's own. The measures that mean the same thing keep
data-centers' column names, so either repository can read the other's file.
data-centers counts local news items; renewables counts its own sourced
records: contested projects, organizing actions, local restrictions and
named groups.

Every measure uses only records dated on or before the as-of date, so a
measure cut at 2022-12-31 never reads a later record. A record with no date
is not counted. The as-of dates are in config/opposition_tracking.json
(measures.as_of); "latest" is the newest record date in the inputs, so the
same inputs always give the same file.

Measures (as of date T), shared with data-centers
  conflict_items       contested projects dated in the county
  conflict_years       distinct calendar years with a contested project
  types_contested      distinct technologies among them
  energy_conflicts     the same as conflict_items (every renewables record is
                       an energy project); kept for the shared format
  strong_tactics       contested projects whose record reports a lawsuit, a
                       petition or referendum drive, or a protest or rally
                       (data-centers' strong tactics; a moratorium is counted
                       separately below, from the restriction records)
  named_groups         contested projects naming an opposition group with a
                       source
  years_since_conflict years from the latest contested project to T (20 when
                       none)
Measures of this repository's own
  lawsuits             contested projects with litigation on record
  petition_referendum  contested projects whose record reports a petition,
                       referendum or recall drive, or with a read
                       data/review/organizing_actions.csv row
  protest_rally        contested projects whose record reports a protest,
                       rally or march
  restrictions_enacted local restriction instruments enacted in the county
                       (county or municipal), dated
  moratoria_enacted    the moratoria among them
  groups_same_county, groups_same_company, groups_next_door,
  groups_other_development
                       groups in each tier of data/processed/
                       opposition_groups_county.csv known by T
  first_record         the earliest dated record of any kind in the county
Coverage
  examined             yes when the county is in data/review/examination_log.csv
                       (a county check was run), so a zero can be told apart
                       from a county nobody searched

Left empty for the shared format: heavy_use_conflicts (renewables records
hold no other kinds of development) and stopped_steps (a step toward an
outcome; outcome counts per county stay out of this file).

The file is descriptive. Nothing here enters the Renewable Headwind Score: a
measure is added only after it passes a registered test (docs/
county_opposition_measures.md). Nothing here claims a cause.

Output (rewritten on every build by build_seed_outputs.py):
  data/processed/county_opposition_measures.csv  one row per county and as-of date

Usage
  python scripts/county_opposition_measures.py              rebuild from the published files
  python scripts/county_opposition_measures.py --selftest
"""
from __future__ import annotations

import json
import re
import sys
from collections import defaultdict

import group_registry as gr
from common import PROCESSED_DIR, REVIEW_DIR, ROOT, read_csv, write_csv

OUT = PROCESSED_DIR / "county_opposition_measures.csv"
CONFIG = ROOT / "config" / "opposition_tracking.json"
ACTIONS = REVIEW_DIR / "organizing_actions.csv"
EXAMINED = REVIEW_DIR / "examination_log.csv"

SHARED = ["conflict_items", "conflict_years", "types_contested", "energy_conflicts", "heavy_use_conflicts",
          "strong_tactics", "named_groups", "stopped_steps", "years_since_conflict"]
OWN = ["lawsuits", "petition_referendum", "protest_rally", "restrictions_enacted", "moratoria_enacted",
       "groups_same_county", "groups_same_company", "groups_next_door", "groups_other_development",
       "first_record", "examined"]
FIELDS = ["fips", "state", "as_of"] + SHARED + OWN
TIER_COL = {"1": "groups_same_county", "2": "groups_same_company", "3": "groups_next_door",
            "4": "groups_other_development"}
PETITION = re.compile(r"\b(?:petition\w*|referend\w*|recall(?:ed)? (?:election|vote|petition)|ballot (?:measure|initiative))\b", re.I)
PROTEST = re.compile(r"\b(?:protest(?:s|ed|ers)?|rall(?:y|ies|ied)|march(?:ed)? (?:on|to|against))\b", re.I)
MORATORIUM = re.compile(r"moratori", re.I)
NONE_YEARS = 20


def _s(v) -> str:
    return "" if v is None else str(v).strip()


def _year(d: str) -> int:
    return int(d[:4]) if d[:4].isdigit() else 0


def as_of_dates(cfg: dict, latest: str) -> list[str]:
    out = []
    for d in (cfg.get("measures") or {}).get("as_of", []):
        d = latest if d in ("today", "latest") else d
        if d and d not in out:
            out.append(d)
    return out


def items(projects, actions) -> dict[str, list[dict]]:
    """fips -> dated contested project items with their tactics."""
    drives = {_s(a.get("source_record_id")) for a in actions
              if _s(a.get("access")) in gr.READ_ACCESS and _s(a.get("source_url"))}
    out = defaultdict(list)
    for p in projects:
        f = _s(p.get("county_fips"))
        date = gr.iso_date(p.get("event_date_text")) or gr.iso_date(p.get("resolution_date"))
        if not f or not date:
            continue
        text = " ".join(_s(p.get(c)) for c in ("description", "long_description", "opposition_type"))
        sued = _s(p.get("has_litigation")).lower() == "yes" or "litigation" in _s(p.get("opposition_type"))
        drive = bool(PETITION.search(text)) or _s(p.get("source_record_id")) in drives
        protest = bool(PROTEST.search(text))
        out[f].append({"date": date, "state": _s(p.get("state")).upper(),
                       "tech": {t.strip() for t in _s(p.get("technology")).split(";") if t.strip()},
                       "sued": sued, "drive": drive, "protest": protest,
                       "group": bool(gr.split(p.get("opposition_groups")) and gr.urls(p.get("group_sources")))})
    return out


def restrictions(rows) -> dict[str, list[dict]]:
    out = defaultdict(list)
    for r in rows:
        if _s(r.get("jurisdiction_type")).lower() == "state":
            continue
        f = _s(r.get("county_fips"))
        date = _s(r.get("date_enacted_iso")) or gr.iso_date(r.get("date_text"))
        if f and date:
            out[f].append({"date": date, "state": _s(r.get("state")).upper(),
                           "moratorium": bool(MORATORIUM.search(_s(r.get("restriction_type"))))})
    return out


def build(projects, restriction_rows, group_rows, actions, examined, as_of) -> list[dict]:
    proj = items(projects, actions)
    rest = restrictions(restriction_rows)
    groups = defaultdict(list)
    for g in group_rows:
        if _s(g.get("known_from")):
            groups[_s(g.get("fips"))].append(g)
    out = []
    for f in sorted(set(proj) | set(rest) | set(groups)):
        state = next((x["state"] for x in proj.get(f, []) + rest.get(f, []) if x["state"]), "")
        for t in as_of:
            ps = [x for x in proj.get(f, []) if x["date"] <= t]
            rs = [x for x in rest.get(f, []) if x["date"] <= t]
            gs = [g for g in groups.get(f, []) if _s(g["known_from"]) <= t]
            if not (ps or rs or gs):
                continue
            dates = [x["date"] for x in ps + rs] + [_s(g["known_from"]) for g in gs]
            last = max((x["date"] for x in ps), default="")
            row = {"fips": f, "state": state, "as_of": t,
                   "conflict_items": len(ps), "conflict_years": len({_year(x["date"]) for x in ps}),
                   "types_contested": len(set().union(*[x["tech"] for x in ps])) if ps else 0,
                   "energy_conflicts": len(ps), "heavy_use_conflicts": "",
                   "strong_tactics": sum(1 for x in ps if x["sued"] or x["drive"] or x["protest"]),
                   "named_groups": sum(1 for x in ps if x["group"]), "stopped_steps": "",
                   "years_since_conflict": (_year(t) - _year(last)) if last else NONE_YEARS,
                   "lawsuits": sum(1 for x in ps if x["sued"]),
                   "petition_referendum": sum(1 for x in ps if x["drive"]),
                   "protest_rally": sum(1 for x in ps if x["protest"]),
                   "restrictions_enacted": len(rs), "moratoria_enacted": sum(1 for x in rs if x["moratorium"]),
                   "first_record": min(dates), "examined": "yes" if f in examined else "no"}
            for tier, col in TIER_COL.items():
                row[col] = len({g["group_id"] for g in gs if _s(g.get("tier")) == tier})
            out.append(row)
    return out


def run(datasets: dict, write=True, group_rows=None) -> int:
    cfg = json.loads(CONFIG.read_text(encoding="utf-8")) if CONFIG.exists() else {}
    projects = datasets.get("contested_projects", [])
    rrows = datasets.get("restrictions", [])
    import opposition_groups  # its OUT_COUNTY, read when the build has just written it
    group_rows = read_csv(opposition_groups.OUT_COUNTY) if group_rows is None else group_rows
    examined = {_s(r.get("county_fips")) for r in read_csv(EXAMINED)}
    dates = [gr.iso_date(p.get("event_date_text")) for p in projects] + [_s(r.get("date_enacted_iso")) for r in rrows]
    latest = max((d for d in dates if d), default="")
    rows = build(projects, rrows, group_rows, read_csv(ACTIONS), examined, as_of_dates(cfg, latest))
    if write:
        write_csv(OUT, rows, FIELDS)
    return len({r["fips"] for r in rows})


def selftest() -> int:
    projects = [
        {"county_fips": "19113", "state": "IA", "event_date_text": "2021-04", "technology": "solar",
         "description": "Residents launched a petition against the rezoning.", "has_litigation": "no",
         "opposition_groups": "Save Linn", "group_sources": "https://g.example/1", "source_record_id": "R1"},
        {"county_fips": "19113", "state": "IA", "event_date_text": "2023", "technology": "wind;battery_storage",
         "description": "Neighbors held a rally at the courthouse.", "has_litigation": "yes"},
        {"county_fips": "19113", "state": "IA", "event_date_text": "", "technology": "wind", "description": "x"},
        {"county_fips": "19001", "state": "IA", "event_date_text": "2025-01", "technology": "solar",
         "description": "Opponents spoke.", "source_record_id": "R9"},
    ]
    restr = [{"county_fips": "19113", "state": "IA", "jurisdiction_type": "County", "date_enacted_iso": "2022-06-01",
              "restriction_type": "moratorium"},
             {"county_fips": "19113", "state": "IA", "jurisdiction_type": "State", "date_enacted_iso": "2020-01-01",
              "restriction_type": "ban"}]
    groups = [{"fips": "19113", "group_id": "g1", "tier": "1", "known_from": "2021-04"},
              {"fips": "19113", "group_id": "g2", "tier": "3", "known_from": "2024-01"}]
    actions = [{"source_record_id": "R9", "access": "opened", "source_url": "https://p.example/1"}]
    rows = build(projects, restr, groups, actions, {"19113"}, ["2022-12-31", "2025-12-31"])
    get = {(r["fips"], r["as_of"]): r for r in rows}
    a, b = get.get(("19113", "2022-12-31"), {}), get.get(("19113", "2025-12-31"), {})
    checks = [
        ("a cut reads no later record", a.get("conflict_items") == 1 and a.get("lawsuits") == 0),
        ("undated record not counted", b.get("conflict_items") == 2),
        ("petition from the record text", a.get("petition_referendum") == 1),
        ("rally and lawsuit", b.get("protest_rally") == 1 and b.get("lawsuits") == 1 and b.get("strong_tactics") == 2),
        ("technologies counted once", b.get("types_contested") == 3),
        ("state law not a local restriction", a.get("restrictions_enacted") == 1 and a.get("moratoria_enacted") == 1),
        ("groups by tier as of the cut", a.get("groups_same_county") == 1 and a.get("groups_next_door") == 0
         and b.get("groups_next_door") == 1),
        ("years since the latest", b.get("years_since_conflict") == 2),
        ("county with no record before the cut has no row", ("19001", "2022-12-31") not in get),
        ("organizing action row counts", get.get(("19001", "2025-12-31"), {}).get("petition_referendum") == 1),
        ("examined flag", a.get("examined") == "yes" and get[("19001", "2025-12-31")]["examined"] == "no"),
        ("no outcome column", not {"outcome", "blocked", "decided"} & set(FIELDS)),
    ]
    bad = [c for c, ok in checks if not ok]
    for c, ok in checks:
        print(("PASS " if ok else "FAIL ") + c)
    print(f"{len(checks) - len(bad)}/{len(checks)} passed")
    return 1 if bad else 0


def main(argv) -> int:
    if "--selftest" in argv:
        return selftest()
    ds = {"contested_projects": read_csv(PROCESSED_DIR / "contested_projects.csv"),
          "restrictions": read_csv(PROCESSED_DIR / "restrictions.csv")}
    n = run(ds)
    print(f"County opposition measures: {n} counties written to {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
