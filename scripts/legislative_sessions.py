"""State legislative session model: is each state bill lead still alive?

A LegiScan lead carries the bill's own status (Introduced, Engrossed, ...). A
bill that never reached a final action does not say it died: it dies with its
session, by each state's own rules. This script joins every lead in
data/review/state_bill_leads.csv to its state's session calendar in
config/legislative_sessions.json and to LegiScan's own sine_die flag
(data/reference/legiscan_sessions.csv), and writes one verdict per bill to
data/review/state_bill_status.csv. The rules are in the shared core,
scripts/legislative_session_core.py: a bill reads dead only when a calendar
entry drafted from a source and confirmed by a blind second reading says its
session ended without carrying it over, and LegiScan does not say otherwise.
Everything else reads alive or "unconfirmed", with the reason.

The calendar is filled by agents, never by hand (/check-sessions,
.claude/commands/check-sessions.md): a legislative-clerk drafts a state's
entry from the legislature's own records, a blind-reviewer fills the same card
without seeing the draft, and `apply` writes only the sessions where the two
readings agree on every date and rule.

Usage
  python scripts/legislative_sessions.py status            write state_bill_status.csv
  python scripts/legislative_sessions.py check             validate the calendar and its lock
  python scripts/legislative_sessions.py worklist          states whose sessions need a calendar entry
  python scripts/legislative_sessions.py card XX           the blind card for one state
  python scripts/legislative_sessions.py apply DRAFT REVIEW  write agreed sessions to the calendar
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import legislative_session_core as core  # noqa: E402
from common import REVIEW_DIR, ROOT, read_csv, write_csv  # noqa: E402

CONFIG = ROOT / "config" / "legislative_sessions.json"
LOCK = ROOT / "config" / "legislative_session_format.lock"
LEADS = REVIEW_DIR / "state_bill_leads.csv"
LEGISCAN_SESSIONS = ROOT / "data" / "reference" / "legiscan_sessions.csv"
OUT = REVIEW_DIR / "state_bill_status.csv"
OUT_FIELDS = ["bill_id", "state", "session", "bill_number", "status", "last_action",
              "last_action_date", "verdict", "verdict_label", "is_dead", "session_key",
              "adjourned_sine_die", "death_date", "legiscan_sine_die", "source_url", "conflict"]
# Fields both readings must give the same value for a session to be written.
AGREE = ("convened", "adjourned_sine_die", "death_date", "death_rule")
CARD_FIELDS = ["key", "name", "kind", "legiscan_session_names", "convened", "adjourned_sine_die",
               "death_date", "death_rule", "continuation_pattern", "continued_to", "sources"]


def load_config(path: Path = CONFIG) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def save_config(cfg: dict, path: Path = CONFIG) -> None:
    path.write_text(json.dumps(cfg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def legiscan_index(rows: list[dict]) -> dict[tuple[str, str], dict]:
    return {(r.get("state", ""), r.get("session_name", "").strip().lower()): r for r in rows}


def statuses(leads: list[dict], cfg: dict, ls_rows: list[dict], today: date) -> list[dict]:
    idx = legiscan_index(ls_rows)
    out = []
    for b in leads:
        st = b.get("state", "")
        ls = idx.get((st, b.get("session", "").strip().lower()))
        v = core.bill_verdict(b, cfg.get("states", {}).get(st), ls, today)
        out.append({
            "bill_id": b.get("bill_id", ""), "state": st, "session": b.get("session", ""),
            "bill_number": b.get("bill_number", ""), "status": b.get("status", ""),
            "last_action": b.get("last_action", ""), "last_action_date": b.get("last_action_date", ""),
            "verdict": v["verdict"], "verdict_label": v["label"], "is_dead": "yes" if v["is_dead"] else "no",
            "session_key": v["session_key"], "adjourned_sine_die": v["adjourned_sine_die"],
            "death_date": v["death_date"], "legiscan_sine_die": (ls or {}).get("sine_die", ""),
            "source_url": v["source_url"], "conflict": v["conflict"],
        })
    return sorted(out, key=lambda r: (r["state"], r["session"], r["bill_number"]))


def summary(rows: list[dict], today: date) -> str:
    c = Counter(r["verdict"] for r in rows)
    lines = [f"State bill status, {today.isoformat()}: {len(rows)} bills",
             *(f"- {core.VERDICTS[k]}: {n}" for k, n in sorted(c.items())),]
    unconf = Counter(r["state"] for r in rows if r["verdict"] == "unconfirmed")
    if unconf:
        lines.append("- States with unconfirmed bills: " + ", ".join(f"{s} ({n})" for s, n in sorted(unconf.items())))
    return "\n".join(lines)


def sessions_for(state: str, leads: list[dict], ls_rows: list[dict], today: date) -> list[dict]:
    """The sessions a state's calendar entry must cover: every LegiScan session
    that ends this year or later, and every session a lead names."""
    seen: dict[str, dict] = {}
    for r in ls_rows:
        if r.get("state") == state and int(r.get("year_end") or 0) >= today.year:
            seen[r["session_name"].strip().lower()] = {
                "legiscan_session_name": r["session_name"], "legiscan_session_id": r.get("session_id", ""),
                "year_start": r.get("year_start", ""), "year_end": r.get("year_end", ""),
                "special": r.get("special", "")}
    for b in leads:
        if b.get("state") == state and b.get("session", "").strip().lower() not in seen:
            seen[b["session"].strip().lower()] = {"legiscan_session_name": b["session"]}
    return sorted(seen.values(), key=lambda s: (s.get("year_start", ""), s["legiscan_session_name"]))


def worklist(cfg: dict, leads: list[dict], ls_rows: list[dict], today: date) -> list[dict]:
    states = sorted({b["state"] for b in leads if b.get("state")})
    out = []
    for st in states:
        entry = cfg.get("states", {}).get(st)
        missing = []
        for s in sessions_for(st, leads, ls_rows, today):
            sess = core.find_session(entry, s["legiscan_session_name"])
            if not sess or not core.verified(sess):
                missing.append(s["legiscan_session_name"])
        if missing:
            n = sum(1 for b in leads if b.get("state") == st)
            out.append({"state": st, "leads": n, "sessions_missing": missing})
    return sorted(out, key=lambda r: (-r["leads"], r["state"]))


def card(state: str, cfg: dict, leads: list[dict], ls_rows: list[dict], today: date) -> dict:
    """What the blind-reviewer (and the clerk) fill: the sessions to cover and
    the fields, never anything a reading concluded."""
    return {
        "packet": "card", "queue": "session", "state": state, "as_of": today.isoformat(),
        "sessions_to_cover": sessions_for(state, leads, ls_rows, today),
        "fields_to_fill": {"state": ["legislature", "carryover"], "per_session": CARD_FIELDS},
        "death_rules": cfg.get("death_rules", {}),
        "source_kinds": list(core.SOURCE_KINDS),
        "primary_kinds": list(core.PRIMARY_KINDS),
    }


def _match(sessions: list[dict], s: dict) -> dict | None:
    names = {n.strip().lower() for n in s.get("legiscan_session_names") or []}
    for o in sessions:
        if names & {n.strip().lower() for n in o.get("legiscan_session_names") or []}:
            return o
    return None


def verdict_differences(d: dict, r: dict, today: str) -> tuple[list[str], dict]:
    """The fields on which two readings differ in a way that could change a
    bill's verdict, and the values to write where they differ harmlessly.

    - convened: only whether it is still in the future (prefiled or not); two
      future dates keep the earlier.
    - death_date and death_rule: must match once either date has passed. Two
      future dates keep the later (no bill reads dead before both readings
      say so) and the disagreement is noted. A session not yet convened by
      either reading needs neither.
    - adjourned_sine_die: must match unless the rule is at_term_end, where
      it does not set the death date; if it differs there it is left blank.
    - continuation_pattern: both or neither.
    """
    g = lambda x, f: (x.get(f) or "").strip()  # noqa: E731
    diffs, merged, notes = [], {}, []
    cd, cr = g(d, "convened"), g(r, "convened")
    if (cd > today) != (cr > today):
        diffs.append("convened")
    elif cd != cr:
        merged["convened"] = min(x for x in (cd, cr) if x) if cd and cr else (cd or cr)
        notes.append(f"convened {cd or 'blank'} vs {cr or 'blank'}")
    future = cd > today and cr > today
    dd, dr = g(d, "death_date"), g(r, "death_date")
    if not future:
        if g(d, "death_rule") != g(r, "death_rule"):
            diffs.append("death_rule")
        if dd != dr:
            if dd and dr and dd > today and dr > today:
                merged["death_date"] = max(dd, dr)
                notes.append(f"death_date {dd} vs {dr}; the later is kept")
            else:
                diffs.append("death_date")
    else:
        if g(d, "death_rule") != g(r, "death_rule"):
            merged["death_rule"] = ""
        if dd != dr:
            merged["death_date"] = ""
    ad, ar = g(d, "adjourned_sine_die"), g(r, "adjourned_sine_die")
    if ad != ar:
        if g(d, "death_rule") == "at_term_end" and "death_rule" not in diffs:
            merged["adjourned_sine_die"] = ""
            notes.append(f"adjourned_sine_die {ad or 'blank'} vs {ar or 'blank'}; left blank")
        else:
            diffs.append("adjourned_sine_die")
    pd, pr = g(d, "continuation_pattern"), g(r, "continuation_pattern")
    if bool(pd) != bool(pr):
        diffs.append("continuation_pattern")
    elif pd != pr:
        # Either reading's wording marks a continued bill: a bill one reading
        # would call continued never reads dead.
        parts = [p[4:] if p.startswith("(?i)") else p for p in (pd, pr)]
        merged["continuation_pattern"] = "(?i)" + "|".join(f"(?:{p})" for p in parts)
    if notes:
        merged["reading_differences"] = "; ".join(notes)
    return diffs, merged


def apply(cfg: dict, draft: dict, review: dict, today: date) -> tuple[list[str], list[str]]:
    """Write each session both readings agree on. Returns (written, disputed)."""
    if draft.get("state") != review.get("state"):
        raise SystemExit("draft and review name different states")
    d_sig, r_sig = draft.get("signature", ""), review.get("signature", "")
    if not d_sig or not r_sig or d_sig == r_sig:
        raise SystemExit("draft and review need two different signatures")
    st = draft["state"]
    entry = cfg.setdefault("states", {}).setdefault(st, {"legislature": "", "carryover": {}, "sessions": []})
    entry["legislature"] = entry.get("legislature") or draft.get("legislature", "")
    if draft.get("carryover", {}).get("death_rule") == review.get("carryover", {}).get("death_rule"):
        entry["carryover"] = draft.get("carryover", {})
    written, disputed = [], []
    for s in draft.get("sessions", []):
        r = _match(review.get("sessions", []), s)
        label = s.get("key") or (s.get("legiscan_session_names") or ["?"])[0]
        if r is None:
            disputed.append(f"{st} {label}: the review does not cover this session")
            continue
        diffs, merged = verdict_differences(s, r, today.isoformat())
        if not any(src.get("kind") in core.PRIMARY_KINDS for src in (s.get("sources") or []) + (r.get("sources") or [])):
            diffs.append("no primary source")
        if diffs:
            disputed.append(f"{st} {label}: readings differ on " + ", ".join(diffs)
                            + " (" + "; ".join(f"{f} {s.get(f, '')!r} vs {r.get(f, '')!r}" for f in diffs if f in AGREE) + ")")
            continue
        rec = {f: s.get(f, "") for f in CARD_FIELDS}
        rec.update(merged)
        rec["legiscan_session_names"] = sorted({*s.get("legiscan_session_names", []),
                                                *r.get("legiscan_session_names", [])})
        srcs, urls = [], set()
        for src in (s.get("sources") or []) + (r.get("sources") or []):
            if src.get("url") not in urls:
                urls.add(src.get("url"))
                srcs.append({k: src.get(k, "") for k in ("kind", "url", "quote")})
        rec["sources"] = srcs
        rec.update({"drafted_by": d_sig, "reviewed_by": r_sig, "checked_on": today.isoformat()})
        rec = {k: v for k, v in rec.items()
               if v not in ("", None) or k in ("adjourned_sine_die", "death_date", "death_rule")}
        old = _match(entry["sessions"], rec)
        if old is not None:
            entry["sessions"][entry["sessions"].index(old)] = rec
        else:
            entry["sessions"].append(rec)
        written.append(f"{st} {rec.get('key', label)}")
    entry["sessions"].sort(key=lambda x: (x.get("convened", ""), x.get("key", "")))
    cfg["states"] = dict(sorted(cfg["states"].items()))
    return written, disputed


def check(cfg: dict) -> list[str]:
    probs = core.config_problems(cfg)
    if LOCK.exists():
        probs += core.lock_problems(json.loads(LOCK.read_text()), core.__file__)
    else:
        probs.append(f"missing {LOCK.relative_to(ROOT)}")
    return probs


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("status")
    sub.add_parser("check")
    sub.add_parser("worklist")
    c = sub.add_parser("card")
    c.add_argument("state")
    a = sub.add_parser("apply")
    a.add_argument("draft", type=Path)
    a.add_argument("review", type=Path)
    ap.add_argument("--today", default="", help="YYYY-MM-DD (tests)")
    args = ap.parse_args(argv)
    today = date.fromisoformat(args.today) if args.today else date.today()
    cfg = load_config()
    if args.cmd == "check":
        probs = check(cfg)
        for p in probs:
            print(p)
        if not probs:
            n = sum(len(e.get("sessions", [])) for e in cfg.get("states", {}).values())
            print(f"legislative_sessions: config ok ({len(cfg.get('states', {}))} states, {n} sessions)")
        return 1 if probs else 0
    probs = core.config_problems(cfg)
    if probs:
        print("\n".join(probs), file=sys.stderr)
        return 1
    leads, ls_rows = read_csv(LEADS), read_csv(LEGISCAN_SESSIONS)
    if args.cmd == "status":
        rows = statuses(leads, cfg, ls_rows, today)
        write_csv(OUT, rows, OUT_FIELDS)
        print(summary(rows, today))
    elif args.cmd == "worklist":
        for r in worklist(cfg, leads, ls_rows, today):
            print(json.dumps(r))
    elif args.cmd == "card":
        print(json.dumps(card(args.state.upper(), cfg, leads, ls_rows, today), indent=2))
    elif args.cmd == "apply":
        draft = json.loads(args.draft.read_text())
        review = json.loads(args.review.read_text())
        written, disputed = apply(cfg, draft, review, today)
        problems = core.config_problems(cfg)
        if problems:
            print("\n".join(problems), file=sys.stderr)
            return 1
        save_config(cfg)
        for w in written:
            print(f"written: {w}")
        for d in disputed:
            print(f"disputed: {d}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
