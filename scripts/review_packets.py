#!/usr/bin/env python3
"""Packets that carry a reading from one agent to the next (docs/AGENTS.md).

The agents that verify a record never pass each other free text. Each step
reads and writes a JSON packet, and this module builds, checks and reconciles
them, so the rules in docs/AGENT_REVIEW.md hold whatever an agent wrote:

  card     What the drafter gets: the published record of one item, where to
           start looking (the worklist's located_url and search_query), and
           what earlier attempts left in the review file and the log.
  draft    What the drafter returns: the document it read, how it was seen,
           the operative text quoted, a field-by-field comparison with the
           record, and its conclusion (a verdict for an instrument, the
           outcome the document supports for a project, or the status an
           instrument has today).
  blind    What the second reader gets: the card without the earlier
           attempts, plus the drafter's source URL and archived copy and the
           names of the fields it compared (check_fields). Never the
           drafter's conclusion, quote, comparison, field values or note.
  review   What the second reader returns: a packet of the draft's shape,
           from its own reading.

The packet files live under .packets/<run>/<queue>/<slug>.<kind>.json, which
is not committed (docs/AGENTS.md). The lane hook keeps a blind reviewer away
from every *.draft.json.

Packet fields (draft and review)
  packet         draft | review
  queue, key     restriction + instrument_id, outcome + source_record_id, or
                 status + instrument_id (is the instrument still in force?), or
                 date + instrument_id (when did the body adopt it?)
  agent          who read it: agent:<role>-<n> (Claude Code, YYYY-MM-DD)
  date           YYYY-MM-DD of the reading
  result         read | not_read (no copy could be opened) |
                 nothing_found (no document could be found at all)
  source_url     the document read
  access         opened | archived (with archived_url); a reading is never
                 snippet: search-index text is not a reading
  archived_url   the Internet Archive copy read, when access is archived
  source_kind    restriction, status and date: instrument | minutes | official_copy (a news
                 article locates an instrument and never verifies it);
                 outcome: those, court_record, news, or inventory (an
                 EIA-860M, USWTDB or USPVDB entry read in the file itself)
  document       what the document is, in words (title, body, date)
  relation       restriction, status and date: how the document stands to the record's
                 instrument: is (the instrument or an official copy),
                 adopts (the minutes that adopted it), amends, extends,
                 repeals, or other (a different instrument of the same body,
                 which neither confirms nor contradicts the record: a lead)
  quote          the operative text, verbatim
  fields         [{field, record, document, agrees}]: each field of the
                 record checked against the document
  verdict        restriction: confirmed | contradicts
  outcome        outcome: the contested_projects outcome the document supports
  status         status: active | extended | pending | lifted | expired, as
                 the document shows the instrument today (resolutions.py,
                 RESOLVED_STATUSES); a repeal (relation repeals) is lifted
  end_date       status: YYYY[-MM[-DD]] the instrument stopped applying
                 (required for lifted and expired, and not after the
                 reading), or a full YYYY-MM-DD current end date for an
                 active or extended instrument
  date_enacted   date: YYYY[-MM[-DD]] the body adopted the record's
                 instrument, as the instrument or the adopting minutes state it
                 (relation is or adopts; never after the reading)
  evidence_date  outcome and status: YYYY[-MM[-DD]] of the event the document
                 records (for a status, the code's currency date, the meeting
                 or the repeal)
  note           what the document says, in the reader's words, for the
                 review file; no em dash (quote the source in `quote`)
  attempts       [{url, result}]: every URL tried that could not be read,
                 with what it returned (HTTP status, challenge, egress block)

Blind cards for rows that are not reconciled by code (blind-row): the
independent second reading of a lead's triage or of a case's court record,
and the claim check of a drafted queue row or a held negative check. Each
carries the row's own columns or claimed values and the source, and never a
note, a drafter or a reviewer; `expect` gives the shape of the review packet.

County drafts (queue `county`): the county-examiner's packet, in the shape
.claude/agents/county-examiner.md gives; `check` holds its restriction rows to
the rules promote_reviewed.py applies and a negative check to
docs/COUNTY_CHECK.md section 2.

Subcommands
  card QUEUE KEY                       print the card for one item, published or quarantined
  blind CARD DRAFT                     print the blind card
  blind-row lead QUEUE_ID              a lead as parse.py queued it, for an independent triage
  blind-row queue_row QUEUE_ID         a drafted queue row's claims, without its notes
  blind-row negative_check FIPS        the county's held negative check, without note or drafter
  blind-row case SOURCE_RECORD_ID --draft DRAFT
                                       a case candidate and the court records the draft read
  check PACKET...                      check packets of any queue; exit 1 on any error
  reconcile CARD DRAFT REVIEW          compare the two readings; print JSON. A field the
                                       two read as the same value (apart from case, spacing,
                                       punctuation, thousands separators, a unit after it,
                                       or in a name field annotation set off after it) but judged
                                       differently against the record is listed in
                                       judgment_differences and the row's note, not disputed
  reconcile CARD DRAFT REVIEW --row    print the review-file row to append
                                       (exit 1 unless both readings agree and
                                       the file has no row for the key yet)
  reconcile CARD DRAFT REVIEW --log    print the verification_log.csv line

Writes nothing. The record-editor appends what --row and --log print:

  python scripts/review_packets.py reconcile C D R --row >> data/review/restriction_sources.csv
  (status_resolutions.csv for the status queue, date_resolutions.csv for date,
  outcome_resolutions.csv for outcome)
  python scripts/review_packets.py reconcile C D R --log >> data/review/verification_log.csv
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import re
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_sabin_seeds import mechanism_problems  # noqa: E402
from classify import EVENT_KINDS, INSTRUMENT_KINDS  # noqa: E402
from common import STATE_CODES  # noqa: E402
from negative_checks import family_of  # noqa: E402
from promote_reviewed import QUEUE_RESTRICTION_STATUS  # noqa: E402
from common import PROCESSED_DIR, REVIEW_DIR, read_csv  # noqa: E402
from resolutions import (  # noqa: E402
    DATE_FIELDS, DATE_PATH, NOT_IN_FORCE, OUTCOME_FIELDS, OUTCOME_PATH, RESOLVED_STATUSES, RESTRICTION_FIELDS,
    RESTRICTION_PATH, STATUS_FIELDS, STATUS_PATH, VERDICTS, access_error,
)
from verification_batch import LOG, LOG_FIELDS  # noqa: E402

QUEUE_PATH = REVIEW_DIR / "queue.csv"
CANDIDATES_PATH = REVIEW_DIR / "cases_candidates.csv"
NEGATIVE_PATH = REVIEW_DIR / "negative_checks.csv"

OUTCOMES = {"blocked_confirmed", "blocked_unverified", "restricted_conditional", "advanced_confirmed",
            "advanced_unverified", "pending"}
RESULTS = ("read", "not_read", "nothing_found")
RELATIONS = ("is", "adopts", "amends", "extends", "repeals", "other")
LOG_FOR_RESULT = {"read": "written", "not_read": "not_read", "nothing_found": "nothing_found"}
EMDASH = "—"
_URL = re.compile(r"^https?://[^\s/]+\.[^\s]+$")
_DAY = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_PARTIAL = re.compile(r"^\d{4}(-\d{2}(-\d{2})?)?$")
_AGENT = re.compile(r"^agent:[a-z0-9]+(?:-[a-z0-9]+)* \(Claude Code, \d{4}-\d{2}-\d{2}\)$")
MIN_QUOTE = 20

QUEUES = {
    "restriction": {
        "key": "instrument_id",
        "entity": "restrictions",
        "records": PROCESSED_DIR / "restrictions.csv",
        "worklist": REVIEW_DIR / "restriction_worklist.csv",
        "review_file": RESTRICTION_PATH,
        "review_fields": RESTRICTION_FIELDS,
        # Columns of the published rows the card carries (one value per column,
        # technology rows joined).
        "record": ["instrument_id", "state", "jurisdiction", "jurisdiction_type", "technology",
                   "restriction_type", "status", "date_enacted_iso", "current_end_date_iso", "date_text",
                   "mechanisms", "severity_score", "severity_basis", "scope", "description",
                   "long_description", "legal_basis", "source", "source_url", "primary_source_url",
                   "primary_source_access", "evidence_level", "verification", "currency", "status_as_of"],
        "work": ["tier", "flags", "county_impact", "located_url", "search_query"],
        "kinds": INSTRUMENT_KINDS,
    },
    # Whether an instrument is still in force today: the same records, read for
    # the instrument's current standing (the body's current code, or the
    # minutes that extended, amended or repealed it) rather than its terms.
    "status": {
        "key": "instrument_id",
        "entity": "restrictions",
        "records": PROCESSED_DIR / "restrictions.csv",
        "worklist": REVIEW_DIR / "restriction_worklist.csv",
        "review_file": STATUS_PATH,
        "review_fields": STATUS_FIELDS,
        "record": ["instrument_id", "state", "jurisdiction", "jurisdiction_type", "technology",
                   "restriction_type", "status", "date_enacted_iso", "current_end_date_iso", "date_text",
                   "mechanisms", "severity_score", "description", "legal_basis", "source", "source_url",
                   "primary_source_url", "verification", "currency", "status_as_of"],
        "work": ["tier", "flags", "county_impact", "located_url", "search_query"],
        "kinds": INSTRUMENT_KINDS,
    },
    # When the body adopted an instrument the record carries no date for: the
    # same records, read for the adoption date in the instrument itself or the
    # minutes that adopted it.
    "date": {
        "key": "instrument_id",
        "entity": "restrictions",
        "records": PROCESSED_DIR / "restrictions.csv",
        "worklist": REVIEW_DIR / "restriction_worklist.csv",
        "review_file": DATE_PATH,
        "review_fields": DATE_FIELDS,
        "record": ["instrument_id", "state", "jurisdiction", "jurisdiction_type", "technology",
                   "restriction_type", "status", "date_enacted_iso", "date_text", "mechanisms",
                   "severity_score", "description", "legal_basis", "source", "source_url", "ordinance_url",
                   "primary_source_url", "verification"],
        "work": ["tier", "flags", "county_impact", "located_url", "search_query"],
        "kinds": INSTRUMENT_KINDS,
    },
    "outcome": {
        "key": "source_record_id",
        "entity": "contested_projects",
        "records": PROCESSED_DIR / "contested_projects.csv",
        "worklist": REVIEW_DIR / "outcome_worklist.csv",
        "review_file": OUTCOME_PATH,
        "review_fields": OUTCOME_FIELDS,
        "record": ["source_record_id", "state", "county", "municipality", "project_name", "technology",
                   "capacity_mw", "outcome", "finality_evidence", "status", "has_litigation",
                   "opposition_type", "event_date_text", "description", "long_description", "source",
                   "source_url", "facility_name", "facility_status", "facility_note", "facility_conflict"],
        "work": ["tier", "what_would_confirm", "decision_language", "recheck", "located_url", "search_query",
                 "queue_conflict"],
        # A federal plant inventory entry (EIA-860M, USWTDB, USPVDB) read in the
        # file itself shows what became of a plant (README, "Federal plant
        # inventories"); outcome_resolutions.csv has no source_kind column.
        "kinds": EVENT_KINDS + ("inventory",),
    },
}


# The field that carries each queue's conclusion.
CONCLUSION = {"restriction": "verdict", "outcome": "outcome", "status": "status", "date": "date_enacted"}
# Record fields that reconcile already compares through each reading's own conclusion and dates.
# An end date is compared only when both readings give one (a blank agrees with any date).
CONCLUSION_FIELDS = {"restriction": set(), "outcome": {"outcome", "event_date_text"}, "status": {"status"},
                     "date": {"date_enacted_iso", "date_text", "date_enacted"}}
# The relations that can date an instrument: the instrument itself, or the minutes that adopted it.
DATING_RELATIONS = ("is", "adopts")
END_DATE_FIELDS = {"end_date", "current_end_date_iso"}


def _s(v) -> str:
    return "" if v is None else str(v).strip()


def slug(key: str) -> str:
    """A file name for a key: instrument ids carry ':' and '/'."""
    return re.sub(r"[^A-Za-z0-9._-]+", "_", key).strip("_") or "item"


# ── Cards ────────────────────────────────────────────────────────────────────

def _join(rows: list[dict], col: str) -> str:
    vals = list(dict.fromkeys(_s(r.get(col)) for r in rows if _s(r.get(col))))
    return "; ".join(vals)


def build_card(queue: str, key: str, records: list[dict], worklist: list[dict],
               review_rows: list[dict], log_rows: list[dict], held: list[dict] | None = None) -> dict:
    """held: the build's quarantined records (quarantine.json). A record the QC
    gate holds back is not published, and is often the one that most needs a
    reading (a contradicted status, for one); its card says why it is held."""
    spec = QUEUES[queue]
    kcol = spec["key"]
    mine = [r for r in records if _s(r.get(kcol)) == key]
    quarantined = []
    if not mine:
        mine = [r for r in held or [] if r.get("entity") == spec["entity"] and _s(r.get(kcol)) == key]
        quarantined = sorted({_s(i.get("code")) for r in mine for i in r.get("qc_issues") or []} - {""})
    if not mine:
        raise ValueError(f"no published or quarantined {queue} record has {kcol} {key!r}")
    record = {c: _join(mine, c) for c in spec["record"] if _join(mine, c)}
    work = next((w for w in worklist if _s(w.get(kcol)) == key), {})
    return {
        "packet": "card",
        "queue": queue,
        "key": key,
        "slug": slug(key),
        "record": record,
        "rows": len(mine),
        **({"quarantined": quarantined} if quarantined else {}),
        "worklist": {c: _s(work.get(c)) for c in spec["work"] if _s(work.get(c))},
        "prior": {
            "review_rows": [{k: v for k, v in r.items() if _s(v)} for r in review_rows
                            if _s(r.get(kcol)) == key],
            "log": [r for r in log_rows if _s(r.get("queue")) == queue and _s(r.get("key")) == key],
        },
        "review_file": str(spec["review_file"].relative_to(spec["review_file"].parents[2])),
        "source_kinds": list(spec["kinds"]),
    }


def blind_card(card: dict, draft: dict) -> dict:
    """The card a second reader gets: no earlier attempts (they live in
    data/review/), and of the draft only the document's address and the names
    of the fields it compared, so both readings check the same fields."""
    if _s(draft.get("result")) != "read":
        raise ValueError("the draft read nothing, so there is nothing to read a second time; log it as "
                         f"{LOG_FOR_RESULT.get(_s(draft.get('result')), 'not_read')}")
    if (card.get("queue"), card.get("key")) != (draft.get("queue"), draft.get("key")):
        raise ValueError("the card and the draft are for different items")
    return {
        "packet": "blind",
        "queue": card["queue"],
        "key": card["key"],
        "slug": card.get("slug") or slug(card["key"]),
        "record": card.get("record", {}),
        "worklist": {k: v for k, v in card.get("worklist", {}).items() if k != "located_url"},
        "source_url": _s(draft.get("source_url")),
        "archived_url": _s(draft.get("archived_url")),
        "source_kinds": card.get("source_kinds", []),
        "check_fields": sorted({_s(f.get("field")) for f in draft.get("fields") or []} - {""}),
    }


_ATTEMPTS = [{"url": "", "result": ""}]
EXPECT = {
    "lead": {"result": "read | not_read", "decision": "pending | rejected | duplicate", "on_topic": "true | false",
             "placed": "true | false", "duplicate_of": "", "access": "opened | archived | snippet",
             "archived_url": "", "source_kind": "", "set": {"<column>": "<the value the source states>"},
             "quote": "", "note": "", "attempts": _ATTEMPTS},
    "case": {"result": "read | not_read | nothing_found",
             "cases": [{"case_name": "", "court": "", "court_level": "", "docket_number": "", "case_status": "",
                        "case_source_url": "", "access": "opened | archived", "archived_url": "", "document": "",
                        "quote": ""}],
             "fields": [{"field": "", "record": "", "document": "", "agrees": "true | false"}],
             "note": "", "attempts": _ATTEMPTS},
    "claim": {"result": "read | not_read", "verdict": "confirmed | contradicts | unverifiable",
              "fields": [{"field": "", "claimed": "", "document": "", "agrees": "true | false"}],
              "source_url": "", "access": "opened | archived", "archived_url": "", "quote": "", "note": "",
              "attempts": _ATTEMPTS},
}
# Never in a blind card: who drafted or reviewed a row, and what they wrote.
HIDDEN = {"reviewer_notes", "note", "drafted_by", "reviewer", "review_status", "raw_path"}
CASE_RECORD = ("state", "project_name", "technology", "source_record_id", "linked_entity", "outcome",
               "event_date_text", "litigation_context")


def _blind(queue: str, key: str, body: dict, expect: str) -> dict:
    return {"packet": "blind", "queue": queue, "key": key, "slug": slug(key), **body,
            "expect": {"packet": "review", "queue": queue, "key": key, "agent": "", "date": "",
                       **EXPECT[expect]}}


def blind_row(kind: str, key: str, queue_rows: list[dict], candidate_rows: list[dict],
              negative_rows: list[dict], draft: dict | None = None) -> dict:
    if kind in ("lead", "queue_row"):
        row = next((r for r in queue_rows if _s(r.get("queue_id")) == key), None)
        if row is None:
            raise ValueError(f"no queue row has queue_id {key!r}")
        status = _s(row.get("review_status"))
        if kind == "lead":
            if status != "lead":
                raise ValueError(f"{key} is {status}, not an untriaged lead")
            # A harvested lead (parse.py sets raw_path) carries parse.py's notes on
            # how it was found and placed; no reviewer has written in them yet. A
            # hand-queued lead's notes were written by whoever read it first, so
            # they stay out of the second reader's card.
            harvested = bool(_s(row.get("raw_path")))
            record = {k: v for k, v in row.items() if _s(v) and k != "raw_path"
                      and (harvested or k != "reviewer_notes")}
            body = {"record": record, "source_url": _s(row.get("source_url"))}
            if not harvested and _s(row.get("reviewer_notes")):
                body["notes_withheld"] = "queued by hand: its notes record an earlier reading and are left out"
            return _blind("lead", key, body, "lead")
        claim = {k: v for k, v in row.items() if _s(v) and k not in HIDDEN}
        return _blind("queue_row", key, {"claim": claim, "source_url": _s(row.get("source_url")),
                                         "archived_url": _s(row.get("archived_url"))}, "claim")
    if kind == "negative_check":
        held = [r for r in negative_rows if _s(r.get("county_fips")) == key
                and _s(r.get("drafted_by")) and not _s(r.get("reviewer"))]
        if not held:
            raise ValueError(f"no held negative check (drafted, not reviewed) for county {key}")
        row = max(held, key=lambda r: _s(r.get("checked_on")))
        claim = {k: v for k, v in row.items() if _s(v) and k not in HIDDEN}
        return _blind("negative_check", key, {"claim": claim}, "claim")
    if kind == "case":
        rows = [r for r in candidate_rows if _s(r.get("source_record_id")) == key]
        if not rows:
            raise ValueError(f"no case candidate has source_record_id {key!r}")
        if not draft or (_s(draft.get("queue")), _s(draft.get("key"))) != ("case", key):
            raise ValueError("a case's blind card needs the case-researcher's draft for the same key (--draft)")
        urls = [_s(c.get("case_source_url")) for c in draft.get("cases") or [] if _s(c.get("case_source_url"))]
        if not urls:
            raise ValueError("the draft names no court record, so there is nothing to read a second time")
        record = {c: _s(rows[0].get(c)) for c in CASE_RECORD if _s(rows[0].get(c))}
        return _blind("case", key, {"record": record, "source_urls": urls}, "case")
    raise ValueError(f"blind-row kind {kind!r} must be lead, queue_row, negative_check or case")


# ── Checks ───────────────────────────────────────────────────────────────────

# Queues that reconcile does not compare: the blind-row queues (cards and
# EXPECT shapes above) and the county-examiner's `county` drafts, whose rows
# the record-editor writes once a second reader has checked them.
ROW_QUEUES = ("lead", "queue_row", "negative_check", "case", "county", "brief")
_FIPS = re.compile(r"^\d{5}$")
_END = re.compile(r"^\d{4}-\d{2}(-\d{2})?$")
CLAIM_VERDICTS = ("confirmed", "contradicts", "unverifiable")
LEAD_DECISIONS = ("pending", "rejected", "duplicate")
# What a triage judged from the headline alone may correct (lead-triager).
HEADLINE_COLUMNS = {"state", "county", "municipality", "entity_type", "technology"}


def _note_errors(item: dict, where: str = "") -> list[str]:
    note = _s(item.get("note"))
    if not note:
        return [f"{where}note is required: what the document says, or what was searched"]
    if EMDASH in note:
        return [f"{where}note has an em dash; use a comma, colon or parentheses (quote the source in `quote`)"]
    return []


def _attempt_errors(item: dict, where: str = "") -> tuple[list[str], list]:
    attempts = item.get("attempts") or []
    if not isinstance(attempts, list) or any(
            not isinstance(a, dict) or not _s(a.get("url")) or not _s(a.get("result")) for a in attempts):
        return [f"{where}attempts must be a list of {{url, result}}"], []
    return [], attempts


def _reading_errors(item: dict, where: str = "") -> list[str]:
    """A document that was read: its http(s) address and how it was seen."""
    errors = []
    if not _URL.match(_s(item.get("source_url"))):
        errors.append(f"{where}source_url must be the http(s) address of the document read")
    if _s(item.get("access")) == "snippet":
        errors.append(f"{where}access snippet is not a reading: search-index text never verifies anything; "
                      "use result not_read and list the attempts")
    else:
        bad = access_error(item)
        if bad:
            errors.append(where + bad)
    return errors


def _check_claim(p: dict) -> list[str]:
    """A claim check of a drafted queue row or a held negative check."""
    errors = _note_errors(p)
    errs, attempts = _attempt_errors(p)
    errors += errs
    result, verdict = _s(p.get("result")), _s(p.get("verdict"))
    if result not in ("read", "not_read"):
        return errors + [f"result {result!r} must be read or not_read"]
    if verdict not in CLAIM_VERDICTS:
        return errors + [f"verdict {verdict!r} must be one of {', '.join(CLAIM_VERDICTS)}"]
    if result == "not_read":
        if verdict != "unverifiable":
            errors.append(f"verdict {verdict} but nothing was read; a source that cannot be read is unverifiable")
        if not attempts:
            errors.append("result not_read needs attempts: every URL tried and what it returned")
        return errors
    errors += _reading_errors(p)
    if verdict == "unverifiable":
        return errors
    if len(_s(p.get("quote"))) < MIN_QUOTE:
        errors.append("quote is required: the operative text, verbatim")
    fields = p.get("fields") or []
    if not isinstance(fields, list) or not fields or any(
            not isinstance(f, dict) or not _s(f.get("field")) or not isinstance(f.get("agrees"), bool)
            for f in fields):
        return errors + ["fields must list at least one {field, claimed, document, agrees (true or false)}"]
    disagreements = [_s(f.get("field")) for f in fields if f.get("agrees") is False]
    if verdict == "confirmed" and disagreements:
        errors.append(f"verdict confirmed but fields disagree ({', '.join(disagreements)}): that is contradicts")
    elif verdict == "contradicts" and not disagreements:
        errors.append("verdict contradicts names no field that disagrees")
    return errors


def _check_lead(item: dict, where: str = "") -> list[str]:
    """One lead's triage: a draft batch item (read true or false) or a
    blind-row review (result read or not_read)."""
    errors = _note_errors(item, where)
    errs, _ = _attempt_errors(item, where)
    errors += errs
    decision = _s(item.get("decision"))
    if decision not in LEAD_DECISIONS:
        return errors + [f"{where}decision {decision!r} must be one of {', '.join(LEAD_DECISIONS)}"]
    on_topic, placed = item.get("on_topic"), item.get("placed")
    if not isinstance(on_topic, bool) or not isinstance(placed, bool):
        return errors + [f"{where}on_topic and placed must be true or false"]
    if decision == "pending" and not (on_topic and placed):
        errors.append(f"{where}decision pending needs a lead that is on topic and placed")
    if decision == "rejected" and on_topic and placed:
        errors.append(f"{where}decision rejected, but the lead is on topic and placed: say which it is not")
    if decision == "duplicate" and not _s(item.get("duplicate_of")):
        errors.append(f"{where}decision duplicate needs duplicate_of: the queue_id or record it repeats")
    read = item.get("read") is True or _s(item.get("result")) == "read"
    access = _s(item.get("access"))
    bad = access_error(item)
    if bad:
        errors.append(where + bad)
    elif read and access == "snippet":
        errors.append(f"{where}read, but access snippet: a source that was read is opened or archived")
    elif not read and access in ("opened", "archived"):
        errors.append(f"{where}access {access} for a source that was not read")
    if item.get("set"):
        if not isinstance(item["set"], dict):
            return errors + [f"{where}set must map each column to change to the value the source states"]
        beyond = sorted(set(item["set"]) - HEADLINE_COLUMNS)
        if not read and beyond:
            errors.append(f"{where}set {', '.join(beyond)} from a source that was not read: a headline "
                          f"supports only {', '.join(sorted(HEADLINE_COLUMNS))}")
        if not _s(item.get("quote")) or (read and len(_s(item.get("quote"))) < MIN_QUOTE):
            errors.append(f"{where}set needs quote: the sentences each value rests on, verbatim")
    return errors


def _check_case(p: dict) -> list[str]:
    """A case-researcher's reading or its blind second reading."""
    errors = _note_errors(p)
    errs, attempts = _attempt_errors(p)
    errors += errs
    result = _s(p.get("result"))
    if result not in RESULTS:
        return errors + [f"result {result!r} must be one of {', '.join(RESULTS)}"]
    cases = p.get("cases") or []
    if result != "read":
        if cases:
            errors.append(f"cases are named but the result is {result}; a case needs a court record that was read")
        if result == "not_read" and not attempts:
            errors.append("result not_read needs attempts: every URL tried and what it returned")
        return errors
    if not isinstance(cases, list) or not cases:
        return errors + ["result read needs cases: each case the court record names"]
    for i, c in enumerate(cases, start=1):
        where = f"cases[{i}]: "
        if not isinstance(c, dict):
            errors.append(f"{where}must be an object")
            continue
        missing = [f for f in ("case_name", "court", "court_level") if not _s(c.get(f))]
        if missing:
            errors.append(f"{where}missing {', '.join(missing)}")
        errors += _reading_errors({**c, "source_url": c.get("case_source_url")}, where)
        if len(_s(c.get("quote"))) < MIN_QUOTE:
            errors.append(f"{where}quote is required: the lines that name the case, court and disposition")
    return errors


