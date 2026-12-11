"""Local body votes on solar, wind and battery storage, as dated, sourced acts (R1, R4).

The renewables counterpart of the body-vote half of data-centers'
local_official_positions.py (registered there 2026-12-10,
docs/studies/local_official_positions.md; Price here on 2026-12-08: "keep
incorporating new forms of opposition that can be quantified and measured").
The code is this repository's own. The codebook (directions, body classes,
dating rule) and the column meanings follow data-centers, so either
repository can read the other's file.

The published records already report how local bodies voted: "the board of
supervisors voted 4-1 to deny the conditional use permit", "the planning
commission unanimously recommended approval". This module reads those
sentences and writes one row per vote, with the sentence quoted word for
word and the record's source. It adds no fact.

Left out on purpose: named officials' own acts (a dissent, a motion, a
quote). data-centers keeps those internal, and this repository is public.
State delegation roll calls are left out too: this repository holds no roll
calls yet.

Directions, relative to the development of the facility (activity terms):
  restrict    moved to stop or pause it (moratorium, ban, denial, recommending
              denial, removing it as a permitted use, rescinding an approval)
  regulate    set rules without stopping it (ordinance, standards, setbacks)
  advance     moved it forward (approval, recommending approval, agreement,
              ending or declining to extend a moratorium)
  procedural  no direction yet (tabled, postponed, hearing set, study)
  unclear     the text does not settle it
A vote's direction is read from its own clause, so an earlier or later event
in the same sentence does not decide it.

Body classes: county_government, municipal (city, town, village, township),
advisory (planning or zoning commission, board of zoning appeals), other.

Dating: an explicit day in the sentence comes first ("sentence_day"). A
month and year alone takes the last day of that month ("sentence_month_end"),
so a date never reaches back before the act. Else the record's own date
("record_date"). A date after "until", "effective", "expires" and the like
names an end or a later step, not the act, and is skipped. No act date is
later than the newest record date, so a rerun on the same inputs gives the
same output whatever day it runs.

Output (rewritten on every build by build_seed_outputs.py):
  data/processed/local_body_votes.csv   one row per vote

The figures are descriptive. A vote does not by itself make a county restrict
or a project fail, and nothing here enters a score.

Usage
  python scripts/local_body_votes.py
  python scripts/local_body_votes.py --selftest
"""
from __future__ import annotations

import calendar
import datetime as dt
import hashlib
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import group_registry as gr  # noqa: E402
from common import PROCESSED_DIR, read_csv, write_csv  # noqa: E402

OUT = PROCESSED_DIR / "local_body_votes.csv"
FIELDS = ["act_id", "record_id", "record_kind", "state", "county_fips", "technology", "kind", "body",
          "body_class", "votes_for", "votes_against", "unanimous", "split", "direction", "recommendation",
          "act_date", "date_basis", "record_date", "sentence", "from_field", "source_url"]
DIRECTIONS = ("restrict", "regulate", "advance", "procedural", "unclear")
BODY_CLASSES = ("county_government", "municipal", "advisory", "other")
TEXT_FIELDS = ("description", "long_description")

MONTHS = {m.lower(): i for i, m in enumerate(calendar.month_name) if m}
MONTHS.update({m.lower(): i for i, m in enumerate(calendar.month_abbr) if m})
MONTHS["sept"] = 9
_MON = (r"(Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|June?|July?|Aug(?:ust)?|"
        r"Sep(?:t(?:ember)?)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\.?")
DAY_RE = re.compile(_MON + r"\s+(\d{1,2})(?:st|nd|rd|th)?,?\s+((?:19|20)\d\d)\b")
ISO_RE = re.compile(r"\b((?:19|20)\d\d)-(\d\d)-(\d\d)\b")
MONTH_RE = re.compile(r"\b" + _MON + r",?\s+((?:19|20)\d\d)\b")

TALLY_RE = re.compile(
    r"(?<![\d$.,/:\-])(\d{1,2})\s*(?:-|–|to)\s*(\d{1,2})(?!\d)(?![%:/,.\-]\d)(?!-)"
    r"(?!\s*(?:%|percent|acres?|MW|megawatts?|kW|years?|months?|days?|feet|ft|miles?|hours?|turbines?|p\.?m|a\.?m))",
    re.I)
