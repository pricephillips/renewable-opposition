"""Match contested projects to their interconnection requests in LBNL Queued Up.

data/reference/queue_projects.csv (scripts/fetch_queued_up.py) lists every
interconnection request with a solar, wind or storage part, with the date it
entered the queue and, where they happened, the dates it signed an
interconnection agreement, was withdrawn or began operating. This module finds
the requests each contested project (data/processed/contested_projects.csv)
filed, so the project gains dates that bound when it was proposed and decided
(docs/predictive_foundation_design.md, step 3).

Names are compared exactly as facility_matches.py compares plant names: the
distinctive words after the generic ones are dropped. A request is a
candidate only in the project's state and only when the two share a
technology.

  strong    the distinctive words are the same and the request lies in one of
            the project's counties (or the project names no county); or one
            set contains the other, the request lies in one of the project's
            counties and the capacities agree.
  possible  the same distinctive words in another county, or one set
            containing the other within the project's county; and any
            otherwise strong request whose capacity is more than three times
            off.

A project usually holds several queue positions (a re-filing after a
withdrawal, a later phase, the storage part filed apart), so unlike plants,
several strong requests stay one strong match: their ids are listed together,
with the earliest request date and the latest withdrawal date across them.
Only about a third of requests carry a project name (most in ERCOT, CAISO,
PJM, NYISO and ISO-NE); an unnamed request is never matched, because county,
technology and size alone do not identify a project.

A match never changes an outcome. The queue says what happened to an
interconnection request, which is not the same as what happened to the
project: a project can withdraw one position and proceed on another. Where a
strong match contradicts the published outcome (a blocked project with an
operational request; an advanced one whose every request was withdrawn), the
row is flagged in `conflict` for a reviewer, as facility_matches.py flags
plants; so is a pending (or needs_review) project whose requests are all
withdrawn or one of which is operational.

Review. A possible match, and a strong one that contradicts the published
outcome, goes to data/review/queue_match_worklist.csv. The Renewable Daily
Check reads a few a day (docs/VERIFICATION_ROUTINE.md, section 5e): a
queue-match-reader and a blind-reviewer each read a document that ties the
project to its requests or rules them out, and the record-editor writes
data/review/queue_match_resolutions.csv only where both agree. On the next run
the agreed requests are a strong match ("an agreed reading" in matched_on),
the requests the reading ruled out are never matched to that project again,
and the row's `review` column cites the reading. A reviewed strong match that
still contradicts the outcome keeps its `conflict`, which puts the project at
the top of the outcome worklist (scripts/verification_worklist.py). The
settings are in config/queue_matches.json.

Writes data/reference/queue_matches.csv, one row per contested project with a
strong or possible match, data/reference/queue_matches_report.md with the
counts, and data/review/queue_match_worklist.csv.

Usage
  python scripts/queue_matches.py
  python scripts/queue_matches.py batch                 today's worklist items for the daily routine
  python scripts/queue_matches.py card <key>            the reader's card (also the blind card)
  python scripts/queue_matches.py check <packet>        check a draft or review packet
  python scripts/queue_matches.py reconcile <draft> <review>
                                                        print the resolution row when both agree
"""
from __future__ import annotations

import csv
import json
import re
import sys
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import facility_matches as fm  # noqa: E402
from common import PROCESSED_DIR, ROOT, read_csv, write_csv  # noqa: E402

QUEUE_PATH = ROOT / "data" / "reference" / "queue_projects.csv"
PROJECTS_PATH = PROCESSED_DIR / "contested_projects.csv"
MATCHES_PATH = ROOT / "data" / "reference" / "queue_matches.csv"
REPORT_PATH = ROOT / "data" / "reference" / "queue_matches_report.md"
CONFIG_PATH = ROOT / "config" / "queue_matches.json"
WORKLIST_PATH = ROOT / "data" / "review" / "queue_match_worklist.csv"
RESOLUTIONS_PATH = ROOT / "data" / "review" / "queue_match_resolutions.csv"
LOG_PATH = ROOT / "data" / "review" / "verification_log.csv"
QUEUE = "queue_match"
EMDASH = "\u2014"