def _check_brief(p: dict) -> list[str]:
    """A county brief's draft (brief-drafter) or its claim check
    (blind-reviewer). The text itself is checked against the county's fact
    sheet by scripts/county_briefs.py accept (brief_core.check)."""
    errors = _note_errors(p)
    if not re.fullmatch(r"[0-9a-f]{64}", _s(p.get("facts_digest"))):
        errors.append("facts_digest is required: the digest on the card the brief was drafted from")
    if _s(p.get("packet")) == "draft":
        head = p.get("headline")
        if not isinstance(head, list) or not head or any(
                not isinstance(b, dict) or not _s(b.get("text")) or not b.get("facts") for b in head):
            errors.append("headline must list bullets, each {text, facts: [fact ids]}")
        secs = p.get("sections")
        if not isinstance(secs, dict) or any(
                not isinstance(v, dict) or not _s(v.get("text")) or not v.get("facts") for v in secs.values()):
            errors.append("sections must map each section id to {text, facts: [fact ids]}")
        return errors
    verdict = _s(p.get("verdict"))
    if verdict not in ("confirmed", "contradicts"):
        return errors + [f"verdict {verdict!r} must be confirmed or contradicts"]
    items = p.get("items") or []
    if not isinstance(items, list) or not items or any(
            not isinstance(i, dict) or not _s(i.get("where")) or not isinstance(i.get("supported"), bool)
            for i in items):
        return errors + ["items must list each bullet and section line: {where, supported (true or false), problem}"]
    bad = [_s(i["where"]) for i in items if i["supported"] is False]
    for i in items:
        if i["supported"] is False and not _s(i.get("problem")):
            errors.append(f"{_s(i['where'])}: unsupported needs a problem: what the cited facts do not say")
    if verdict == "confirmed" and bad:
        errors.append(f"verdict confirmed but items are unsupported ({', '.join(bad)}): that is contradicts")
    elif verdict == "contradicts" and not bad:
        errors.append("verdict contradicts names no unsupported item")
    return errors


