"""Reviewer evidence applied at build time. Pure apart from reading two CSVs.

The seeds hold what a source said. These two hand-edited review files hold
what a reviewer later established from a primary document, and
build_seed_outputs.py lays them over the seed rows on every build, so a
confirmation reaches the published data without re-running any importer.

Every row of all three files (and of data/review/queue.csv) says how its
evidence was seen, in `access`:
  opened     the page or document itself was read
  archived   an Internet Archive copy was read; its URL goes in archived_url
  snippet    only search-index text was seen
A blank or unknown access, or archived with no archived_url, stops the build.
Only opened or archived evidence upgrades a record: a snippet row is kept and
its URL attached, but it never makes a restriction primary_source or an
outcome *_confirmed.

data/review/outcome_resolutions.csv      contested projects, keyed on source_record_id
  outcome          the outcome the evidence supports; any value in the
                   contested_projects vocabulary (qc_gate.VOCAB). A reviewer
                   may confirm (blocked_unverified -> blocked_confirmed) or
                   correct (pending -> advanced_confirmed) an outcome.
  evidence_url     required: the document that shows it (withdrawal letter,
                   permit denial, commissioning notice, minutes, news report)
  evidence_date    YYYY[-MM[-DD]] of the event the document records
  evidence_note    one line: what the document says
  reviewer         who checked it
  access, archived_url  how the document was seen (above)
  -> opened or archived: outcome, finality_evidence = "resolution: <evidence_url>",
     severity_score (build_sabin_seeds.project_severity), resolution_date
  -> snippet: outcome and severity_score unchanged, so an *_unverified outcome
     stays unverified; finality_evidence = "lead: <evidence_url>" unless a
     court ruling already confirms it
  -> either way: resolution_url, resolution_access, resolution_archived_url

data/review/restriction_sources.csv      restrictions, keyed on instrument_id
  primary_source_url  required: the ordinance, resolution or minutes
  verdict             confirmed | contradicts. "contradicts" means the primary
                      source disagrees with the record (repealed, never
                      adopted, a different technology): the rows are marked
                      for qc_gate to hold back.
  checked_on, note, reviewer
  access, archived_url  how the document was seen (above)
  -> primary_source_url, primary_source_checked_on, primary_source_verdict,
     primary_source_access, primary_source_archived_url on every row of the
     instrument. classify.evidence_level becomes primary_source only for a
     confirmed one whose access is opened or archived; with snippet the
     source is "located, not yet read" and the level does not change.

data/review/date_resolutions.csv         restrictions, keyed on instrument_id
  date_enacted     required: YYYY[-MM[-DD]] the body adopted the instrument, as
                   the instrument itself or the minutes that adopted it state
  evidence_url     required: that document
  checked_on, note, reviewer
  access, archived_url  how the document was seen (above); only opened or
                   archived dates a record
  -> date_enacted_iso, date_checked_on, date_evidence_url on every row of the
     instrument that has no date_enacted_iso. A row that already has one must
     agree with the reading (the same year, month and day as far as both go):
     a published date the instrument contradicts is a restriction_sources.csv
     verdict, not a dating. Written for the rules the Renewable Headwind Model
     cannot place in time (docs/model_program.md, stage four).

data/review/place_overrides.csv          restrictions and contested projects, keyed on instrument_id
  county_fips      required: the 2024 county the evidence places the record in,
                   or a semicolon list of them for an instrument that covers
                   several (a citywide rule in New York City's five counties)
  evidence_url     required: the ordinance, minutes or news story that names the
                   town (or project) together with its county
  evidence_note    one line: what the document says
  reviewer, checked_on
  access, archived_url  how the document was seen (above). Any value places
                   the record, since placement is low-stakes; it is carried
                   through as placement_access (with placement_url) so the
                   site profile can say how the county was established.
  -> county_fips_all = county_fips, county_fips_method = "override" on every
     row of the instrument. Applied last, after classify.county_fips_all, for
     records the code cannot place (a town name shared by several counties,
     a jurisdiction name that matches nothing). county_fips, the code the map
     paints, is never changed.

A resolution naming a record that does not exist, or missing its evidence URL,
is an error: build_seed_outputs refuses to build, as it does for a broken seed.
So is an override whose county_fips is not a 2024 county.
"""
from __future__ import annotations