FIELDS = ["id", "source_record_id", "state", "county", "project_name", "technology", "capacity_mw",
          "outcome", "finality_evidence", "match", "conflict", "n_requests", "queue_project_ids",
          "queue_names", "queue_status", "first_request_date", "last_ia_date", "last_withdrawn_date",
          "first_operational_date", "queue_capacity_mw", "matched_on", "review"]
WORKLIST_FIELDS = ["rank", "key", "state", "county", "project_name", "technology", "capacity_mw", "outcome",
                   "match", "conflict", "queue_project_ids", "queue_names", "matched_on", "why"]
RESOLUTION_FIELDS = ["key", "verdict", "queue_project_ids", "candidate_ids", "evidence_url", "evidence_date",
                     "evidence_note", "reviewer", "access", "archived_url", "checked_on"]
PACKET_KEYS = ["packet", "queue", "key", "agent", "date", "result", "verdict", "same_ids", "candidate_ids",
               "source_url", "access", "archived_url", "source_kind", "evidence_date", "quote", "note",
               "attempts"]
CARD_PROJECT = ["source_record_id", "id", "state", "county", "municipality", "county_fips_all", "project_name",
                "technology", "capacity_mw", "outcome", "event_date_text", "description", "source_url",
                "resolution_url"]
CARD_REQUEST = ["queue_project_id", "entity", "utility", "q_id", "project_name", "developer", "status",
                "technology", "capacity_mw", "request_date", "ia_date", "withdrawn_date", "operational_date",
                "state", "county", "county_fips", "poi_name"]


def load_config(path: Path = CONFIG_PATH) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def key_of(project: dict) -> str:
    """The review key: the source record id, or the record id where the
    source gave none (as the outcome review keys projects)."""
    return (project.get("source_record_id") or "").strip() or (project.get("id") or "").strip()


def _ids(text: str) -> list[str]:
    return [i for i in (text or "").split(";") if i.strip()]


def load_resolutions(path: Path = RESOLUTIONS_PATH) -> dict[str, dict]:
    """key -> the latest agreed reading for that project."""
    return {r["key"]: r for r in read_csv(path) if r.get("key")} if path.exists() else {}


def load(path: Path | None = None) -> dict[str, list[dict]]:
    """State -> named queue requests, each with its name core and technologies."""
    by_state: dict[str, list[dict]] = defaultdict(list)
    for r in read_csv(path or QUEUE_PATH):
        r["_core"] = fm.core(r["project_name"])
        if not r["_core"]:
            continue
        r["_tech"] = fm.techs(r["technology"])
        by_state[r["state"]].append(r)
    return by_state


def candidates(project: dict, by_state: dict[str, list[dict]]) -> dict[str, list[tuple[dict, list[str]]]]:
    """{"strong": [(request, matched_on words)], "possible": [...]} for one project."""
    pcore = fm.core(project.get("project_name") or "")
    ptech = fm.techs(project.get("technology") or "")
    out: dict[str, list[tuple[dict, list[str]]]] = {"strong": [], "possible": []}
    if not pcore or not ptech:
        return out
    counties = {c for c in (project.get("county_fips_all") or "").split(";") if c}
    cap_text = project.get("capacity_mw") or ""
    for r in by_state.get(project.get("state") or "", []):
        rcore = r["_core"]
        if not (ptech & r["_tech"]):
            continue
        if rcore == pcore:
            rel = "name"
        elif (rcore < pcore or pcore < rcore) and any(len(w) >= 4 for w in rcore & pcore):
            rel = "part of the name"
        else:
            continue
        in_county = r["county_fips"] in counties
        cap_ok = fm.capacity_agrees(cap_text, r["capacity_mw"])
        cap_off = fm.capacity_differs(cap_text, r["capacity_mw"])
        if cap_off:
            level = "possible"
        elif rel == "name" and (in_county or not counties):
            level = "strong"
        elif rel == "part of the name" and in_county and cap_ok:
            level = "strong"
        elif rel == "name" or in_county:
            level = "possible"
        else:
            continue
        on = [rel] + (["county"] if in_county else []) + (["capacity"] if cap_ok else []) \
            + (["a different capacity"] if cap_off else [])
        out[level].append((r, on))
    return out