def _check_county(p: dict) -> tuple[list[str], list[str]]:
    """A county-examiner draft (docs/COUNTY_CHECK.md): restriction rows from an
    instrument that was read, a negative check only when every government was
    covered with primary law and proceedings opened, or leads."""
    errors, warnings = _note_errors(p), []
    errs, _ = _attempt_errors(p)
    errors += errs
    if not _FIPS.match(_s(p.get("key"))):
        errors.append(f"key {p.get('key')!r} must be the county's five-digit FIPS code")
    if _s(p.get("state")) not in STATE_CODES:
        errors.append(f"state {p.get('state')!r} must be a two-letter state code")
    if not _s(p.get("county")) or not _s(p.get("governments_checked")):
        errors.append("county and governments_checked are required: every government that zones land there")
    sources = p.get("sources_checked") or []
    if not isinstance(sources, list) or any(not isinstance(x, dict) or not _s(x.get("entry"))
                                             or not isinstance(x.get("opened"), bool) for x in sources):
        errors.append("sources_checked must be a list of {entry, opened (true or false)}")
        sources = []
    uncovered = p.get("governments_not_covered") or []
    if not isinstance(uncovered, list) or any(not isinstance(g, dict) or not _s(g.get("name"))
                                               or not _s(g.get("why")) for g in uncovered):
        errors.append("governments_not_covered must be a list of {name, why}")
    leads = p.get("leads") or []
    if not isinstance(leads, list) or any(not isinstance(x, dict) or not _s(x.get("what")) for x in leads):
        errors.append("leads must be a list of {what, urls}")
        leads = []
    rows = p.get("restrictions") or []
    if not isinstance(rows, list):
        errors.append("restrictions must be a list of queue rows")
        rows = []
    for i, r in enumerate(rows, start=1):
        where = f"restrictions[{i}]: "
        if not isinstance(r, dict):
            errors.append(f"{where}must be an object")
            continue
        if _s(r.get("entity_type")) != "restriction":
            errors.append(f"{where}entity_type must be restriction")
        mechanisms = [x.strip() for x in _s(r.get("mechanisms")).split(";") if x.strip()]
        techs = [t.strip() for t in re.split(r"[;,]", _s(r.get("technology"))) if t.strip()]
        if not mechanisms:
            errors.append(f"{where}mechanisms must list MECHANISM_TYPE names separated by semicolons")
        errors += [where + e for e in mechanism_problems(mechanisms, techs)]
        if _s(r.get("status")) not in QUEUE_RESTRICTION_STATUS:
            errors.append(f"{where}status {r.get('status')!r} must be one of {', '.join(QUEUE_RESTRICTION_STATUS)}")
        end = _s(r.get("end_date"))
        if end and not _END.match(end):
            errors.append(f"{where}end_date {end!r} must be YYYY-MM or YYYY-MM-DD")
        if _s(r.get("adopted_date")) and not _PARTIAL.match(_s(r.get("adopted_date"))):
            errors.append(f"{where}adopted_date {r.get('adopted_date')!r} must be YYYY[-MM[-DD]]")
        errors += _reading_errors(r, where)
        if _s(r.get("source_kind")) not in INSTRUMENT_KINDS:
            errors.append(f"{where}source_kind must be one of {', '.join(INSTRUMENT_KINDS)}: a restriction "
                          "rests on the instrument, its minutes or an official copy")
        if len(_s(r.get("evidence_text"))) < MIN_QUOTE:
            errors.append(f"{where}evidence_text is required: the operative text, verbatim")
        if _s(r.get("severity_score")):
            errors.append(f"{where}severity_score is typed: the build computes it")
    check = p.get("negative_check")
    if check:
        if not isinstance(check, dict) or _s(check.get("scope")) not in ("restrictions", "projects", "both") \
                or _s(check.get("result")) != "none_found" or not _s(check.get("note")):
            errors.append("negative_check must be {scope: restrictions | projects | both, result: none_found, note}")
        else:
            if uncovered:
                errors.append("a negative check with governments not covered: COUNTY_CHECK.md section 2 needs "
                              "every government that zones; record leads instead")
            if rows and _s(check.get("scope")) in ("restrictions", "both"):
                errors.append("a negative check for restrictions alongside drafted restrictions")
            opened = {family_of(_s(x.get("entry"))) for x in sources if x.get("opened")}
            missing = [f for f in ("primary_law", "proceeding") if f not in opened]
            if missing:
                errors.append(f"a negative check needs opened {' and '.join(missing)} sources (COUNTY_CHECK.md "
                              "section 2); search results alone are never enough")
            if not any(_s(x.get("entry")).lower().startswith("news search") for x in sources):
                warnings.append("no news search in sources_checked")
    if not rows and not check and not leads:
        errors.append("the draft concludes nothing: draft restrictions, a negative check, or leads")
    return errors, warnings