UNANIMOUS_RE = re.compile(r"(?<!nearly )(?<!almost )(?<!near-)\bunanimous(?:ly)?\b"
                          r"(?! (?:public |resident |community )?(?:opposition|comment|against|in opposition))", re.I)
VOTE_WORD_RE = re.compile(r"\b(vot(?:e|ed|es|ing)|approv(?:e|ed|al)|den(?:y|ied)|reject(?:ed)?|pass(?:ed)?|"
                          r"adopt(?:ed)?|enact(?:ed)?|recommend(?:ed|ation)?|decision|motion|tabled?|"
                          r"overr(?:ide|ode))\b", re.I)
NO_VOTE = re.compile(r"\b(?:no|not|never|nor|hasn't|hadn't|without|before any|ahead of)\b[^.;]{0,40}\bvot", re.I)

COUNTY_GOV = re.compile(r"\b(board of (?:county )?commissioners|county commission(?:ers?)?|commissioners court|"
                        r"fiscal court|county council|county legislature|county board(?: of supervisors)?|"
                        r"quorum court|police jury|board of supervisors|county supervisors|county commissioners|"
                        r"county judge|parish council)\b", re.I)
MUNICIPAL = re.compile(r"\b((?:annual |special )?town meeting|township (?:committee|board|council|trustees|supervisors)|(?:board of )?township "
                       r"supervisors|city council|town council|village (?:board|council)|borough "
                       r"(?:council|assembly)|board of aldermen|aldermen|city commission|town board|board of "
                       r"trustees|village trustees|town commission|board of selectmen|select board|selectboard|"
                       r"common council|metro council|council|assembly|trustees)\b", re.I)
ADVISORY = re.compile(r"\b(planning (?:and|&) zoning (?:commission|board)|planning commission|planning board|"
                      r"plan commission|zoning (?:commission|board)|board of zoning (?:appeals|adjustment)|"
                      r"zoning hearing board|p&z|bza)\b", re.I)
NOT_LOCAL = re.compile(r"\b(house|senate|legislature|general assembly|congress|supreme court|court of appeals|"
                       r"appeals court|appellate court|district court|judge|jury|board of elections|public service commission|"
                       r"utility commission|corporation commission|siting board|siting council|PSC|PUC|EFSC|LSC|OPSB|CSC|BEP|"
                       r"energy commission|school district|"
                       r"board of land commissioners|voters?)\b", re.I)
NOT_LOCAL_BODY = re.compile(r"\b(board of elections|game commission|public service commission|public utilit(?:y|ies) "
                            r"commission|utility commission|corporation commission|siting (?:board|council)|board of land "
                            r"commissioners|energy facility siting|PSC|PUC|EFSC|LSC|OPSB|CSC|BEP|"
                            r"energy commission|school district|appellate court|"
                            r"state board|state [a-z]+ commission|(?:district|circuit|superior|supreme|appeals?) "
                            r"court|legislature|house|senate)\b", re.I)
GENERIC_COUNTY = re.compile(r"\b(commissioners|supervisors)\b", re.I)

_FACILITY = (r"(?:solar|wind|turbines?|battery|batteries|energy storage|storage|renewable|photovoltaic|pv|"
             r"farm|facility|facilities)")
NEG_RESTRICTION = re.compile(
    r"\b(?:not to (?:extend|adopt|enact|pass|renew|approve)|against (?:extending|adopting|enacting|renewing)|"
    r"(?:voted? down|voted? against|against|rejected?|defeated?|den(?:y|ied)|turned down|failed to "
    r"(?:pass|adopt|extend)|lift(?:ed|ing)?|end(?:ed|ing)?|repeal(?:ed|ing)?|rescind(?:ed|ing)?|"
    r"shorten(?:ed|ing)?|declin(?:e|ed) to (?:adopt|extend|pass|vote on))\b[^.;]{0,40}?"
    r"\b(?:moratorium|ban|prohibition|pause))\b", re.I)
RESCIND_APPROVAL = re.compile(r"\b(rescind(?:ed|ing)?|revok(?:e|ed|ing)|repeal(?:ed|ing)?|revers(?:e|ed|ing))\b"
                              r"[^.;]{0,40}?\b(approval|rezoning|permit|agreement|annexation|abatement|"
                              r"decision to allow)\b", re.I)
