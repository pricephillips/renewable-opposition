"""How many people take part in local opposition, as sourced counts (R1, R4).

The renewables counterpart of data-centers' opposition_intensity.py
(registered there 2026-12-08; Price here on 2026-12-08: "keep incorporating
new forms of opposition that can be quantified and measured"). The code is
this repository's own. The kinds and the output columns follow data-centers,
so either repository can read the other's file.

The published records already report the size of opposition in their own
text: hearing turnout, rally size, speakers, written comments, petition
signatures and group members. This module reads those counts and writes one
row per count, with the phrase quoted word for word and the record's source.
It adds no fact: a count is only what the record's text says, and the text
comes from the record's source.

Kinds
  turnout              people at a meeting, hearing or town hall
  rally                people at a protest, march or rally
  speakers             people who spoke or signed up to speak
  comments             written or public comments, letters or emails
  petition_signatures  signatures gathered (never the number a petition needed)
  group_members        members or followers of an opposition group

Inputs (published files only): the description and long description of every
contested project and local restriction, and the petition_signatures column
of data/processed/opposition_group_activity.csv. Each row takes its record's
date. A vague count ("dozens", "hundreds") gets a fixed stand-in value and
the bound "vague", so it can be left out.

Output (rewritten on every build by build_seed_outputs.py):
  data/processed/opposition_intensity.csv   one row per count

The figures are descriptive. A large turnout does not make a body restrict
or block anything, and nothing here enters a score.

Usage
  python scripts/opposition_intensity.py
  python scripts/opposition_intensity.py --selftest
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import group_registry as gr  # noqa: E402
from common import PROCESSED_DIR, read_csv, write_csv  # noqa: E402

OUT = PROCESSED_DIR / "opposition_intensity.csv"
FIELDS = ["record_id", "record_kind", "state", "county_fips", "technology", "record_date", "kind", "value",
          "bound", "phrase", "from_field", "source_url"]
KINDS = ("turnout", "rally", "speakers", "comments", "petition_signatures", "group_members")
VAGUE = {"dozens": 24, "scores": 40, "hundreds": 200, "thousands": 2000}

_NUM = r"(?P<num>\d{1,3}(?:,\d{3})+|\d+(?:\.\d+)?\s*(?:k|thousand)\b|\d+)"
_PRE = (r"(?P<pre>more than|over|at least|upwards of|nearly|almost|about|around|roughly|approximately|"
        r"an estimated|some|close to|fewer than|less than|under)?\s*")
_QTY = rf"(?:{_PRE}(?:{_NUM}|(?P<vague>dozens|scores|hundreds|thousands))(?P<plus>\+)?)"
_WHO = (r"(?:(?:local |area |concerned )?(?:people|residents|attendees|citizens|community members|individuals|"
        r"neighbors|neighbours|opponents|protesters|protestors|landowners|homeowners|farmers|voters|"
        r"members of the public|participants))")
_PATTERNS = [
    ("petition_signatures", rf"{_QTY}\s*(?:verified |valid |certified )?(?:signatures|signers|e-signatures)"),
    ("petition_signatures", rf"{_QTY}\s*{_WHO}\s*(?:have |had )?signed(?! up)"),
    ("speakers", rf"{_QTY}\s*(?:of\s+)?(?:{_WHO}\s*)?(?:spoke|speakers|testified|registered to speak|"
                 rf"signed up to speak)"),
    ("comments", rf"{_QTY}\s*(?:written |public |online |formal )?(?:comments|comment letters|letters|emails|"
                 rf"e-mails|objections)\b"),
    ("rally", rf"{_QTY}\s*(?:of\s+)?{_WHO}?\s*(?:marched|rallied|protested|demonstrated|picketed)"),
    ("turnout", rf"{_QTY}\s*(?:of\s+)?{_WHO}(?:\s+[^.;]{{0,40}}?)?\s+(?:attended|packed|filled|showed up|"
                rf"turned out|crowded|gathered|overflowed)"),
    ("turnout", rf"(?:crowd|audience|turnout) of {_QTY}"),
    ("turnout", rf"(?:drew|drawing|attracted|brought out) {_QTY}\s*(?:{_WHO}|attendees)"),
    ("turnout", rf"{_QTY}\s*attendees"),
    ("group_members", rf"{_QTY}\s*(?:members|followers)\b"),
]
PATTERNS = [(k, re.compile(p, re.I)) for k, p in _PATTERNS]
_NEED = re.compile(r"\b(?:need|needed|needs|required|requires|requirement|threshold|goal|short of)\b", re.I)
_BODY = re.compile(r"\b(?:council|board|commission|commissioners|committee|legislat|senate|staff|employees|jobs|"
                   r"workers)\b", re.I)
_GROUP = re.compile(r"\b(?:group|page|coalition|alliance|facebook|organization|association|citizens|against|"
                    r"stop|protect|preserve|save)\b", re.I)


def _sentence(text: str, start: int, end: int) -> str:
    a = max(text.rfind(". ", 0, start), text.rfind("; ", 0, start))
    ends = [i for i in (text.find(". ", end), text.find("; ", end)) if i != -1]
    return text[a + 2 if a != -1 else 0:min(ends) if ends else len(text)].strip()


def value_of(m: re.Match) -> tuple[int | None, str]:
    g = m.groupdict()
    if g.get("vague"):
        return VAGUE[g["vague"].lower()], "vague"
    raw = (g.get("num") or "").lower().replace(",", "").strip()
    mult = 1
    if raw.endswith("thousand"):
        raw, mult = raw[:-8].strip(), 1000
    elif raw.endswith("k"):
        raw, mult = raw[:-1].strip(), 1000
    try:
        v = int(round(float(raw) * mult))
    except ValueError:
        return None, ""
    pre = (g.get("pre") or "").lower()
    if pre in ("more than", "over", "at least", "upwards of") or g.get("plus"):
        return v, "at_least"
    if pre in ("fewer than", "less than", "under"):
        return v, "at_most"
    return v, "about" if pre else "exact"


def extract(text: str) -> list[dict]:
    """Every count of people taking part, in one text. A span of text gives at
    most one count, the first kind in PATTERNS that matches it."""
    out, taken = [], []
    text = text or ""
    for kind, pat in PATTERNS:
        for m in pat.finditer(text):
            s, e = m.span()
            if any(s < te and e > ts for ts, te in taken):
                continue
            v, bound = value_of(m)
            if v is None or v < 2:
                continue
            if bound == "exact" and 1900 <= v <= 2100 and "," not in m.group(0):
                continue  # a year, not a count
            sentence = _sentence(text, s, e)
            if kind == "petition_signatures" and _NEED.search(text[max(0, s - 40):e + 20]):
                continue  # the number a petition needed, not the number gathered
            if kind in ("comments", "speakers", "turnout") and _BODY.search(m.group(0)):
                continue  # a public body's members, not the public
            if kind == "group_members" and not _GROUP.search(sentence):
                continue
            taken.append((s, e))
            out.append({"kind": kind, "value": v, "bound": bound, "phrase": m.group(0).strip(), "start": s})
    return sorted(out, key=lambda r: r["start"])


def rows_from(record: dict, record_kind: str, fields: tuple[str, ...], date: str, url_field: str) -> list[dict]:
    out, seen = [], set()
    for f in fields:
        for c in extract(record.get(f) or ""):
            key = (c["kind"], c["value"])
            if key in seen:
                continue  # the long description often repeats the short one
            seen.add(key)
            out.append({"record_id": record.get("id", ""), "record_kind": record_kind,
                        "state": record.get("state", ""), "county_fips": record.get("county_fips", ""),
                        "technology": record.get("technology", ""), "record_date": date, "kind": c["kind"],
                        "value": c["value"], "bound": c["bound"], "phrase": c["phrase"], "from_field": f,
                        "source_url": record.get(url_field, "")})
    return out


def build(projects: list[dict], restrictions: list[dict], activity: list[dict]) -> list[dict]:
    rows = []
    for p in projects:
        rows += rows_from(p, "contested_project", ("description", "long_description"),
                          gr.iso_date(p.get("event_date_text")) or "", "source_url")
    for r in restrictions:
        rows += rows_from(r, "restriction", ("description", "long_description"),
                          r.get("date_enacted_iso") or gr.iso_date(r.get("date_text")) or "", "source_url")
    for a in activity:
        v = (a.get("petition_signatures") or "").replace(",", "").strip()
        if v.isdigit() and int(v) >= 2:
            rows.append({"record_id": a.get("group_id", ""), "record_kind": "group_activity",
                         "state": a.get("state", ""), "county_fips": a.get("fips", ""),
                         "technology": a.get("technology", ""), "record_date": a.get("date", ""),
                         "kind": "petition_signatures", "value": int(v), "bound": "exact", "phrase": "",
                         "from_field": "petition_signatures", "source_url": a.get("source_url", "")})
    rows.sort(key=lambda r: (r["record_kind"], r["record_id"], r["kind"], -int(r["value"])))
    return rows


def run(datasets: dict, write: bool = True, activity: list[dict] | None = None) -> int:
    if activity is None:
        import opposition_groups  # its OUT_ACTIVITY, read when the build has just written it
        activity = read_csv(opposition_groups.OUT_ACTIVITY)
    rows = build(datasets.get("contested_projects", []), datasets.get("restrictions", []), activity)
    if write:
        write_csv(OUT, rows, FIELDS)
    return len(rows)


def selftest() -> int:
    cases = [
        ("Over 1,000 verified signatures were delivered.", [("petition_signatures", 1000, "at_least")]),
        ("Residents needed 2,000 signatures to force a vote.", []),
        ("More than 25 people spoke against the rezoning.", [("speakers", 25, "at_least")]),
        ("The hearing attracted over 150 attendees.", [("turnout", 150, "at_least")]),
        ("Dozens of attendees spoke.", [("speakers", 24, "vague")]),
        ("The county received approximately 50 comments.", [("comments", 50, "about")]),
        ("About 200 residents packed the gym.", [("turnout", 200, "about")]),
        ("The ordinance was adopted in 2019.", []),
        ("The five board members voted.", []),
        ("The Facebook group Stop the Solar Farm has 3,400 members.", [("group_members", 3400, "exact")]),
        ("The utility has 400 members.", []),
        ("Over 700 residents signed a petition.", [("petition_signatures", 700, "at_least")]),
    ]
    bad = []
    for text, want in cases:
        got = [(c["kind"], c["value"], c["bound"]) for c in extract(text)]
        ok = got == want
        print(("PASS " if ok else "FAIL ") + f"{text!r}: {got}")
        if not ok:
            bad.append(text)
    rows = build([{"id": "c1", "state": "IA", "event_date_text": "2024-03", "source_url": "https://x.example/1",
                   "description": "Over 1,000 signatures.", "long_description": "Over 1,000 signatures were gathered."}],
                 [], [{"group_id": "g1", "petition_signatures": "2,223", "date": "2025-01", "source_url": "u"}])
    ok = [(r["record_kind"], r["value"]) for r in rows] == [("contested_project", 1000), ("group_activity", 2223)]
    print(("PASS " if ok else "FAIL ") + "a count repeated in the long description is kept once; activity counts kept")
    if not ok:
        bad.append("rows")
    print(f"{len(cases) + 1 - len(bad)}/{len(cases) + 1} passed")
    return 1 if bad else 0


def main(argv) -> int:
    if "--selftest" in argv:
        return selftest()
    ds = {"contested_projects": read_csv(PROCESSED_DIR / "contested_projects.csv"),
          "restrictions": read_csv(PROCESSED_DIR / "restrictions.csv")}
    print(f"Opposition intensity: {run(ds)} count(s) written to {OUT.relative_to(PROCESSED_DIR.parent.parent)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