def check_packet(p: dict, today: date | None = None) -> tuple[list[str], list[str]]:
    """(errors, warnings) for a draft or review packet."""
    today = today or date.today()
    errors: list[str] = []
    warnings: list[str] = []
    kind, queue, key = _s(p.get("packet")), _s(p.get("queue")), _s(p.get("key"))
    if kind not in ("draft", "review"):
        errors.append(f"packet {kind!r} must be draft or review")
    if queue not in QUEUES and queue not in ROW_QUEUES:
        return errors + [f"queue {queue!r} must be one of {', '.join([*QUEUES, *ROW_QUEUES])}"], warnings
    batch = queue == "lead" and "leads" in p
    if not key and not batch:
        errors.append("key is required")
    agent = _s(p.get("agent"))
    if not agent:
        errors.append("agent is required: who read it")
    elif agent.startswith("agent:") and not _AGENT.match(agent):
        errors.append(f"agent {agent!r} must read agent:<role>-<n> (Claude Code, YYYY-MM-DD)")
    when = _s(p.get("date"))
    if not _DAY.match(when):
        errors.append(f"date {when!r} must be YYYY-MM-DD")
    elif date.fromisoformat(when) > today:
        errors.append(f"date {when} is after today")
    if queue in ROW_QUEUES:
        if batch:
            leads = p.get("leads")
            if not isinstance(leads, list) or not leads:
                return errors + ["leads must list at least one triaged lead"], warnings
            for i, item in enumerate(leads, start=1):
                if not isinstance(item, dict):
                    errors.append(f"leads[{i}]: must be an object")
                    continue
                where = f"leads[{i}] {_s(item.get('queue_id')) or '(no queue_id)'}: "
                if not _s(item.get("queue_id")):
                    errors.append(f"{where}queue_id is required")
                errors += _check_lead(item, where)
        elif queue == "lead":
            errors += _check_lead(p)
        elif queue == "case":
            errors += _check_case(p)
        elif queue == "brief":
            errors += _check_brief(p)
        elif queue == "county":
            errs, warns = _check_county(p)
            errors += errs
            warnings += warns
        else:
            errors += _check_claim(p)
        return errors, warnings
    result = _s(p.get("result"))
    if result not in RESULTS:
        return errors + [f"result {result!r} must be one of {', '.join(RESULTS)}"], warnings
    errors += _note_errors(p)
    errs, attempts = _attempt_errors(p)
    errors += errs
    conclusion = CONCLUSION[queue]

    if result != "read":
        if _s(p.get(conclusion)):
            errors.append(f"{conclusion} is set but nothing was read; a conclusion needs a reading")
        if _s(p.get("access")) in ("opened", "archived"):
            errors.append(f"access {p.get('access')} with result {result}: say read, or say how it failed")
        if result == "not_read" and not attempts:
            errors.append("result not_read needs attempts: every URL tried and what it returned")
        return errors, warnings

    errors += _reading_errors(p)
    kind_of = _s(p.get("source_kind"))
    if kind_of not in QUEUES[queue]["kinds"]:
        why = ("a news article or tracker locates an instrument but never verifies it"
               if queue in ("restriction", "status", "date") else
               "an outcome rests on an official record, a court record, news or a plant inventory")
        errors.append(f"source_kind {kind_of!r} must be one of {', '.join(QUEUES[queue]['kinds'])}: {why}")
    if len(_s(p.get("quote"))) < MIN_QUOTE:
        errors.append("quote is required: the operative text, verbatim")
    if not _s(p.get("document")):
        errors.append("document is required: what was read (title, body, date)")
    fields = p.get("fields") or []
    if not isinstance(fields, list) or not fields or any(
            not isinstance(f, dict) or not _s(f.get("field")) or not isinstance(f.get("agrees"), bool)
            for f in fields):
        errors.append("fields must list at least one {field, record, document, agrees (true or false)}")
        fields = []
    disagreements = [_s(f.get("field")) for f in fields if f.get("agrees") is False]

    if queue in ("restriction", "status", "date"):
        relation = _s(p.get("relation"))
        if relation not in RELATIONS:
            errors.append(f"relation {relation!r} must be one of {', '.join(RELATIONS)}: is the document the "
                          "record's instrument, the minutes that adopted it, or one that amends, extends or "
                          "repeals it?")
        elif relation == "other":
            errors.append("relation other: a different instrument neither confirms nor contradicts the record; "
                          "put it in leads, keep looking for the record's own instrument, and if it cannot be "
                          "found return nothing_found")
    if queue == "date":
        when_enacted = _s(p.get("date_enacted"))
        if _s(p.get("relation")) in RELATIONS and _s(p.get("relation")) not in DATING_RELATIONS + ("other",):
            errors.append(f"relation {p.get('relation')}: a document that amends, extends or repeals the instrument "
                          "dates that later act, not the adoption; find the instrument or the minutes that adopted it")
        if not _PARTIAL.match(when_enacted):
            errors.append(f"date_enacted {when_enacted!r} must be YYYY[-MM[-DD]]: the date the body adopted the "
                          "instrument, as the document states it")
        elif _DAY.match(when) and when_enacted > when[: len(when_enacted)]:
            errors.append(f"date_enacted {when_enacted} is after the reading ({when})")
    elif queue == "status":
        status, end, ev = _s(p.get("status")), _s(p.get("end_date")), _s(p.get("evidence_date"))
        if status not in RESOLVED_STATUSES:
            errors.append(f"status {status!r} must be one of {', '.join(RESOLVED_STATUSES)}")
        elif status in NOT_IN_FORCE and not end:
            errors.append(f"status {status} needs end_date: the date the instrument stopped applying")
        elif _s(p.get("relation")) == "repeals" and status != "lifted":
            errors.append(f"relation repeals with status {status}: a repealed instrument is lifted")
        if end and not _PARTIAL.match(end):
            errors.append(f"end_date {end!r} must be YYYY[-MM[-DD]]")
        elif end and status in RESOLVED_STATUSES and status not in NOT_IN_FORCE and not _DAY.match(end):
            errors.append(f"end_date {end!r}: an {status} instrument's end date must be a full YYYY-MM-DD "
                          "(or blank when the document gives none), so the build can tell when it passes")
        elif end and status in NOT_IN_FORCE and _DAY.match(when) and end > when[: len(end)]:
            errors.append(f"end_date {end} is after the reading ({when}): an instrument that still applies "
                          "is active until then, with that end_date")
        if not _PARTIAL.match(ev):
            errors.append(f"evidence_date {ev!r} must be YYYY[-MM[-DD]]: the date of the document that shows "
                          "the status (the code's currency date, the meeting, the repeal)")
    elif queue == "restriction":
        verdict = _s(p.get("verdict"))
        if verdict not in VERDICTS:
            errors.append(f"verdict {verdict!r} must be one of {', '.join(sorted(VERDICTS))}")
        elif verdict == "confirmed" and disagreements:
            errors.append(f"verdict confirmed but fields disagree ({', '.join(disagreements)}): that is contradicts")
        elif verdict == "contradicts" and not disagreements:
            errors.append("verdict contradicts names no field that disagrees")
    else:
        outcome = _s(p.get("outcome"))
        if outcome not in OUTCOMES:
            errors.append(f"outcome {outcome!r} must be one of {', '.join(sorted(OUTCOMES))}")
        elif outcome.endswith("_unverified"):
            warnings.append(f"outcome {outcome} from a document that was read: is it {outcome[:-11]}_confirmed?")
        ev = _s(p.get("evidence_date"))
        if not _PARTIAL.match(ev):
            errors.append(f"evidence_date {ev!r} must be YYYY[-MM[-DD]]: the date of the event the document records")
    return errors, warnings