import re
from pathlib import Path

from common import REVIEW_DIR, read_csv

OUTCOME_PATH = REVIEW_DIR / "outcome_resolutions.csv"
RESTRICTION_PATH = REVIEW_DIR / "restriction_sources.csv"
PLACE_OVERRIDE_PATH = REVIEW_DIR / "place_overrides.csv"
QUEUE_PATH = REVIEW_DIR / "queue.csv"
STATUS_PATH = REVIEW_DIR / "status_resolutions.csv"
DATE_PATH = REVIEW_DIR / "date_resolutions.csv"
NREL_CONFLICTS_PATH = REVIEW_DIR / "nrel_restriction_conflicts.csv"

OUTCOME_FIELDS = ["source_record_id", "project_name", "outcome", "evidence_url",
                  "evidence_date", "evidence_note", "reviewer", "access", "archived_url"]
RESTRICTION_FIELDS = ["instrument_id", "jurisdiction", "state", "primary_source_url",
                      "verdict", "checked_on", "note", "reviewer", "access", "archived_url"]
PLACE_OVERRIDE_FIELDS = ["instrument_id", "county_fips", "evidence_url", "evidence_note",
                         "reviewer", "checked_on", "access", "archived_url"]
STATUS_FIELDS = ["instrument_id", "jurisdiction", "state", "status", "end_date", "evidence_url",
                 "evidence_date", "checked_on", "note", "reviewer", "access", "archived_url"]
DATE_FIELDS = ["instrument_id", "jurisdiction", "state", "date_enacted", "evidence_url", "checked_on", "note",
               "reviewer", "access", "archived_url"]
# What a status reading can settle. lifted and expired are not in force: the
# build drops the instrument from the published data (docs/COUNTY_CHECK.md,
# section 3: lapsed or repealed instruments are recorded, not published).
RESOLVED_STATUSES = ("active", "extended", "pending", "lifted", "expired")
NOT_IN_FORCE = ("lifted", "expired")
VERDICTS = {"confirmed", "contradicts"}
ACCESS = ("opened", "archived", "snippet")
# How a source must have been seen before it can upgrade a record.
READ_ACCESS = {"opened", "archived"}
_URL = re.compile(r"^https?://[^\s/]+\.[^\s]+$")
_ISO = re.compile(r"^\d{4}(-\d{2}(-\d{2})?)?$")


def _s(v) -> str:
    return "" if v is None else str(v).strip()


def _load(path: Path) -> list[tuple[int, dict]]:
    if not path.exists():
        return []
    return [(i, r) for i, r in enumerate(read_csv(path), start=2)
            if any(_s(v) for v in r.values())]


def access_error(row: dict) -> str:
    """'' when the row's access (and archived_url) are valid, else why not."""
    access, archived = _s(row.get("access")), _s(row.get("archived_url"))
    if access not in ACCESS:
        return (f"access {access!r} must be one of {', '.join(ACCESS)} "
                "(opened: the page was read; archived: an Internet Archive copy was read; "
                "snippet: only search-index text was seen)")
    if access == "archived" and not _URL.match(archived):
        return "access is archived, so archived_url must be the http(s) URL of the copy read"
    if archived and not _URL.match(archived):
        return f"archived_url {archived!r} must be http(s)"
    return ""


def is_read(access: str) -> bool:
    return _s(access) in READ_ACCESS