RESTRICT = re.compile(
    r"\b(moratori(?:um|a)|ban(?:s|ned|ning)?|prohibit(?:s|ed|ing|ion)?|den(?:y|ied|ial)|reject(?:s|ed|ing)?|"
    r"recommend(?:ed|s)? denial|unfavorabl[ey]|remov(?:e|ed|ing) " + _FACILITY + r"|not a permitted|"
    r"non-permitted|pause|suspend(?:s|ed|ing)?|oppos(?:e|es|ing|ition to)|resolution (?:against|opposing)|"
    r"negative recommendation|against (?:the |a |an |its )?(?:proposed )?(?:rezoning|annexation|project|proposal|"
    r"application|" + _FACILITY + r"|site plan|permit|request))\b", re.I)
REGULATE = re.compile(r"\b(ordinance|regulations?|standards|setbacks?|text amendment|zoning amendment|"
                      r"amend(?:ed|ment|ments)? (?:to )?(?:the|its) (?:zoning|land|unified|development)|"
                      r"guardrails|rules|overlay|decommissioning)\b", re.I)
ADVANCE = re.compile(r"\b(approv(?:e|ed|es|ing|al)|recommend(?:ed|s)? approval|favorabl[ey]|grant(?:ed)?|"
                     r"rezon(?:e|ed|ing)|annex(?:ed|ation)|abatements?|tax (?:break|exemption)|pilot agreement|"
                     r"payment in lieu|host (?:community )?agreement|development agreement|road use agreement|"
                     r"site plan|overr(?:ide|ode) (?:the|a) veto|advanc(?:e|ed))\b", re.I)
PROCEDURAL = re.compile(r"\b(tabl(?:e|ed|ing)|postpon(?:e|ed)|continu(?:e|ed) (?:the|a) (?:hearing|item)|"
                        r"delay(?:ed)?|defer(?:red)?|set a (?:public )?hearing|schedul(?:e|ed)|study|"
                        r"draft(?:ing)?|introduc(?:e|ed)|first reading|refer(?:red)?)\b", re.I)
STRONG_PROCEDURAL = re.compile(
    r"\b(?:to|voted to|unanimously to) (?:table|delay|defer|postpone|continue|refer|revisit|reconsider|"
    r"send(?![^.;]{0,60}(?:negative|unfavorable|favorable|positive) recommendation)|schedule|hold (?:a |an |the )?"
    r"(?:final |special )?(?:public )?(?:hearing|meeting|work session))\b|\bstopping short of\b|"
    r"\bgrant(?:ed|s)? (?:more|additional) time\b", re.I)
FAILED_APPROVAL = re.compile(r"\bmotion to (?:approve|grant|recommend approval)\b[^.;]{0,80}?\bfail(?:ed|s)\b", re.I)
RECOMMEND_RE = re.compile(r"\brecommend", re.I)
CLAUSE_CUT = re.compile(
    r"^(?:despite|after|although|though|while)\b[^,]{0,200},|;|\s—\s|\s--\s|,?\s+but\s+|,\s+after\s+|"
    r"\s+after\s+(?=\w+ing\b|a\b|an\b|the\b|its\b|hearing|hours|sustained|residents|public)|,?\s+despite\s+|"
    r",\s+while\s+|,?\s+though\s+|,?\s+rather than\s+|,?\s+(?:disregarding|ignoring|overriding)\s+", re.I)
# a date after one of these words names an end, a deadline or a later step
NOT_ACT_DATE = re.compile(r"\b(until|through|thru|expir\w*|effective|effect|ends?|ending|deadline|scheduled|"
                          r"set for|slated|will|by|before|after|since|from|sunset\w*|lasts?|as of)\W+(?:\w+\W+){0,2}$", re.I)


def sentences(text: str) -> list[str]:
    """Split on sentence ends, keeping abbreviations like 'Jan.' and 'St.' together."""
    text = re.sub(r"\s+", " ", text or "").strip()
    if not text:
        return []
    out, start = [], 0
    for m in re.finditer(r"[.!?](?=\s+[A-Z\[\"'“])", text):
        prev = text[max(start, m.start() - 6):m.start()].split()[-1:] or [""]
        if re.fullmatch(r"(?:[A-Z]|Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec|St|Mr|Mrs|Ms|Dr|No|Rep|Sen|"
                        r"Gov|Lt|Jr|Sr|Co|Inc|Ft|Mt|vs|U\.S|a\.m|p\.m)", prev[0].rstrip(".")):
            continue
        out.append(text[start:m.end()].strip())
        start = m.end()
    out.append(text[start:].strip())
    return [s for s in out if s]