def _dates_agree(a: str, b: str) -> bool:
    return not a or not b or a.startswith(b) or b.startswith(a)


# ── Reconcile ────────────────────────────────────────────────────────────────

def _one_line(text: str) -> str:
    return re.sub(r"\s+", " ", _s(text))


# Words, numbers (sign and decimal point kept) and the symbols that change a value's meaning.
_TOKEN = re.compile(r"(?<![\w.])[-+]?(?:\d+(?:\.\d+)?|\.\d+)|[a-z0-9]+|[<>≤≥=%§$/~²]")
# Words that may follow a value without changing it ("297" and "297 MW nameplate").
# One unit at most, plus "nameplate"; units of another size (kW, GW, MWh, m) are a different value.
_UNIT_WORDS = {"mw", "mwac", "mwdc", "megawatt", "megawatts", "ft", "feet", "foot", "mi", "mile", "miles",
               "acre", "acres"}
# In a name field more may follow, set off by punctuation ("Jacumba Valley Ranch (JVR) Energy Park,
# BayWa r.e., 127 MW"), unless it includes a word that can change what the name refers to.
_CHANGE_WORDS = {
    "not", "no", "non", "never", "none", "nothing", "neither", "nor", "without", "except", "excluding",
    "excluded", "exclude", "excludes", "but", "until", "unless", "only", "formerly", "previously",
    "renamed", "replaced", "superseded", "withdrawn", "cancelled", "canceled", "phase", "unit", "expansion",
    "extension", "ii", "iii", "iv",
}


