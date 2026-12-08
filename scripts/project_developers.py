"""Developers of contested projects, from read sources (R3; tier 2 of the
opposition group tiers).

data-centers names the company behind each data center record, so its group
tracker can list a group that opposed the same company elsewhere (tier 2).
Renewables records did not name the developer. This module reads the
developer from a hand-drafted review file, one row per project and developer:

  data/review/project_developers.csv
    source_record_id  the contested project (its source_record_id or id)
    project_name, state
    developer         the company the source names as the project's developer
                      (the parent company when the source names it; a
                      project LLC alone is kept as written)
    excerpt           the source's words that name it
    source_url        the source that was read
    access            opened or archived (anything else is not used)
    archived_url, drafted_by, note

A row counts only when its source was read (access opened or archived), the
evidence standard for opposition activity. The drafting agent and a blind
reviewer both read the source before the record-editor writes the row
(docs/VERIFICATION_ROUTINE.md).

Names. dev_key() drops case, punctuation and a company suffix (LLC, Inc.,
Corp., L.P., Ltd., Co., Holdings), so "EDF Renewables Development, Inc." and
"EDF Renewables Development" are one company. config/opposition_tracking.json
developer_aliases then maps known forms of one company to one name.

Where a developer has other projects. Besides contested projects, the LBNL
Queued Up interconnection queue (data/reference/queue_projects.csv, CC BY
4.0) names a developer on many requests, with a county and a request date.
presence() lists, for each developer named on a contested project, the
counties where it has a dated project or request, with the date and source.
Only developers named on a read source are looked up; the queue never adds a
developer on its own. A queue request counts for a developer when its name
key is the same, or when both share a brand: the key with trailing business
words (energy, solar, wind, storage, development, renewables, clean, power,
projects, holdings and the like) dropped, three letters or more. So "RWE Solar
Development, LLC" in the queue counts for "RWE" named in a news article,
while a project LLC such as "Hecate Energy Albany 1 LLC" does not.

Nothing here computes an outcome for a developer or claims a cause.
"""
from __future__ import annotations

import json
import re
import sys
from collections import defaultdict

from common import ROOT, REVIEW_DIR, read_csv

PATH = REVIEW_DIR / "project_developers.csv"
QUEUE_PATH = ROOT / "data" / "reference" / "queue_projects.csv"
QUEUE_SOURCE = "https://emp.lbl.gov/queues"
CONFIG = ROOT / "config" / "opposition_tracking.json"
FIELDS = ["source_record_id", "project_name", "state", "developer", "excerpt", "source_url", "access",
          "archived_url", "drafted_by", "note"]
READ_ACCESS = ("opened", "archived")

_SUFFIX = re.compile(r"(?:\s+(?:llc|l l c|inc|incorporated|corp|corporation|co|company|lp|l p|ltd|limited|"
                     r"holdings|holdco))+$")


def _s(v) -> str:
    return "" if v is None else str(v).strip()


def aliases(cfg: dict | None = None) -> dict:
    if cfg is None:
        cfg = json.loads(CONFIG.read_text(encoding="utf-8")) if CONFIG.exists() else {}
    return {k: v for k, v in (cfg.get("developer_aliases") or {}).items()}


def dev_key(name: str, alias: dict | None = None) -> str:
    k = re.sub(r"[^\w\s]", " ", _s(name).lower()).replace("_", " ")
    k = " ".join(k.split())
    k = _SUFFIX.sub("", k).strip()
    if alias and k in alias:
        k = dev_key(alias[k])
    return k


def display(name: str, alias: dict | None = None) -> str:
    k = re.sub(r"[^\w\s]", " ", _s(name).lower()).replace("_", " ")
    k = _SUFFIX.sub("", " ".join(k.split())).strip()
    if alias and k in alias:
        return alias[k]
    return re.sub(r",?\s+(?:LLC|Inc\.?|Corp\.?|L\.?P\.?|Ltd\.?)$", "", _s(name)).strip()


# Words that name a line of business, not the company. brand() drops them
# from the end of a key, so "rwe solar development" and "rwe" share a brand.
GENERIC_TAIL = {"energy", "solar", "wind", "storage", "development", "developments", "dev", "renewables",
                "renewable", "clean", "power", "projects", "project", "holdings", "usa", "us", "north",
                "america", "americas", "onshore", "grid", "r", "e", "resources", "group", "global"}


def brand(key: str) -> str:
    """The company part of a developer key: generic trailing words dropped.
    '' when what is left is shorter than three letters."""
    words = key.split()
    while words and words[-1] in GENERIC_TAIL:
        words.pop()
    b = " ".join(words)
    return b if len(b.replace(" ", "")) >= 3 else ""


def by_record(rows=None, alias=None) -> dict[str, list[dict]]:
    """source_record_id -> [{"key", "name", "url"}] from read rows."""
    rows = read_csv(PATH) if rows is None else rows
    alias = aliases() if alias is None else alias
    out: dict[str, list[dict]] = defaultdict(list)
    for r in rows:
        url = _s(r.get("source_url"))
        if _s(r.get("access")) not in READ_ACCESS or not url.startswith("http") or not _s(r.get("developer")):
            continue
        k = dev_key(r["developer"], alias)
        if k and all(d["key"] != k for d in out[_s(r.get("source_record_id"))]):
            out[_s(r.get("source_record_id"))].append({"key": k, "name": display(r["developer"], alias),
                                                       "url": url})
    return dict(out)