def _act_dates(s: str):
    found = []
    for m in DAY_RE.finditer(s):
        mon = MONTHS.get(m.group(1).lower().rstrip("."))
        try:
            found.append((m.start(), dt.date(int(m.group(3)), mon, int(m.group(2))), "sentence_day"))
        except (TypeError, ValueError):
            continue
    for m in ISO_RE.finditer(s):
        try:
            found.append((m.start(), dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3))), "sentence_day"))
        except ValueError:
            continue
    if not found:
        for m in MONTH_RE.finditer(s):
            mon = MONTHS.get(m.group(1).lower().rstrip("."))
            y = int(m.group(2))
            if mon:
                found.append((m.start(), dt.date(y, mon, calendar.monthrange(y, mon)[1]), "sentence_month_end"))
    found.sort(key=lambda x: (not re.search(r"\bon\s+(?:\w+day,?\s+)?$", s[max(0, x[0] - 16):x[0]], re.I), x[0]))
    return [(d, b) for pos, d, b in found if not NOT_ACT_DATE.search(s[max(0, pos - 40):pos])]


def sentence_date(s: str, latest: dt.date | None = None) -> tuple[dt.date | None, str]:
    """The act's day from the sentence: the first date not named as an end or a
    later step, and never after `latest`."""
    latest = latest or dt.date.today()
    for d, b in _act_dates(s):
        if d <= latest:
            return d, b
    return None, ""


def clause_at(s: str, pos: int) -> str:
    lo, hi = 0, len(s)
    for m in CLAUSE_CUT.finditer(s):
        if m.end() <= pos:
            lo = m.end()
        elif m.start() >= pos:
            hi = m.start()
            break
    return s[lo:hi]


def vote_anchor(s: str) -> int | None:
    for m in TALLY_RE.finditer(s):
        return m.start()
    m = UNANIMOUS_RE.search(s)
    return m.start() if m else None


def _direction(s: str) -> str:
    sp = STRONG_PROCEDURAL.search(s)
    rs = RESTRICT.search(s)
    if sp and (not rs or sp.start() < rs.start()) and not NEG_RESTRICTION.search(s[:sp.start()]):
        return "procedural"
    if NEG_RESTRICTION.search(s):
        return "advance"
    if FAILED_APPROVAL.search(s):
        return "restrict"
    if RESCIND_APPROVAL.search(s) or RESTRICT.search(s):
        return "restrict"
    if REGULATE.search(s) and re.search(r"\b(adopt|approv|pass|enact|amend|vot|establish|updat)", s, re.I):
        return "regulate"
    if ADVANCE.search(s):
        return "advance"
    if PROCEDURAL.search(s):
        return "procedural"
    return "unclear"


def direction_of(s: str) -> str:
    pos = vote_anchor(s)
    c = clause_at(s, pos) if pos is not None else s
    d = _direction(c)
    return d if d != "unclear" or c == s else _direction(s)


def tally_of(s: str) -> tuple[int | None, int | None, bool] | None:
    """(for, against, unanimous) when the sentence records a vote."""
    if not VOTE_WORD_RE.search(s) or NO_VOTE.search(s):
        return None
    for m in TALLY_RE.finditer(s):
        a, b = int(m.group(1)), int(m.group(2))
        if "to" in m.group(0).lower() and not re.search(r"(?:vot\w*|by an?|margin of|tally of)\s*$",
                                                        s[:m.start()], re.I):
            continue
        if a + b == 0 or a + b > 25 or max(a, b) > 15:
            continue
        ctx = s[max(0, m.start() - 40):m.end() + 25].lower()
        if not re.search(r"vot|approv|den|pass|adopt|reject|recommend|decision|motion|margin|overr|enact|tabl|"
                         r"uphold|upheld", ctx):
            continue
        if re.search(r"\bunanimous", ctx) and b == 0:
            return a, 0, True
        return a, b, b == 0
    if UNANIMOUS_RE.search(s):
        return None, 0, True
    return None