def _words(text: str) -> list[str]:
    """A document value as tokens: lowercase, thousands separators and other punctuation dropped."""
    return _TOKEN.findall(re.sub(r"(?<=\d),(?=\d{3})", "", _s(text).lower().replace("\u2212", "-").replace("\u2013", "-")))


def _same_value(a: str, b: str, field: str = "") -> bool:
    """Two readings of one document value that differ only in formatting: the same tokens, or the
    tokens of one followed by one unit word ("297" and "297 MW nameplate"). In a name field the
    added words may be any annotation set off by punctuation that includes none that can change
    what the name refers to ("no", "except", "phase"). An empty value matches only another
    empty value."""
    ra, rb = _one_line(a).strip(), _one_line(b).strip()
    if not ra or not rb:
        return ra == rb
    wa, wb = _words(a), _words(b)
    if not wa or not wb:
        return ra == rb
    short, long_ = sorted((wa, wb), key=len)
    if long_[:len(short)] != short:
        return False
    added = long_[len(short):]
    if not added or (set(added) <= _UNIT_WORDS | {"nameplate"}
                     and sum(w in _UNIT_WORDS for w in long_) <= 1):
        return True
    if not (field == "name" or field.endswith("_name")) or _CHANGE_WORDS & set(added):
        return False
    # The annotation must be set off from the name: "Stony Creek Wind Farm, Wyoming County" annotates,
    # "Stony Creek Wind Farm Phase 2" or "Big Sky Solar Storage" names something else.
    longer = re.sub(r"(?<=\d),(?=\d{3})", "", _s(a if len(wa) > len(wb) else b).lower())
    head = re.match(r"\W*" + r"\W+".join(map(re.escape, short)), longer)
    return bool(head) and bool(re.match(r"\s*[)\]]?\s*[,;:(]", longer[head.end():]))