def stamp(projects, rows=None, alias=None) -> int:
    """Add developer and developer_sources (semicolon lists) to published
    contested projects. Returns the number of projects with a developer."""
    devs = by_record(rows, alias)
    n = 0
    for p in projects:
        found = devs.get(_s(p.get("source_record_id"))) or devs.get(_s(p.get("id"))) or []
        p["developer"] = "; ".join(d["name"] for d in found)
        p["developer_sources"] = "; ".join(dict.fromkeys(d["url"] for d in found))
        n += bool(found)
    return n


def presence(projects, queue=None, alias=None, iso_date=None) -> dict[str, list[dict]]:
    """developer key -> [{"fips", "date", "source", "project"}]: each county
    where the developer has a dated contested project or queue request.
    projects must already carry developer (stamp())."""
    alias = aliases() if alias is None else alias
    if iso_date is None:
        from group_registry import iso_date
    known = {}
    out: dict[str, list[dict]] = defaultdict(list)
    for p in projects:
        names = [x.strip() for x in _s(p.get("developer")).split(";") if x.strip()]
        srcs = [x.strip() for x in _s(p.get("developer_sources")).split(";") if x.strip()]
        date = iso_date(p.get("resolution_date")) or iso_date(p.get("event_date_text"))
        for name in names:
            k = dev_key(name, alias)
            known[k] = name
            if _s(p.get("county_fips")) and date:
                out[k].append({"fips": _s(p["county_fips"]), "date": date, "source": srcs[0] if srcs else "",
                               "project": _s(p.get("project_name"))})
    queue = read_csv(QUEUE_PATH) if queue is None else queue
    brands = {}
    for k in known:
        if brand(k):
            brands.setdefault(brand(k), []).append(k)
    for q in queue:
        qk = dev_key(q.get("developer"), alias)
        for k in ([qk] if qk in known else brands.get(brand(qk), []) if brand(qk) else []):
            if not (_s(q.get("county_fips")) and _s(q.get("request_date"))):
                continue
            out[k].append({"fips": _s(q["county_fips"]), "date": _s(q["request_date"])[:10],
                           "source": QUEUE_SOURCE,
                           "project": _s(q.get("project_name")) or f"queue request {_s(q.get('queue_project_id'))}"})
    return dict(out)


def selftest() -> int:
    alias = {"edf renewables development": "EDF Renewables"}
    rows = [{"source_record_id": "REC-1", "developer": "EDF Renewables Development, Inc.",
             "source_url": "https://news.example/a", "access": "opened"},
            {"source_record_id": "REC-2", "developer": "Unread Power LLC", "source_url": "https://x/b", "access": ""},
            {"source_record_id": "REC-3", "developer": "EDF Renewables", "source_url": "https://x/c",
             "access": "archived"}]
    projects = [{"id": "p1", "source_record_id": "REC-1", "county_fips": "36001", "event_date_text": "2021-05",
                 "project_name": "A"},
                {"id": "p2", "source_record_id": "REC-2", "county_fips": "36003", "event_date_text": "2022"},
                {"id": "p3", "source_record_id": "REC-3", "county_fips": "", "event_date_text": "2023"}]
    n = stamp(projects, rows, alias)
    queue = [{"developer": "EDF Renewables Development, Inc.", "county_fips": "36005", "request_date": "2019-02-01",
              "queue_project_id": "q1"},
             {"developer": "Someone Else LLC", "county_fips": "36007", "request_date": "2019-02-01"},
             {"developer": "EDF Renewable Energy", "county_fips": "36009", "request_date": "2018-01-01"},
             {"developer": "EDF Solar Albany 1 LLC", "county_fips": "36011", "request_date": "2018-01-01"}]
    pres = presence(projects, queue, alias)
    checks = [
        ("suffix and alias give one company", dev_key("EDF Renewables Development, Inc.", alias) == dev_key("EDF Renewables", alias)),
        ("unread row not used", projects[1]["developer"] == ""),
        ("display name from alias", projects[0]["developer"] == "EDF Renewables"),
        ("two projects stamped", n == 2),
        ("queue request adds a county", {x["fips"] for x in pres[dev_key("EDF Renewables", alias)]} >= {"36001", "36005"}),
        ("same brand counts", "36009" in {x["fips"] for x in pres[dev_key("EDF Renewables", alias)]}),
        ("project LLC with its own name does not", "36011" not in {x["fips"] for x in pres[dev_key("EDF Renewables", alias)]}),
        ("brand drops business words", brand("rwe solar development") == "rwe" and brand("baywa r e wind") == "baywa"),
        ("queue never adds a developer on its own", dev_key("Someone Else LLC") not in pres),
    ]
    bad = [c for c, ok in checks if not ok]
    for c, ok in checks:
        print(("PASS " if ok else "FAIL ") + c)
    print(f"{len(checks) - len(bad)}/{len(checks)} passed")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(selftest() if "--selftest" in sys.argv else 0)