def body_of(s: str, jurisdiction_type: str = "", pos: int | None = None) -> tuple[str, str]:
    """The body that acted: of the bodies named, the last one before the vote,
    else the first one after it, else the record's own jurisdiction type."""
    pos = len(s) if pos is None else pos
    found = []
    for cls, rx in (("advisory", ADVISORY), ("county_government", COUNTY_GOV), ("municipal", MUNICIPAL)):
        for m in rx.finditer(s):
            c = cls
            if cls == "county_government" and re.search(r"\btownship\b", s[max(0, m.start() - 25):m.start()], re.I):
                c = "municipal"
            found.append((m.start(), m.end(), m.group(0), c))
    for m in re.finditer(r"\b[A-Z][a-z]+ (?:Township|Town|City|Village|Borough)\b", s):
        found.append((m.start(), m.end(), m.group(0), "municipal"))
    for m in re.finditer(r"\b[A-Z][a-z]+ County(?: \([A-Z]{2}\))? Board\b", s):
        found.append((m.start(), m.end(), m.group(0), "county_government"))
    for m in NOT_LOCAL_BODY.finditer(s):
        found.append((m.start(), m.end(), m.group(0), "not_local"))
    found = [f for f in found if not any(g is not f and g[0] <= f[0] and f[1] <= g[1] and (g[1] - g[0]) > (f[1] - f[0])
                                         for g in found)]
    found.sort(key=lambda x: (x[0], -(x[1] - x[0])))
    before = [f for f in found if f[0] <= pos]
    pick = max(before, key=lambda f: (f[0], f[1] - f[0])) if before else (found[0] if found else None)
    if pick:
        return pick[2], pick[3]
    jt = (jurisdiction_type or "").strip().lower()
    m = GENERIC_COUNTY.search(s)
    if m:
        return m.group(0), ("municipal" if jt == "township" else "county_government")
    by_type = {"county": "county_government", "parish": "county_government", "municipality": "municipal",
               "city": "municipal", "town": "municipal", "township": "municipal", "village": "municipal"}
    if jt in by_type:
        return "", by_type[jt]
    return "", "other"


def _act_id(*parts) -> str:
    return "act_" + hashlib.sha1("|".join(str(p) for p in parts).encode("utf-8")).hexdigest()[:12]


def _iso(d: dt.date | None) -> str:
    return d.isoformat() if d else ""


def votes_in(record: dict, record_kind: str, record_date: str, latest: dt.date | None) -> list[dict]:
    out, seen = [], set()
    for field in TEXT_FIELDS:
        for s in sentences(record.get(field) or ""):
            if NOT_LOCAL.search(s) and not (COUNTY_GOV.search(s) or MUNICIPAL.search(s) or ADVISORY.search(s)):
                continue
            t = tally_of(s)
            if t is None:
                continue
            body, cls = body_of(s, record.get("jurisdiction_type", ""), vote_anchor(s))
            if cls == "not_local" or (cls == "other" and NOT_LOCAL.search(s)):
                continue
            d, basis = sentence_date(s, latest)
            act_date = _iso(d) if d else record_date
            basis = basis if d else ("record_date" if record_date else "")
            a, b, una = t
            direction = direction_of(s)
            # the long description often repeats the short one: one row per vote
            key = (body.lower(), a, b, direction, act_date)
            if key in seen:
                continue
            seen.add(key)
            out.append({"record_id": record.get("id", ""), "record_kind": record_kind,
                        "state": record.get("state") or "", "county_fips": record.get("county_fips") or "",
                        "technology": record.get("technology") or "", "kind": "body_vote", "body": body,
                        "body_class": cls, "votes_for": "" if a is None else a, "votes_against": b,
                        "unanimous": int(bool(una)), "split": int(bool(b)), "direction": direction,
                        "recommendation": int(bool(RECOMMEND_RE.search(s))), "act_date": act_date,
                        "date_basis": basis, "record_date": record_date, "sentence": s, "from_field": field,
                        "source_url": record.get("source_url", "")})
    for r in out:
        r["act_id"] = _act_id(r["record_id"], r["body"].lower(), r["sentence"])
    return out


def _latest(dates: list[str]) -> dt.date | None:
    best = None
    for s in dates:
        m = re.match(r"(\d{4})(?:-(\d{2}))?(?:-(\d{2}))?$", s or "")
        if not m:
            continue
        y, mo = int(m.group(1)), int(m.group(2) or 12)
        d = dt.date(y, mo, int(m.group(3) or calendar.monthrange(y, mo)[1]))
        best = d if best is None or d > best else best
    return best