def apply_outcomes(rows: list[dict], allowed: set[str], path: Path | None = None) -> list[str]:
    from build_sabin_seeds import project_severity

    path = path or OUTCOME_PATH
    errors: list[str] = []
    by_rid: dict[str, list[dict]] = {}
    for r in rows:
        by_rid.setdefault(_s(r.get("source_record_id")), []).append(r)
    seen: set[str] = set()
    for i, res in _load(path):
        where = f"{path.name}: row {i}"
        rid, outcome, url = _s(res.get("source_record_id")), _s(res.get("outcome")), _s(res.get("evidence_url"))
        date = _s(res.get("evidence_date"))
        if rid in seen:
            errors.append(f"{where}: {rid} is resolved twice")
            continue
        seen.add(rid)
        if rid not in by_rid or not rid:
            errors.append(f"{where}: no contested project has source_record_id {rid!r}")
            continue
        if outcome not in allowed:
            errors.append(f"{where}: outcome {outcome!r} is not in the vocabulary")
            continue
        if not _URL.match(url):
            errors.append(f"{where}: evidence_url is required and must be http(s)")
            continue
        if date and not _ISO.match(date):
            errors.append(f"{where}: evidence_date {date!r} is not YYYY[-MM[-DD]]")
            continue
        bad = access_error(res)
        if bad:
            errors.append(f"{where}: {bad}")
            continue
        access = _s(res.get("access"))
        for row in by_rid[rid]:
            row["resolution_url"] = url
            row["resolution_access"] = access
            row["resolution_archived_url"] = _s(res.get("archived_url"))
            if not is_read(access):
                # Located, not read: the outcome stays where the source left it.
                if not _s(row.get("finality_evidence")).startswith("court_ruling"):
                    row["finality_evidence"] = f"lead: {url}"
                continue
            litigated = _s(row.get("has_litigation")) == "yes"
            row["outcome"] = outcome
            row["finality_evidence"] = f"resolution: {url}"
            row["severity_score"] = project_severity(outcome, litigated)
            row["resolution_date"] = date
    return errors


def retired_instruments(path: Path | None = None) -> set[str]:
    """Instrument ids of promoted queue restrictions now lifted or expired.
    promote_reviewed.py takes them out of the seed, so they are not published,
    but the verdict that found the repeal stays in restriction_sources.csv."""
    path = path or QUEUE_PATH
    if not path.exists():
        return set()
    return {f"queue:{_s(r.get('queue_id'))}" for r in read_csv(path)
            if _s(r.get("entity_type")) == "restriction" and _s(r.get("review_status")) == "promoted"
            and _s(r.get("status")) in NOT_IN_FORCE and _s(r.get("queue_id"))}


def duplicate_nrel_instruments(path: Path | None = None) -> set[str]:
    """Instrument ids of NREL rows nrel_ordinances.py left out as duplicates of
    a Sabin, Moratorium Nation or promoted queue row. A reviewer verdict or
    status reading taken on the NREL row before it was deduplicated stays in
    its review file and is checked, but has no row to lay on."""
    path = path or NREL_CONFLICTS_PATH
    if not path.exists():
        return set()
    return {f"nrel:{_s(r.get('nrel_id'))}" for r in read_csv(path)
            if _s(r.get("decision")).startswith("duplicate") and _s(r.get("nrel_id"))}


def apply_restriction_sources(rows: list[dict], path: Path | None = None,
                              retired: set[str] | None = None) -> list[str]:
    """Lay reviewer verdicts over the restrictions. A verdict on an instrument
    in ``retired`` (retired_instruments) is checked but has no row to lay on."""
    path = path or RESTRICTION_PATH
    retired = retired or set()
    errors: list[str] = []
    by_iid: dict[str, list[dict]] = {}
    for r in rows:
        by_iid.setdefault(_s(r.get("instrument_id")), []).append(r)
    seen: set[str] = set()
    for i, res in _load(path):
        where = f"{path.name}: row {i}"
        iid, url, verdict = _s(res.get("instrument_id")), _s(res.get("primary_source_url")), \
            _s(res.get("verdict"))
        if iid in seen:
            errors.append(f"{where}: {iid} is listed twice")
            continue
        seen.add(iid)
        if (iid not in by_iid and iid not in retired) or not iid:
            errors.append(f"{where}: no restriction has instrument_id {iid!r}")
            continue
        if not _URL.match(url):
            errors.append(f"{where}: primary_source_url is required and must be http(s)")
            continue
        if verdict not in VERDICTS:
            errors.append(f"{where}: verdict {verdict!r} is not one of {sorted(VERDICTS)}")
            continue
        bad = access_error(res)
        if bad:
            errors.append(f"{where}: {bad}")
            continue
        for row in by_iid.get(iid, []):
            row["primary_source_url"] = url
            row["primary_source_verdict"] = verdict
            row["primary_source_checked_on"] = _s(res.get("checked_on"))
            row["primary_source_access"] = _s(res.get("access"))
            row["primary_source_archived_url"] = _s(res.get("archived_url"))
    return errors