def group_status(requests: list[dict]) -> str:
    """operational if any request is; else active if any is still in a queue
    (active or suspended); else withdrawn; else unknown."""
    st = {r["status"] for r in requests}
    for s, label in (("operational", "operational"), ("active", "active"), ("suspended", "active"),
                     ("withdrawn", "withdrawn")):
        if s in st:
            return label
    return "unknown"


def conflict(outcome: str, status: str) -> str:
    outcome = outcome or ""
    if outcome.startswith("blocked") and status == "operational":
        return f"outcome {outcome}, but a matched queue request is operational"
    if outcome.startswith("advanced") and status == "withdrawn":
        return f"outcome {outcome}, but every matched queue request was withdrawn"
    if outcome in ("pending", "needs_review") and status in ("operational", "withdrawn"):
        if status == "operational":
            return f"outcome {outcome}, but a matched queue request is operational"
        return f"outcome {outcome}, but every matched queue request was withdrawn"
    return ""


def _dates(requests: list[dict], key: str) -> list[str]:
    return sorted(r[key] for r in requests if r[key])


def reviewed(found: dict[str, list[tuple[dict, list[str]]]], res: dict | None,
             by_id: dict[str, dict]) -> dict[str, list[tuple[dict, list[str]]]]:
    """Apply an agreed reading: its requests become strong; the candidates it
    ruled out are dropped; a candidate that appeared since keeps its level."""
    if not res:
        return found
    agreed = [i for i in _ids(res.get("queue_project_ids", "")) if i in by_id]
    gone = set(_ids(res.get("candidate_ids", ""))) | set(agreed)
    out = {lvl: [(r, on) for r, on in hits if r["queue_project_id"] not in gone] for lvl, hits in found.items()}
    out["strong"] = [(by_id[i], ["an agreed reading"]) for i in agreed] + out["strong"]
    return out


def match_rows(projects: list[dict], by_state: dict[str, list[dict]],
               resolutions: dict[str, dict] | None = None) -> list[dict]:
    resolutions = resolutions or {}
    by_id = {r["queue_project_id"]: r for rows in by_state.values() for r in rows}
    out = []
    for p in projects:
        res = resolutions.get(key_of(p))
        found = reviewed(candidates(p, by_state), res, by_id)
        level = "strong" if found["strong"] else "possible" if found["possible"] else ""
        if not level:
            continue
        hits = found[level]
        reqs = [r for r, _ in hits]
        words = {w for _, on in hits for w in on}
        order = ["an agreed reading", "name", "part of the name", "county", "capacity", "a different capacity"]
        status = group_status(reqs)
        caps = sorted({r["capacity_mw"] for r in reqs if r["capacity_mw"]}, key=float)
        out.append({
            "id": p.get("id"), "source_record_id": p.get("source_record_id"), "state": p.get("state"),
            "county": p.get("county"), "project_name": p.get("project_name"),
            "technology": p.get("technology"), "capacity_mw": p.get("capacity_mw"),
            "outcome": p.get("outcome"), "finality_evidence": p.get("finality_evidence"),
            "match": level, "conflict": conflict(p.get("outcome"), status) if level == "strong" else "",
            "n_requests": len(reqs),
            "queue_project_ids": ";".join(sorted(r["queue_project_id"] for r in reqs)),
            "queue_names": "; ".join(sorted({r["project_name"] for r in reqs})),
            "queue_status": status,
            "first_request_date": (_dates(reqs, "request_date") or [""])[0],
            "last_ia_date": (_dates(reqs, "ia_date") or [""])[-1],
            "last_withdrawn_date": (_dates(reqs, "withdrawn_date") or [""])[-1],
            "first_operational_date": (_dates(reqs, "operational_date") or [""])[0],
            "queue_capacity_mw": ";".join(caps),
            "matched_on": " and ".join(w for w in order if w in words),
            "review": (f"{res['verdict']}, agreed reading {res['checked_on']}: {res['evidence_url']}"
                       if res else ""),
        })
    out.sort(key=lambda m: (m["match"] != "strong", not m["conflict"], m["state"] or "", m["project_name"] or ""))
    return out