def _same_text(a: str, b: str) -> bool:
    return _one_line(a).strip().casefold() == _one_line(b).strip().casefold()


def _matches(f: dict) -> str:
    return "matches the record" if f.get("agrees") else "differs from the record"


def _attempts(p: dict) -> str:
    return "; ".join(f"{_s(a.get('url'))} ({_s(a.get('result'))})" for a in p.get("attempts") or [])


def reconcile(card: dict, draft: dict, review: dict, existing: list[dict] | None = None,
              today: date | None = None) -> dict:
    """Compare two readings. Returns {result, differences, errors, row, log}.
    result is written, not_read, nothing_found, disputed or invalid."""
    today = today or date.today()
    queue, key = _s(card.get("queue")), _s(card.get("key"))
    errors = []
    for name, p in (("draft", draft), ("review", review)):
        if _s(p.get("packet")) != name:
            errors.append(f"{name}: packet is {p.get('packet')!r}, expected {name}")
        if (_s(p.get("queue")), _s(p.get("key"))) != (queue, key):
            errors.append(f"{name}: for {p.get('queue')} {p.get('key')}, not {queue} {key}")
        errs, _ = check_packet(p, today)
        errors += [f"{name}: {e}" for e in errs]
    if _s(draft.get("agent")).lower() == _s(review.get("agent")).lower():
        errors.append("the drafter reviewed its own reading; the second reading must be another agent's")
    out = {"queue": queue, "key": key, "differences": [], "errors": errors, "row": None, "log": None}
    if errors:
        out["result"] = "invalid"
        return out

    spec = QUEUES[queue]
    conclusion = CONCLUSION[queue]
    d_res, r_res = _s(draft.get("result")), _s(review.get("result"))
    if d_res != "read":
        out["result"] = LOG_FOR_RESULT[d_res]
        note = f"{draft['agent']}: {_one_line(draft.get('note'))}"
        if _attempts(draft):
            note += f" Tried: {_attempts(draft)}."
    elif r_res != "read":
        out["result"] = "not_read"
        note = (f"{draft['agent']} read {draft['source_url']} ({draft['access']}); the second reading "
                f"({review['agent']}) could not. Tried: {_attempts(review) or 'none listed'}.")
    else:
        diffs = []
        if queue == "date":
            if not _dates_agree(_s(draft.get("date_enacted")), _s(review.get("date_enacted"))):
                diffs.append(f"date_enacted: draft {draft.get('date_enacted')}, review {review.get('date_enacted')}")
        elif _s(draft.get(conclusion)) != _s(review.get(conclusion)):
            diffs.append(f"{conclusion}: draft {draft.get(conclusion)}, review {review.get(conclusion)}")
        if queue in ("restriction", "status", "date") and _s(draft.get("relation")) != _s(review.get("relation")):
            diffs.append(f"relation: draft {draft.get('relation')}, review {review.get('relation')}")
        if queue == "status" and not _dates_agree(_s(draft.get("end_date")), _s(review.get("end_date"))):
            diffs.append(f"end_date: draft {draft.get('end_date')}, review {review.get('end_date')}")
        if queue == "outcome" and not _dates_agree(_s(draft.get("evidence_date")), _s(review.get("evidence_date"))):
            diffs.append(f"evidence_date: draft {draft.get('evidence_date')}, review {review.get('evidence_date')}")
        # A field disputes only when the two readers read different values. Both reading the same
        # value (apart from formatting) and judging its match to the record differently is noted
        # with the row, not disputed: the conclusion checks above decide whether the row stands.
        rf = {_s(f.get("field")): f for f in review.get("fields") or []}
        judged = []
        for f in draft.get("fields") or []:
            other = rf.get(_s(f.get("field")))
            if other is None or bool(other.get("agrees")) == bool(f.get("agrees")):
                continue
            fuller = max((f, other), key=lambda x: len(_words(x.get("document"))))
            same_words = _words(f.get("document")) == _words(other.get("document"))
            # When one reading extends the other, the fuller one must be the reading that says the
            # value matches: if it says the value differs, its extra words are likely why.
            if _same_value(f.get("document"), other.get("document"), _s(f.get("field"))) and (
                    same_words or fuller.get("agrees")):
                if _same_text(f.get("document"), other.get("document")):
                    read = f"both read {_one_line(f.get('document'))!r}"
                else:
                    read = (f"draft read {_one_line(f.get('document'))!r}, review read "
                            f"{_one_line(other.get('document'))!r}")
                judged.append(f"{f.get('field')} ({read}; draft says it {_matches(f)}, review says it "
                              f"{_matches(other)})")
            else:
                diffs.append(f"{f.get('field')}: draft reads {_one_line(f.get('document'))!r} and says it "
                             f"{_matches(f)}, review reads {_one_line(other.get('document'))!r} and says it "
                             f"{_matches(other)}")
        if judged:
            out["judgment_differences"] = judged
            # A contradicts verdict still needs a field both readings call wrong: a judgment
            # difference must not leave the verdict resting on fields only one reader faulted.
            if queue == "restriction" and _s(draft.get("verdict")) == "contradicts" and not any(
                    not f.get("agrees") and rf.get(_s(f.get("field"))) is not None
                    and not rf[_s(f.get("field"))].get("agrees") for f in draft.get("fields") or []):
                diffs.append("verdict contradicts: no field both readings mark as disagreeing")
        # The blind card names every field the draft compared, so a field the draft says differs from
        # the record and the review left out has had one reading, not two (unless the conclusion or
        # date checks above already compare it).
        covered = set(CONCLUSION_FIELDS[queue])
        if queue == "status" and _s(draft.get("end_date")) and _s(review.get("end_date")):
            covered |= END_DATE_FIELDS
        for f in draft.get("fields") or []:
            if not f.get("agrees") and _s(f.get("field")) not in rf and _s(f.get("field")) not in covered:
                diffs.append(f"{f.get('field')}: draft says it differs from the record, review did not check it")
        unchecked = sorted({_s(f.get("field")) for f in draft.get("fields") or []} - set(rf))
        if unchecked:
            out["unchecked_by_review"] = unchecked
        if _s(review.get("source_url")) not in (_s(draft.get("source_url")), _s(draft.get("archived_url"))):
            out["review_document"] = _s(review.get("source_url"))
        out["differences"] = diffs
        if diffs:
            out["result"] = "disputed"
            note = (f"{draft['agent']}: {_one_line(draft.get('note'))} {review['agent']}: "
                    f"{_one_line(review.get('note'))} Differ on: {'; '.join(diffs)}.")
        else:
            out["result"] = "written"
            signed = f"{draft['agent']} + {review['agent']}"
            text = (f"{_one_line(draft.get('note'))} Quoted: \"{_one_line(draft.get('quote'))}\" "
                    f"Second reading ({review['agent']}, {review.get('access')}): {_one_line(review.get('note'))}")
            if judged:
                text += f" Same value, judged differently against the record: {'; '.join(judged)}."
            checked_on = max(_s(draft.get("date")), _s(review.get("date")))
            record = card.get("record", {})
            if queue == "restriction":
                row = {"instrument_id": key, "jurisdiction": record.get("jurisdiction", ""),
                       "state": record.get("state", ""), "primary_source_url": draft["source_url"],
                       "verdict": draft["verdict"], "checked_on": checked_on, "note": text, "reviewer": signed,
                       "access": draft["access"], "archived_url": _s(draft.get("archived_url"))}
            elif queue == "date":
                # Of two dates that agree, the more precise one.
                when = max(_s(draft.get("date_enacted")), _s(review.get("date_enacted")), key=len)
                row = {"instrument_id": key, "jurisdiction": record.get("jurisdiction", ""),
                       "state": record.get("state", ""), "date_enacted": when,
                       "evidence_url": draft["source_url"], "checked_on": checked_on, "note": text,
                       "reviewer": signed, "access": draft["access"],
                       "archived_url": _s(draft.get("archived_url"))}
            elif queue == "status":
                # Of two end dates that agree, the more precise one.
                end = max(_s(draft.get("end_date")), _s(review.get("end_date")), key=len)
                row = {"instrument_id": key, "jurisdiction": record.get("jurisdiction", ""),
                       "state": record.get("state", ""), "status": draft["status"], "end_date": end,
                       "evidence_url": draft["source_url"], "evidence_date": draft["evidence_date"],
                       "checked_on": checked_on, "note": text, "reviewer": signed, "access": draft["access"],
                       "archived_url": _s(draft.get("archived_url"))}
            else:
                row = {"source_record_id": key, "project_name": record.get("project_name", ""),
                       "outcome": draft["outcome"], "evidence_url": draft["source_url"],
                       "evidence_date": draft["evidence_date"], "evidence_note": text, "reviewer": signed,
                       "access": draft["access"], "archived_url": _s(draft.get("archived_url"))}
            out["row"] = {c: row.get(c, "") for c in spec["review_fields"]}
            held = [r for r in existing or [] if _s(r.get(spec["key"])) == key]
            if held:
                out["existing"] = held
            note = f"{conclusion} {draft[conclusion]}: {draft['source_url']} ({draft['access']}); signed {signed}."
            if judged:
                note += f" Same value, judged differently against the record: {'; '.join(judged)}."
    out["log"] = {"date": today.isoformat(), "queue": queue, "key": key, "outcome": out["result"],
                  "note": _one_line(note)}
    return out