def apply_status_resolutions(rows: list[dict], path: Path | None = None,
                             retired: set[str] | None = None) -> list[str]:
    """Lay agreed status readings (data/review/status_resolutions.csv) over the
    published status: two readers of the instrument, its code or the minutes
    that acted on it agree what the instrument's status is today. Sets
    `status`, `status_checked_on` and `status_evidence_url` on every row of the
    instrument, and `current_end_date_iso` when the reading gives a full end
    date. Only a read source (opened or archived) settles a status. A reading
    on an instrument in ``retired`` is checked but has no row to lay on."""
    path = path or STATUS_PATH
    retired = retired or set()
    errors: list[str] = []
    by_iid: dict[str, list[dict]] = {}
    for r in rows:
        by_iid.setdefault(_s(r.get("instrument_id")), []).append(r)
    seen: set[str] = set()
    for i, res in _load(path):
        where = f"{path.name}: row {i}"
        iid, status, url = _s(res.get("instrument_id")), _s(res.get("status")), _s(res.get("evidence_url"))
        end = _s(res.get("end_date"))
        if iid in seen:
            errors.append(f"{where}: {iid} is listed twice")
            continue
        seen.add(iid)
        if (iid not in by_iid and iid not in retired) or not iid:
            errors.append(f"{where}: no restriction has instrument_id {iid!r}")
            continue
        if status not in RESOLVED_STATUSES:
            errors.append(f"{where}: status {status!r} is not one of {', '.join(RESOLVED_STATUSES)}")
            continue
        if not _URL.match(url):
            errors.append(f"{where}: evidence_url is required and must be http(s)")
            continue
        if end and not _ISO.match(end):
            errors.append(f"{where}: end_date {end!r} must be YYYY[-MM[-DD]]")
            continue
        if status in NOT_IN_FORCE and not end:
            errors.append(f"{where}: status {status} needs the end_date the reading found")
            continue
        if status not in NOT_IN_FORCE and end and len(end) != 10:
            errors.append(f"{where}: an {status} instrument's end_date must be a full YYYY-MM-DD, "
                          "or blank when the reading gives none")
            continue
        checked = _s(res.get("checked_on"))
        if status in NOT_IN_FORCE and _ISO.match(checked) and end > checked[: len(end)]:
            errors.append(f"{where}: status {status} with end_date {end} after the reading ({checked}); "
                          "an instrument that still applies is active until then")
            continue
        bad = access_error(res)
        if bad:
            errors.append(f"{where}: {bad}")
            continue
        if not is_read(res.get("access")):
            errors.append(f"{where}: access snippet never settles a status; read the source")
            continue
        for row in by_iid.get(iid, []):
            row["status"] = status
            row["status_checked_on"] = _s(res.get("checked_on"))
            row["status_evidence_url"] = url
            # The reading's note (what the minutes or code say: each extension,
            # rules being drafted) is the newest account of the instrument's
            # terms; moratorium_terms reads it with the record's own text.
            row["status_note"] = _s(res.get("note"))
            if end and status not in NOT_IN_FORCE:
                row["current_end_date_iso"] = end
    return errors


def _dates_agree(a: str, b: str) -> bool:
    return a.startswith(b) or b.startswith(a)