def worklist(rows: list[dict]) -> list[dict]:
    """What a reading should settle, most useful first: a strong match that
    contradicts the published outcome and no reading has looked at, then a
    possible match on a decided project (its requests would bound a decision
    date), then the other possible matches. A possible match is never one a
    reading settled: the reading's requests are strong and the ones it ruled
    out are gone."""
    out = []
    for r in rows:
        if r["match"] == "possible":
            why = "possible match"
        elif r["conflict"] and not r["review"]:
            why = "strong match that contradicts the outcome"
        else:
            continue
        out.append({**{k: r.get(k, "") for k in WORKLIST_FIELDS}, "key": key_of(r), "why": why})
    decided = ("blocked", "advanced", "restricted")
    out.sort(key=lambda w: (w["match"] != "strong", not (w["outcome"] or "").startswith(decided),
                            w["state"] or "", w["project_name"] or ""))
    for i, w in enumerate(out, 1):
        w["rank"] = i
    return out


def report(projects: list[dict], rows: list[dict], queue_rows: int, named: int,
           resolutions: dict[str, dict] | None = None, todo: int = 0) -> str:
    strong = [r for r in rows if r["match"] == "strong"]
    by_outcome = Counter(r["outcome"] for r in strong)
    eligible = [p for p in projects if fm.techs(p.get("technology") or "") & {"solar", "wind", "battery_storage"}]
    lines = [
        "# Queued Up matches",
        "",
        "Written by `scripts/queue_matches.py`. Do not edit by hand.",
        "",
        f"- Contested projects: {len(projects)}, of which {len(eligible)} are solar, wind or storage.",
        f"- Queue requests: {queue_rows}, of which {named} carry a project name and can be matched.",
        f"- Strong matches: {len(strong)} projects "
        f"({sum(int(r['n_requests']) for r in strong)} requests).",
        f"- Possible matches only: {sum(1 for r in rows if r['match'] == 'possible')} projects.",
        f"- No match: {len(eligible) - len(rows)} solar, wind or storage projects.",
        f"- Conflicts with the published outcome (strong matches only): {sum(1 for r in strong if r['conflict'])}.",
        f"- Agreed readings in data/review/queue_match_resolutions.csv: {len(resolutions or {})} "
        f"({sum(1 for r in (resolutions or {}).values() if r.get('verdict') == 'same_project')} the same "
        f"project); waiting for a reading: {todo}.",
        "",
        "| Outcome | Strong matches | With a request date | With a withdrawal date | With an operation date |",
        "|---|---:|---:|---:|---:|",
    ]
    for outcome, n in sorted(by_outcome.items()):
        sub = [r for r in strong if r["outcome"] == outcome]
        lines.append(f"| {outcome} | {n} | {sum(1 for r in sub if r['first_request_date'])} | "
                     f"{sum(1 for r in sub if r['last_withdrawn_date'])} | "
                     f"{sum(1 for r in sub if r['first_operational_date'])} |")
    lines += ["", "A match never changes an outcome; a conflict is a prompt to review the project, "
              "not a correction."]
    return "\n".join(lines) + "\n"


# ── The review: batch, card, check, reconcile ──────────────────────────────

def batch(today: date) -> list[str]:
    """The first per_run worklist items not logged in the last skip_days."""
    cfg = load_config()
    recent = {r["key"] for r in read_csv(LOG_PATH) if r.get("queue") == QUEUE and r.get("date", "")
              and (today - date.fromisoformat(r["date"][:10])).days < cfg["skip_days"]}
    return [w["key"] for w in read_csv(WORKLIST_PATH) if w["key"] not in recent][: cfg["per_run"]]