def csv_line(row: dict, fields: list[str]) -> str:
    buf = io.StringIO()
    csv.DictWriter(buf, fieldnames=fields, lineterminator="\n").writerow(row)
    return buf.getvalue()


def _header(path: Path, default: list[str]) -> list[str]:
    if path.exists():
        with path.open(newline="", encoding="utf-8-sig") as f:
            head = next(csv.reader(f), None)
        if head:
            return head
    return default


# ── CLI ──────────────────────────────────────────────────────────────────────

def _held() -> list[dict]:
    path = PROCESSED_DIR / "quarantine.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else []


def _load(path: str) -> dict:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("card")
    c.add_argument("queue", choices=sorted(QUEUES))
    c.add_argument("key")
    b = sub.add_parser("blind")
    b.add_argument("card")
    b.add_argument("draft")
    br = sub.add_parser("blind-row")
    br.add_argument("kind", choices=("lead", "queue_row", "negative_check", "case"))
    br.add_argument("key")
    br.add_argument("--draft", default="")
    k = sub.add_parser("check")
    k.add_argument("packets", nargs="+")
    k.add_argument("--today", default="")
    r = sub.add_parser("reconcile")
    r.add_argument("card")
    r.add_argument("draft")
    r.add_argument("review")
    r.add_argument("--today", default="")
    out = r.add_mutually_exclusive_group()
    out.add_argument("--row", action="store_true")
    out.add_argument("--log", action="store_true")
    a = ap.parse_args(argv)

    if a.cmd == "card":
        spec = QUEUES[a.queue]
        try:
            card = build_card(a.queue, a.key, read_csv(spec["records"]), read_csv(spec["worklist"]),
                              read_csv(spec["review_file"]), read_csv(LOG), _held())
        except ValueError as e:
            print(e, file=sys.stderr)
            return 1
        print(json.dumps(card, indent=2, ensure_ascii=False))
        return 0
    if a.cmd == "blind":
        try:
            print(json.dumps(blind_card(_load(a.card), _load(a.draft)), indent=2, ensure_ascii=False))
        except ValueError as e:
            print(e, file=sys.stderr)
            return 1
        return 0
    if a.cmd == "blind-row":
        try:
            card = blind_row(a.kind, a.key, read_csv(QUEUE_PATH), read_csv(CANDIDATES_PATH), read_csv(NEGATIVE_PATH),
                             _load(a.draft) if a.draft else None)
        except ValueError as e:
            print(e, file=sys.stderr)
            return 1
        print(json.dumps(card, indent=2, ensure_ascii=False))
        return 0
    today = date.fromisoformat(a.today) if a.today else date.today()
    if a.cmd == "check":
        bad = 0
        for path in a.packets:
            errors, warnings = check_packet(_load(path), today)
            for e in errors:
                print(f"{path}: error: {e}")
            for w in warnings:
                print(f"{path}: warning: {w}")
            bad += bool(errors)
            if not errors:
                print(f"{path}: ok")
        return 1 if bad else 0

    card = _load(a.card)
    queue = _s(card.get("queue"))
    if queue not in QUEUES:
        print(f"{a.card}: not a card (queue {queue!r})", file=sys.stderr)
        return 1
    spec = QUEUES[queue]
    res = reconcile(card, _load(a.draft), _load(a.review), read_csv(spec["review_file"]), today)
    if a.row:
        if res["result"] != "written":
            print(f"no row: the readings are {res['result']}; "
                  + "; ".join(res["errors"] or res["differences"] or [res["log"]["note"]]), file=sys.stderr)
            return 1
        if res.get("existing"):
            print(f"{spec['review_file'].name} already has a row for {res['key']}; edit that row in place "
                  "with the values from `reconcile` (without --row) instead of appending a second", file=sys.stderr)
            return 1
        sys.stdout.write(csv_line(res["row"], _header(spec["review_file"], spec["review_fields"])))
        return 0
    if a.log:
        if res["result"] == "invalid":
            print("; ".join(res["errors"]), file=sys.stderr)
            return 1
        sys.stdout.write(csv_line(res["log"], _header(LOG, LOG_FIELDS)))
        return 0
    print(json.dumps(res, indent=2, ensure_ascii=False))
    return 0 if res["result"] != "invalid" else 1


if __name__ == "__main__":
    sys.exit(main())
