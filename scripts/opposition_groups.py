"""Opposition groups over time and by county tier (R5, R2).

The renewables counterpart of data-centers' opposition_groups.py
(docs/opposition_groups.md there; Price, 2026-12-03: track local opposition
groups, list them where relevant and measure them). The code is this
repository's own. The files share data-centers' column format, so either
repository can read the other's: data-centers lists renewables groups as its
"general development" tier, and these files list data center groups beside
renewables ones. docs/opposition_groups.md describes the files.

What a group is: a canonical entry of scripts/group_registry.py (the same
merge of spelling variants and the same generic labels left out), named on a
record with a source. Government bodies (a town board, a county commission)
decide; they are not opposition groups and are left out here.

Activity: one row per group and dated record, from three inputs:
  - published contested projects (opposition_groups with group_sources),
    industry "renewables";
  - data/review/group_candidates.csv rows whose group_source_url was opened
    or archived, placed and dated from the contested project they name;
  - data/reference/data_center_events.csv (sync_data_center_map.py), industry
    "data_center". A row whose jurisdiction says "statewide" has scope
    "statewide" and places no county.
Undated records add nothing, as in data-centers.

Tiers, for each county (fips):
  1  Same county       a renewables group named on a record in the county
  2  Same company      a renewables group named on a record about a project
                       whose developer (project_developers.py, from a read
                       source) has a dated project or queue request in the
                       county; known_from is the later of the group's first
                       record about that company and the company's first
                       dated project in the county (data-centers' rule)
  3  Next door         a renewables group named on a record in a bordering
                       county (geo.neighbors, across state lines)
  4  Other development a data center group named on a record in the county
                       or a bordering county
  A farther tier stays beside a closer one only if it was on record
  first, so a model can see the farther tier until the closer one appears.
  known_from is the date of the first record that put the group in that tier,
  with its source. It is the first record naming the group, never its
  founding date.

State file: renewables groups named on records in two or more counties of a
state, and data center groups with a statewide record.

Nothing here computes an outcome, a decided count or a success rate per
group. Listing a group says nothing about any project's outcome, and the
files describe who was on record where and when; they claim no cause.

Outputs (written by build_seed_outputs.py on every build):
  data/processed/opposition_group_activity.csv
  data/processed/opposition_groups.csv
  data/processed/opposition_groups_county.csv
  data/processed/opposition_groups_state.csv
  data/processed/opposition_groups_summary.json

Usage
  python scripts/opposition_groups.py              rebuild from the published files
  python scripts/opposition_groups.py --selftest
"""
from __future__ import annotations

import json
import re
import sys
from collections import defaultdict

import group_registry as gr
from common import PROCESSED_DIR, read_csv, write_csv

OUT_ACTIVITY = PROCESSED_DIR / "opposition_group_activity.csv"
OUT_GROUPS = PROCESSED_DIR / "opposition_groups.csv"
OUT_COUNTY = PROCESSED_DIR / "opposition_groups_county.csv"
OUT_STATE = PROCESSED_DIR / "opposition_groups_state.csv"
OUT_SUMMARY = PROCESSED_DIR / "opposition_groups_summary.json"

# data-centers' column format (opposition_groups.py GROUP_COLS, COUNTY_COLS,
# STATE_COLS, ACT_COLS), then this repository's own columns at the end.
# Petition counts and links are not recorded for renewables yet; their
# columns stay empty so the format matches.
GROUP_COLS = ["group_id", "group_name", "group_type", "first_recorded", "last_recorded",
              "n_records", "n_counties", "n_states", "max_petition_signatures", "signatures_date",
              "signatures_source", "facebook", "website", "instagram", "petition_url", "industries"]
COUNTY_COLS = ["fips", "group_id", "group_name", "tier", "tier_label", "basis", "matched_on",
               "known_from", "known_from_source", "industry"]
STATE_COLS = ["state", "group_id", "group_name", "n_counties_in_state", "statewide_records",
              "known_from", "known_from_source"]
ACT_COLS = ["group_id", "group_name", "group_type", "date", "state", "fips", "scope", "company",
            "project", "source_url", "petition_signatures", "facebook", "website", "instagram",
            "petition_url", "industry", "technology", "record"]