def card(key: str, projects: list[dict] | None = None, by_state: dict | None = None) -> dict:
    """What the queue-match-reader gets, and the blind-reviewer too: the
    project as published and every queue request the matcher put beside it,
    never the matcher's level or a reading."""
    cfg = load_config()
    projects = read_csv(PROJECTS_PATH) if projects is None else projects
    p = next((x for x in projects if key_of(x) == key), None)
    if p is None:
        raise SystemExit(f"{key}: no contested project has this key")
    found = candidates(p, load() if by_state is None else by_state)
    reqs = sorted({r["queue_project_id"]: r for lvl in ("strong", "possible") for r, _ in found[lvl]}.values(),
                  key=lambda r: r["queue_project_id"])
    if not reqs:
        raise SystemExit(f"{key}: the matcher finds no queue request for this project")
    expect = {k: "" for k in PACKET_KEYS}
    expect.update({"packet": "draft", "queue": QUEUE, "key": key, "same_ids": [],
                   "candidate_ids": [r["queue_project_id"] for r in reqs], "attempts": []})
    return {"queue": QUEUE, "key": key, "project": {k: p.get(k, "") for k in CARD_PROJECT},
            "queue_requests": [{k: r.get(k, "") for k in CARD_REQUEST} for r in reqs],
            "queue_source": "LBNL Queued Up (CC BY 4.0), data/reference/queue_projects.csv",
            "verdicts": cfg["verdicts"], "source_kinds": cfg["source_kinds"], "expect": expect}


def check(packet: dict) -> list[str]:
    cfg = load_config()
    errs = [f"missing {k}" for k in PACKET_KEYS if k not in packet]
    if errs:
        return errs
    if packet["packet"] not in ("draft", "review") or packet["queue"] != QUEUE:
        errs.append(f"packet must be draft or review, queue {QUEUE}")
    if not re.match(r"^agent:queue-match-reader-\d+ |^agent:blind-reviewer-\d+ ", packet["agent"]):
        errs.append("agent: agent:queue-match-reader-<n> (...) or agent:blind-reviewer-<n> (...)")
    if packet["result"] not in ("read", "not_read", "nothing_found"):
        errs.append("result: read | not_read | nothing_found")
    same, cands = packet["same_ids"], packet["candidate_ids"]
    if not isinstance(same, list) or not isinstance(cands, list) or not cands:
        errs.append("same_ids and candidate_ids are lists; candidate_ids is the card's list")
        return errs
    if not set(same) <= set(cands):
        errs.append("same_ids holds only ids from candidate_ids")
    if packet["result"] == "read":
        if packet["verdict"] not in cfg["verdicts"]:
            errs.append(f"verdict: one of {cfg['verdicts']}")
        if (packet["verdict"] == "same_project") != bool(same):
            errs.append("same_project names at least one request in same_ids; different_project names none")
        if packet["access"] not in ("opened", "archived"):
            errs.append("access: opened | archived (search-result text is not a reading)")
        if packet["access"] == "archived" and not packet["archived_url"]:
            errs.append("archived_url is required when access is archived")
        if not str(packet["source_url"]).startswith("http") or not packet["quote"]:
            errs.append("a reading needs source_url and the quote it rests on")
        if packet["source_kind"] not in cfg["source_kinds"]:
            errs.append(f"source_kind: one of {cfg['source_kinds']}")
        if packet["evidence_date"] and not re.fullmatch(r"\d{4}(-\d{2}(-\d{2})?)?", packet["evidence_date"]):
            errs.append("evidence_date: YYYY, YYYY-MM or YYYY-MM-DD")
    elif not packet["attempts"]:
        errs.append("a packet with no reading lists every attempt")
    for k in ("note", "quote"):
        if EMDASH in str(packet.get(k, "")):
            errs.append(f"{k}: no em dash")
    return errs


def _clean(text: str, limit: int) -> str:
    text = re.sub(r"\s+", " ", str(text or "")).strip()
    return text if len(text) <= limit else text[: limit - 3].rstrip() + "..."