def apply_date_resolutions(rows: list[dict], path: Path | None = None,
                           retired: set[str] | None = None) -> list[str]:
    """Lay agreed enactment dates (data/review/date_resolutions.csv) on the
    rows of an instrument that carry none: two readers of the instrument or
    the minutes that adopted it agree when the body adopted it. Sets
    `date_enacted_iso`, `date_checked_on` and `date_evidence_url`. Only a read
    source (opened or archived) dates a record, and a reading never
    overwrites a published date it disagrees with."""
    path = path or DATE_PATH
    retired = retired or set()
    errors: list[str] = []
    by_iid: dict[str, list[dict]] = {}
    for r in rows:
        by_iid.setdefault(_s(r.get("instrument_id")), []).append(r)
    seen: set[str] = set()
    for i, res in _load(path):
        where = f"{path.name}: row {i}"
        iid, when, url = _s(res.get("instrument_id")), _s(res.get("date_enacted")), _s(res.get("evidence_url"))
        if iid in seen:
            errors.append(f"{where}: {iid} is listed twice")
            continue
        seen.add(iid)
        if (iid not in by_iid and iid not in retired) or not iid:
            errors.append(f"{where}: no restriction has instrument_id {iid!r}")
            continue
        if not _ISO.match(when):
            errors.append(f"{where}: date_enacted {when!r} must be YYYY[-MM[-DD]]")
            continue
        checked = _s(res.get("checked_on"))
        if _ISO.match(checked) and when > checked[: len(when)]:
            errors.append(f"{where}: date_enacted {when} is after the reading ({checked})")
            continue
        if not _URL.match(url):
            errors.append(f"{where}: evidence_url is required and must be http(s)")
            continue
        bad = access_error(res)
        if bad:
            errors.append(f"{where}: {bad}")
            continue
        if not is_read(res.get("access")):
            errors.append(f"{where}: access snippet never dates a record; read the source")
            continue
        clash = sorted({_s(r.get("date_enacted_iso")) for r in by_iid.get(iid, [])
                        if _s(r.get("date_enacted_iso")) and not _dates_agree(_s(r.get("date_enacted_iso")), when)})
        if clash:
            errors.append(f"{where}: {iid} is already dated {', '.join(clash)}, which the reading "
                          f"({when}) contradicts; record that as a restriction_sources.csv verdict")
            continue
        for row in by_iid.get(iid, []):
            if _s(row.get("date_enacted_iso")):
                continue
            row["date_enacted_iso"] = when
            row["date_checked_on"] = checked
            row["date_evidence_url"] = url
    return errors


def withdrawn_ids(path: Path | None = None) -> set[str]:
    """Instruments a status reading found lifted or expired: the build drops
    them, so a review row that names one is not an error."""
    return {_s(r.get("instrument_id")) for _, r in _load(path or STATUS_PATH)
            if _s(r.get("status")) in NOT_IN_FORCE}


def apply_place_overrides(datasets: dict[str, list[dict]], known, path: Path | None = None,
                          withdrawn: set[str] | frozenset = frozenset()) -> list[str]:
    """Lay reviewer counties over county_fips_all. ``known(fips) -> bool`` says
    whether a code is a 2024 county (geo.known); injected to keep this free of
    the geometry file. An override for a `withdrawn` instrument (withdrawn_ids)
    is skipped."""
    path = path or PLACE_OVERRIDE_PATH
    errors: list[str] = []
    by_iid: dict[str, list[dict]] = {}
    for entity in ("restrictions", "contested_projects"):
        for r in datasets.get(entity, []):
            by_iid.setdefault(_s(r.get("instrument_id")), []).append(r)
    seen: set[str] = set()
    for i, ov in _load(path):
        where = f"{path.name}: row {i}"
        iid, fips, url = _s(ov.get("instrument_id")), _s(ov.get("county_fips")), _s(ov.get("evidence_url"))
        checked = _s(ov.get("checked_on"))
        if iid in seen:
            errors.append(f"{where}: {iid} is listed twice")
            continue
        seen.add(iid)
        if iid in withdrawn and iid not in by_iid:
            continue
        if iid not in by_iid or not iid:
            errors.append(f"{where}: no restriction or contested project has instrument_id {iid!r}")
            continue
        if not _URL.match(url):
            errors.append(f"{where}: evidence_url is required and must be http(s)")
            continue
        codes = [f.strip() for f in fips.split(";") if f.strip()]
        bad_codes = [f for f in codes if not (re.fullmatch(r"\d{5}", f) and known(f))]
        if not codes or bad_codes:
            errors.append(f"{where}: county_fips {fips!r} is not a 2024 county")
            continue
        fips = ";".join(codes)
        if checked and not _ISO.match(checked):
            errors.append(f"{where}: checked_on {checked!r} is not YYYY[-MM[-DD]]")
            continue
        bad = access_error(ov)
        if bad:
            errors.append(f"{where}: {bad}")
            continue
        for row in by_iid[iid]:
            row["county_fips_all"] = fips
            row["county_fips_method"] = "override"
            row["placement_url"] = url
            row["placement_access"] = _s(ov.get("access"))
    return errors