TIER_LABEL = {1: "Same county", 2: "Same company", 3: "Next door", 4: "Other development"}
RENEWABLES, DATA_CENTER = "renewables", "data_center"

GOVERNMENT = re.compile(
    r"\b(board of (?:supervisors|commissioners|selectmen|trustees|zoning appeals|education)|"
    r"(?:town|township|village|city|county|borough|parish) (?:board|council|commission|commissioners|"
    r"officials|government|supervisors)|planning (?:board|commission)|zoning board|school board|"
    r"fiscal court|commissioners court|select board|legislature|attorney general|"
    r"department of|public (?:service|utilities|utility) commission)\b", re.I)


def _s(v) -> str:
    return "" if v is None else str(v).strip()


def is_group(name: str) -> bool:
    return bool(name) and not gr.is_generic(name) and not GOVERNMENT.search(name)


# ---------------------------------------------------------------- activity

def build_activity(projects, candidates, dc_events, canonical=None):
    """One row per (group, dated record). canonical: group_registry key ->
    published canonical name (the registry's choice of spelling)."""
    canonical = canonical or {}
    out, seen = [], set()

    def add(name, date, state, fips, scope, project, url, industry, technology, record, company=""):
        if not is_group(name) or not date or not url:
            return
        k = gr.key(name)
        row_key = (k, record)
        if row_key in seen:
            return
        seen.add(row_key)
        out.append({"group_id": gr.canonical_id(k), "group_name": canonical.get(k, name),
                    "group_type": "", "date": date, "state": state, "fips": fips, "scope": scope,
                    "company": company, "project": project, "source_url": url,
                    "petition_signatures": "", "facebook": "", "website": "", "instagram": "",
                    "petition_url": "", "industry": industry, "technology": technology,
                    "record": record})

    by_record = {}
    for r in projects:
        rid = _s(r.get("id"))
        date = gr.iso_date(r.get("resolution_date")) or gr.iso_date(r.get("event_date_text"))
        info = {"date": date, "state": _s(r.get("state")).upper(), "fips": _s(r.get("county_fips")),
                "project": _s(r.get("project_name")), "technology": _s(r.get("technology")), "record": rid,
                "company": _s(r.get("developer"))}
        for k in (_s(r.get("source_record_id")), rid):
            if k:
                by_record[k] = info
        urls = gr.urls(r.get("group_sources"))
        for g in gr.split(r.get("opposition_groups")):
            add(g, date, info["state"], info["fips"], "local", info["project"], urls[0] if urls else "",
                RENEWABLES, info["technology"], rid, info["company"])
    for r in candidates:
        if _s(r.get("access")) not in gr.READ_ACCESS:
            continue
        sid = _s(r.get("source_record_id"))
        info = by_record.get(sid) or by_record.get(f"sabin:{sid}")
        if not info:
            continue
        add(_s(r.get("group_name")), info["date"], info["state"], info["fips"], "local", info["project"],
            _s(r.get("group_source_url")), RENEWABLES, info["technology"], info["record"], info["company"])
    for r in dc_events:
        statewide = "statewide" in _s(r.get("jurisdiction")).lower()
        urls = gr.urls(r.get("source_urls"))
        for g in gr.split(r.get("opposition_groups")):
            add(g, gr.iso_date(r.get("date")), _s(r.get("state")).upper(),
                "" if statewide else _s(r.get("county_fips")), "statewide" if statewide else "local",
                _s(r.get("jurisdiction")), urls[0] if urls else "", DATA_CENTER, "",
                f"data-center-map: {_s(r.get('dc_row_ref'))}")
    out.sort(key=lambda a: (a["group_id"], a["date"], a["record"]))
    return out


def _first(rows):
    return min(rows, key=lambda a: (a["date"], a["source_url"]))


def group_facts(acts):
    by = defaultdict(list)
    for a in acts:
        by[a["group_id"]].append(a)
    facts = {}
    for g, rows in by.items():
        rows.sort(key=lambda a: a["date"])
        facts[g] = {"group_name": rows[0]["group_name"], "group_type": "",
                    "first_recorded": rows[0]["date"], "last_recorded": rows[-1]["date"],
                    "n_records": len({a["record"] for a in rows}),
                    "n_counties": len({a["fips"] for a in rows if a["fips"]}),
                    "n_states": len({a["state"] for a in rows if a["state"]}),
                    "max_petition_signatures": "", "signatures_date": "", "signatures_source": "",
                    "facebook": "", "website": "", "instagram": "", "petition_url": "",
                    "industries": ";".join(sorted({a["industry"] for a in rows}))}
    return by, facts