def build(projects: list[dict], restrictions: list[dict]) -> list[dict]:
    recs = [(p, "contested_project", gr.iso_date(p.get("event_date_text")) or "") for p in projects]
    recs += [(r, "restriction", r.get("date_enacted_iso") or gr.iso_date(r.get("date_text")) or "")
             for r in restrictions]
    latest = _latest([d for _, _, d in recs])
    rows = []
    for rec, kind, date in recs:
        rows += votes_in(rec, kind, date, latest)
    rows.sort(key=lambda r: (r["county_fips"] or "", r["act_date"] or "", r["act_id"]))
    return rows


def run(datasets: dict, write: bool = True) -> int:
    rows = build(datasets.get("contested_projects", []), datasets.get("restrictions", []))
    if write:
        write_csv(OUT, rows, FIELDS)
    return len(rows)


def selftest() -> int:
    latest = dt.date(2026, 12, 1)
    cases = [  # sentence -> (for, against, unanimous, direction, body_class, act date)
        ("The Board of Supervisors voted 4-1 on March 12, 2024 to deny the conditional use permit.",
         (4, 1, False, "restrict", "county_government", "2024-03-12")),
        ("The planning commission unanimously recommended approval of the solar farm.",
         (None, 0, True, "advance", "advisory", "")),
        ("The town board voted 3-2 to adopt a local law setting setbacks for wind turbines.",
         (3, 2, False, "regulate", "municipal", "")),
        ("Commissioners voted 5-0 not to extend the moratorium on solar facilities.",
         (5, 0, True, "advance", "county_government", "")),
        ("The council voted 4-3 to table the ordinance until the moratorium expires on June 1, 2025.",
         (4, 3, False, "procedural", "municipal", "")),
        ("The county commission voted 3-0 in August 2023 to enact a one-year moratorium on battery storage.",
         (3, 0, True, "restrict", "county_government", "2023-08-31")),
        ("The 150 MW project covers 1,200 acres.", None),
        ("The state siting board voted 5-2 to approve the project.", None),
        ("The board has not yet voted on the 4-2 recommendation.", None),
        ("In June 2025 the Board of Supervisors' vote was split, 2-2, and thus the motion to approve the permit failed.",
         (2, 2, False, "restrict", "county_government", "2025-06-30")),
        ("The Board of Supervisors unanimously approved the permit, disregarding the recommendation to deny it.",
         (None, 0, True, "advance", "county_government", "")),
        ("In August 2023, the EFSC unanimously approved the project.", None),
        ("Active as of 2026-09-23, extended at the September 9, 2026 Town Board meeting (unanimous vote).",
         (None, 0, True, "unclear", "municipal", "2026-09-09")),
    ]
    bad = []
    for text, want in cases:
        rows = votes_in({"id": "r1", "description": text, "jurisdiction_type": "County"}, "restriction", "",
                        latest)
        got = None
        if rows:
            r = rows[0]
            got = (None if r["votes_for"] == "" else r["votes_for"], r["votes_against"], bool(r["unanimous"]),
                   r["direction"], r["body_class"], r["act_date"])
        ok = got == want
        print(("PASS " if ok else "FAIL ") + f"{text!r}: {got}")
        if not ok:
            bad.append(text)
    rows = build([{"id": "c1", "state": "OH", "event_date_text": "2024-05", "source_url": "https://x.example/1",
                   "description": "Trustees voted 3-0 to oppose the wind farm.",
                   "long_description": "Trustees voted 3-0 to oppose the wind farm. It was appealed."}], [])
    ok = len(rows) == 1 and rows[0]["act_date"] == "2024-05" and rows[0]["date_basis"] == "record_date" \
        and rows[0]["direction"] == "restrict" and rows[0]["source_url"] == "https://x.example/1"
    print(("PASS " if ok else "FAIL ") + "a vote repeated in the long description is kept once, with the record date")
    if not ok:
        bad.append("rows")
    print(f"{len(cases) + 1 - len(bad)}/{len(cases) + 1} passed")
    return 1 if bad else 0


def main(argv) -> int:
    if "--selftest" in argv:
        return selftest()
    ds = {"contested_projects": read_csv(PROCESSED_DIR / "contested_projects.csv"),
          "restrictions": read_csv(PROCESSED_DIR / "restrictions.csv")}
    print(f"Local body votes: {run(ds)} vote(s) written to {OUT.relative_to(PROCESSED_DIR.parent.parent)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