def reconcile(draft: dict, review: dict, today: str) -> tuple[dict | None, list[str]]:
    """(resolution row or None, disagreements). Both readings must have read a
    document and agree on the verdict and on exactly which requests are the
    project's."""
    problems = check(draft) + check(review)
    if problems:
        return None, problems
    if draft["key"] != review["key"]:
        return None, ["draft and review are about different projects"]
    if sorted(draft["candidate_ids"]) != sorted(review["candidate_ids"]):
        return None, ["draft and review were given different candidate requests"]
    drafter, reviewer = draft["agent"].split(" (")[0], review["agent"].split(" (")[0]
    if drafter == reviewer:
        return None, ["the drafter and the reviewer are the same agent"]
    if draft["result"] != "read" or review["result"] != "read":
        return None, ["both readings must have read a document"]
    differ = []
    if draft["verdict"] != review["verdict"]:
        differ.append(f"verdict: draft {draft['verdict']!r}, review {review['verdict']!r}")
    if sorted(draft["same_ids"]) != sorted(review["same_ids"]):
        differ.append(f"same_ids: draft {sorted(draft['same_ids'])}, review {sorted(review['same_ids'])}")
    if differ:
        return None, differ
    note = (f"Drafted by {draft['agent']}; reviewed by {review['agent']}: agreed. "
            f"{_clean(draft['note'], 600)} Quote: {_clean(draft['quote'], 400)}")
    return ({"key": draft["key"], "verdict": draft["verdict"], "queue_project_ids": ";".join(sorted(draft["same_ids"])),
             "candidate_ids": ";".join(sorted(draft["candidate_ids"])), "evidence_url": draft["source_url"],
             "evidence_date": draft["evidence_date"], "evidence_note": note,
             "reviewer": f"{drafter} + {reviewer}", "access": draft["access"],
             "archived_url": draft["archived_url"], "checked_on": today}, [])


def review_command(argv: list[str]) -> int:
    cmd, rest = argv[0], argv[1:]
    if cmd == "batch" and not rest:
        print("\n".join(batch(date.today())))
        return 0
    if cmd == "card" and len(rest) == 1:
        print(json.dumps(card(rest[0]), indent=2, ensure_ascii=False))
        return 0
    if cmd == "check" and len(rest) == 1:
        errs = check(json.loads(Path(rest[0]).read_text(encoding="utf-8")))
        for e in errs:
            print(f"{rest[0]}: {e}")
        return 1 if errs else 0
    if cmd == "reconcile" and len(rest) == 2:
        d, r = (json.loads(Path(x).read_text(encoding="utf-8")) for x in rest)
        row, differ = reconcile(d, r, date.today().isoformat())
        if row is None:
            for x in differ:
                print(f"disputed: {x}", file=sys.stderr)
            return 1
        csv.DictWriter(sys.stdout, fieldnames=RESOLUTION_FIELDS, lineterminator="\n").writerow(row)
        return 0
    print(__doc__)
    return 2


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if argv:
        return review_command(argv)
    if not QUEUE_PATH.exists():
        print(f"{QUEUE_PATH.relative_to(ROOT)} is missing; run scripts/fetch_queued_up.py first", file=sys.stderr)
        return 1
    projects = read_csv(PROJECTS_PATH)
    by_state = load()
    queue_rows = sum(1 for _ in read_csv(QUEUE_PATH))
    named = sum(len(v) for v in by_state.values())
    resolutions = load_resolutions()
    rows = match_rows(projects, by_state, resolutions)
    todo = worklist(rows)
    write_csv(MATCHES_PATH, rows, FIELDS)
    write_csv(WORKLIST_PATH, todo, WORKLIST_FIELDS)
    text = report(projects, rows, queue_rows, named, resolutions, len(todo))
    REPORT_PATH.write_text(text, encoding="utf-8")
    print(text, end="")
    print(f"Wrote {MATCHES_PATH.relative_to(ROOT)} ({len(rows)} projects) and "
          f"{WORKLIST_PATH.relative_to(ROOT)} ({len(todo)} to read)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