# ---------------------------------------------------------------- tiers

def build_tiers(acts, neighbors, county_name=None, presence=None, dev_key=None):
    """neighbors: fips -> iterable of bordering fips. presence: developer
    key -> [{"fips", "date", "source", "project"}] (project_developers.presence);
    dev_key: the same key function, for the company names on activity rows."""
    presence = presence or {}
    dev_key = dev_key or (lambda n: n.strip().lower())
    by, facts = group_facts(acts)
    county_name = county_name or (lambda f: f)
    rows = {}

    def put(fips, g, tier, basis, a, matched_on=""):
        key = (fips, g, tier)
        if key in rows and rows[key]["known_from"] <= a["date"]:
            return
        rows[key] = {"fips": fips, "group_id": g, "tier": tier, "tier_label": TIER_LABEL[tier],
                     "basis": basis, "matched_on": matched_on, "known_from": a["date"],
                     "known_from_source": a["source_url"], "industry": a["industry"]}

    for g, ga in by.items():
        per = defaultdict(list)
        for a in ga:
            if a["fips"] and a["scope"] == "local":
                per[(a["industry"], a["fips"])].append(a)
        for (industry, f), fa in per.items():
            first = _first(fa)
            projects = sorted({x["project"] for x in fa if x["project"]})
            if industry == RENEWABLES:
                put(f, g, 1, "; ".join(projects[:3]) or "county records", first)
                for nb in neighbors(f):
                    put(nb, g, 3, county_name(f), first)
            else:
                put(f, g, 4, "data center records in this county", first)
                for nb in neighbors(f):
                    put(nb, g, 4, f"data center records in {county_name(f)}", first)
        # Tier 2: the same company's projects elsewhere.
        about = defaultdict(list)
        for a in ga:
            if a["industry"] == RENEWABLES:
                for name in (x.strip() for x in a.get("company", "").split(";")):
                    if name:
                        about[(dev_key(name), name)].append(a)
        for (k, name), ka in about.items():
            gfirst = _first(ka)
            per_county = defaultdict(list)
            for p in presence.get(k, []):
                per_county[p["fips"]].append(p)
            for f, ps in per_county.items():
                cfirst = min(ps, key=lambda p: (p["date"], p["source"]))
                later = gfirst if gfirst["date"] >= cfirst["date"] else {
                    "date": cfirst["date"], "source_url": cfirst["source"], "industry": RENEWABLES}
                put(f, g, 2, f"{name}: {cfirst['project']}"[:200], later, matched_on=name)

    out = []
    for (f, g, t), r in sorted(rows.items()):
        closer = [rows[(f, g, u)] for u in (1, 2, 3) if u < t and (f, g, u) in rows]
        if any(c["known_from"] <= r["known_from"] for c in closer):
            continue
        out.append({**r, "group_name": facts[g]["group_name"]})
    return out, facts


def build_state(acts, facts, min_counties=2):
    per = defaultdict(list)
    for a in acts:
        if a["state"]:
            per[(a["state"], a["group_id"])].append(a)
    out = []
    for (st, g), ga in sorted(per.items()):
        counties = {a["fips"] for a in ga if a["fips"] and a["industry"] == RENEWABLES}
        statewide = [a for a in ga if a["scope"] == "statewide"]
        if len(counties) < min_counties and not statewide:
            continue
        first = _first(ga)
        out.append({"state": st, "group_id": g, "group_name": facts[g]["group_name"],
                    "n_counties_in_state": len({a["fips"] for a in ga if a["fips"]}),
                    "statewide_records": len(statewide), "known_from": first["date"],
                    "known_from_source": first["source_url"]})
    return out


def summary(acts, county, state, facts):
    def n_groups(industry):
        return sum(1 for f in facts.values() if industry in f["industries"].split(";"))
    tiers = {}
    for t, label in TIER_LABEL.items():
        rs = [r for r in county if r["tier"] == t]
        tiers[str(t)] = {"label": label, "rows": len(rs), "counties": len({r["fips"] for r in rs})}
    return {"groups": len(facts), "renewables_groups": n_groups(RENEWABLES),
            "data_center_groups": n_groups(DATA_CENTER), "activity_rows": len(acts),
            "tiers": tiers, "state_rows": len(state),
            "states": len({r["state"] for r in state}),
            "developers_named": len({a["company"] for a in acts if a.get("company")})}


def run(projects, candidates=None, dc_events=None, write=True, presence=None):
    """Build and write every output. projects: the published contested
    projects after group_registry.hold_unsourced."""
    import geo
    candidates = read_csv(gr.CANDIDATES_PATH) if candidates is None else candidates
    dc_events = read_csv(gr.DC_EVENTS_PATH) if dc_events is None else dc_events
    canonical = {gr.key(r["canonical_name"]): r["canonical_name"]
                 for r in (read_csv(gr.REGISTRY_PATH) if gr.REGISTRY_PATH.exists() else [])}
    acts = build_activity(projects, candidates, dc_events, canonical)
    import project_developers as pdv
    alias = pdv.aliases()
    pres = presence if presence is not None else pdv.presence(projects, alias=alias)

    def cname(f):
        try:
            return geo.name(f) or f
        except Exception:  # noqa: BLE001 (an unknown FIPS keeps its code)
            return f

    def nbrs(f):
        try:
            return geo.neighbors(f) if geo.known(f) else []
        except Exception:  # noqa: BLE001
            return []

    county, facts = build_tiers(acts, nbrs, cname, pres, lambda n: pdv.dev_key(n, alias))
    state = build_state(acts, facts)
    summ = summary(acts, county, state, facts)
    if write:
        write_csv(OUT_ACTIVITY, acts, ACT_COLS)
        write_csv(OUT_GROUPS, sorted(({"group_id": g, **f} for g, f in facts.items()),
                                     key=lambda r: (r["group_name"].lower(), r["group_id"])), GROUP_COLS)
        write_csv(OUT_COUNTY, county, COUNTY_COLS)
        write_csv(OUT_STATE, state, STATE_COLS)
        OUT_SUMMARY.write_text(json.dumps(summ, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return summ


# ---------------------------------------------------------------- selftest

def selftest() -> int:
    projects = [
        {"id": "p1", "source_record_id": "REC-1", "state": "KY", "county_fips": "21181", "project_name": "Alpha Solar",
         "technology": "solar", "event_date_text": "March 2024", "opposition_groups": "Save Our Farms; Nicholas County Fiscal Court",
         "group_sources": "https://news.example/a", "developer": "Acme Wind"},
        {"id": "p2", "source_record_id": "REC-2", "state": "KY", "county_fips": "21017", "project_name": "Beta Solar",
         "technology": "solar", "event_date_text": "2025-06-01", "opposition_groups": "Save Our Farms",
         "group_sources": "https://news.example/b"},
        {"id": "p3", "source_record_id": "REC-3", "state": "KY", "county_fips": "21069", "project_name": "Undated",
         "technology": "wind", "event_date_text": "", "opposition_groups": "Quiet Ridge", "group_sources": "https://x/c"},
        {"id": "p4", "source_record_id": "REC-4", "state": "KY", "county_fips": "21069", "project_name": "No source",
         "technology": "wind", "event_date_text": "2023", "opposition_groups": "Hidden Group", "group_sources": ""},
    ]
    candidates = [{"source_record_id": "REC-2", "group_name": "Bourbon Neighbors United",
                   "group_source_url": "https://news.example/d", "access": "opened"},
                  {"source_record_id": "REC-2", "group_name": "Unread Group",
                   "group_source_url": "https://news.example/e", "access": ""}]
    dc = [{"state": "KY", "county_fips": "21017", "jurisdiction": "Bourbon County", "date": "2023-01-05",
           "opposition_groups": "Save Our Farms; Stop The Data Center", "source_urls": "https://dc.example/1",
           "dc_row_ref": "row 1"},
          {"state": "KY", "county_fips": "21111", "jurisdiction": "Kentucky (statewide)", "date": "2026-02-01",
           "opposition_groups": "Kentucky Resources Council", "source_urls": "https://dc.example/2",
           "dc_row_ref": "row 2"}]
    acts = build_activity(projects, candidates, dc)
    names = {a["group_name"] for a in acts}
    checks = []
    checks.append(("government body left out", "Nicholas County Fiscal Court" not in names))
    checks.append(("undated record adds nothing", "Quiet Ridge" not in names))
    checks.append(("unsourced record adds nothing", "Hidden Group" not in names))
    checks.append(("candidate read from its project", any(a["group_name"] == "Bourbon Neighbors United"
                                                         and a["fips"] == "21017" for a in acts)))
    checks.append(("unread candidate left out", "Unread Group" not in names))
    checks.append(("month date kept", any(a["date"] == "2024-03" for a in acts)))
    nb = {"21181": ["21017"], "21017": ["21181", "21097"], "21111": []}
    pres = {"acme wind": [{"fips": "21500", "date": "2020-01", "source": "https://q.example/1", "project": "Q1"},
                          {"fips": "21600", "date": "2025-01", "source": "https://q.example/2", "project": "Q2"}]}
    county, facts = build_tiers(acts, lambda f: nb.get(f, []), presence=pres)
    get = {(r["fips"], r["group_name"], r["tier"]): r for r in county}
    sof = "Save Our Farms"
    checks.append(("tier 1 in its own county", (("21181", sof, 1) in get) and get[("21181", sof, 1)]["known_from"] == "2024-03"))
    checks.append(("tier 3 next door", ("21097", sof, 3) in get))
    # In 21017 the group was on record first as a data center group (2023),
    # then locally on renewables (2025): both rows stay.
    checks.append(("farther tier kept when it came first", ("21017", sof, 4) in get and ("21017", sof, 1) in get))
    # In 21017 tier 3 (from 21181, 2024-03) came before tier 1 (2025-06), so it stays too.
    checks.append(("next door kept when first", ("21017", sof, 3) in get))
    checks.append(("data center group is tier 4", ("21181", "Stop The Data Center", 4) in get))
    checks.append(("statewide record places no county", not any(r["group_name"] == "Kentucky Resources Council"
                                                              for r in county)))
    checks.append(("activity names the company", any(a["company"] == "Acme Wind" for a in acts)))
    checks.append(("tier 2 dated by the group when the company came first",
                   get.get(("21500", sof, 2), {}).get("known_from") == "2024-03"))
    checks.append(("tier 2 dated by the company when it came later",
                   get.get(("21600", sof, 2), {}).get("known_from") == "2025-01"
                   and get[("21600", sof, 2)]["known_from_source"] == "https://q.example/2"))
    checks.append(("tier 2 names the company", get.get(("21500", sof, 2), {}).get("matched_on") == "Acme Wind"))
    state = build_state(acts, facts)
    checks.append(("state file: two counties", any(r["group_name"] == sof and r["state"] == "KY" for r in state)))
    checks.append(("state file: statewide record", any(r["group_name"] == "Kentucky Resources Council" for r in state)))
    checks.append(("no outcome column", not any(c in GROUP_COLS + COUNTY_COLS + STATE_COLS + ACT_COLS
                                                for c in ("outcome", "decided", "blocked_share", "success_rate"))))
    checks.append(("industries recorded", facts[next(g for g, f in facts.items() if f["group_name"] == sof)]["industries"]
                   == "data_center;renewables"))
    bad = [n for n, ok in checks if not ok]
    for n, ok in checks:
        print(("PASS " if ok else "FAIL ") + n)
    print(f"{len(checks) - len(bad)}/{len(checks)} passed")
    return 1 if bad else 0


def main(argv: list[str]) -> int:
    if "--selftest" in argv:
        return selftest()
    projects = read_csv(PROCESSED_DIR / "contested_projects.csv")
    s = run(projects)
    print(f"Opposition groups: {s['groups']} groups ({s['renewables_groups']} renewables, "
          f"{s['data_center_groups']} data center), {s['activity_rows']} dated activity rows; "
          + ", ".join(f"tier {t}: {v['rows']} rows in {v['counties']} counties" for t, v in s["tiers"].items()))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
