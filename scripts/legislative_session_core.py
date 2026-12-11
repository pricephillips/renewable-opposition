"""legislative_session_core.py: the state legislative session model's shared core, format version 1.

One file, meant to be kept byte for byte the same wherever a Hawthorn
repository reads state bills (renewable-opposition today; data-centers when it
pins the same format). Each repository pins this file's SHA-256 in a
legislative session format lock (config/legislative_session_format.lock in
renewable-opposition), and its tests fail when the local file differs from the
lock. Standard library only; nothing about an industry or a repository lives
here.

What the model answers. For one state bill, is it still alive? A bill's own
status (from LegiScan) settles it only when the bill reached a final action:
passed into law, vetoed, or failed on a vote. Every other bill (introduced,
engrossed, in committee) lives or dies with its session. Whether it died is a
fact about the legislature, not the bill, so the model asks a per-state
calendar (the caller's config, one entry per state):

  - when each session convened and adjourned sine die (finally, with no day
    set to return), from the legislature's own record;
  - when unpassed bills of that session die (death_date): at sine die
    adjournment in a state where bills do not carry over, or at the end of the
    two-year term in a state where they carry over from the first regular
    session to the second;
  - for a state where a committee may continue a bill to the next session
    (Virginia), the action wording that marks a continued bill
    (continuation_pattern);
  - for the next session, the date it convenes, so a prefiled bill reads as
    new and alive, never as left over.

Certainty rule. The model never infers a death. A bill is dead only when its
session's calendar entry was drafted from a source and checked by an
independent second reading (a reviewer who is not the drafter), its
death_date has passed, the bill shows no final action and no continuation, and
LegiScan's own sine_die flag for that session does not contradict the
calendar. Anything short of that reads "unconfirmed" and says why. A bill that
passed both chambers (enrolled) before the session ended is never called dead:
the governor may still act after adjournment, so it reads "awaiting final
action" until its own status changes.
"""
from __future__ import annotations

import re
from datetime import date

FORMAT_VERSION = 1

# LegiScan status codes (API manual): 1 Introduced, 2 Engrossed, 3 Enrolled,
# 4 Passed, 5 Vetoed, 6 Failed. Leads carry the label, raw payloads the code.
_STATUS_CODES = {"0": "", "1": "Introduced", "2": "Engrossed", "3": "Enrolled",
                 "4": "Passed", "5": "Vetoed", "6": "Failed"}

# Verdict code -> short label. The caller may add detail after the label; the
# codes never change meaning within a format version.
VERDICTS = {
    "enacted": "Passed into law",
    "vetoed": "Vetoed",
    "failed": "Failed on a vote",
    "dead_session_ended": "Dead: session ended",
    "carried_over": "Carried over",
    "pending_in_session": "Pending: the term has not ended",
    "pending_interim": "Pending: legislature in recess, term not ended",
    "prefiled": "Prefiled for the next session",
    "awaiting_final_action": "Passed both chambers: awaiting final action",
    "unconfirmed": "Session status not confirmed",
}
DEAD = {"dead_session_ended", "vetoed", "failed"}
ALIVE = {"carried_over", "pending_in_session", "pending_interim", "prefiled",
         "awaiting_final_action"}

# Procedural words that mark a final action. A bill filed under a session that
# has not convened is prefiled only if its last action is not one of these
# (a Virginia bill continued from 2026 and "left in committee" in November is
# listed by LegiScan under 2027, but it died; it is not a new bill).
TERMINAL_ACTIONS = re.compile(
    r"(?i)\b(left in committee|left in [a-z ,&]+$|indefinitely postponed|postponed indefinitely|"
    r"failed|stricken|tabled|withdrawn|vetoed|died)\b")

SOURCE_KINDS = ("legislature", "constitution", "statute", "ncsl", "news")
# A calendar date counts only when one of these kinds states it.
PRIMARY_KINDS = ("legislature", "constitution", "statute", "ncsl")
_DATE = re.compile(r"\d{4}-\d{2}-\d{2}")
SESSION_FIELDS = ("key", "name", "kind", "legiscan_session_names", "convened",
                  "adjourned_sine_die", "death_date", "death_rule", "sources",
                  "drafted_by", "reviewed_by", "checked_on")


def status_label(status) -> str:
    s = "" if status is None else str(status).strip()
    return _STATUS_CODES.get(s, s)


def verified(session: dict) -> bool:
    """A calendar entry counts once a second reader, not its drafter, checked it."""
    d = (session.get("drafted_by") or "").strip()
    r = (session.get("reviewed_by") or "").strip()
    return bool(d and r and d != r)


def _primary_source(session: dict) -> dict | None:
    for s in session.get("sources") or []:
        if s.get("kind") in PRIMARY_KINDS and str(s.get("url", "")).startswith("http"):
            return s
    return None


def find_session(state_entry: dict | None, session_name: str) -> dict | None:
    if not state_entry:
        return None
    name = (session_name or "").strip().lower()
    for s in state_entry.get("sessions") or []:
        names = [n.strip().lower() for n in s.get("legiscan_session_names") or []]
        if name and name in names:
            return s
    return None


def _out(code: str, detail: str, session: dict | None, conflict: str = "") -> dict:
    src = _primary_source(session) if session else None
    return {
        "verdict": code,
        "label": VERDICTS[code] + (f" ({detail})" if detail else ""),
        "is_dead": code in DEAD,
        "session_key": (session or {}).get("key", ""),
        "death_date": (session or {}).get("death_date", ""),
        "adjourned_sine_die": (session or {}).get("adjourned_sine_die", ""),
        "source_url": (src or {}).get("url", ""),
        "conflict": conflict,
    }


def bill_verdict(bill: dict, state_entry: dict | None, legiscan_session: dict | None,
                 today: date | str) -> dict:
    """The verdict for one bill.

    bill: state, session (LegiScan session name), status (label or code),
      last_action.
    state_entry: the state's calendar entry (config), or None.
    legiscan_session: LegiScan's own record of the session (sine_die flag), or
      None when not yet read.
    """
    today_s = today.isoformat() if isinstance(today, date) else str(today)
    status = status_label(bill.get("status"))
    session = find_session(state_entry, bill.get("session", ""))
    if status == "Passed":
        return _out("enacted", "", session)
    if status == "Vetoed":
        return _out("vetoed", "", session)
    if status == "Failed":
        return _out("failed", "", session)
    if session is None:
        return _out("unconfirmed", "no calendar entry for this session yet", None)
    if not verified(session):
        return _out("unconfirmed", "calendar entry awaits its second reading", session)
    if not _primary_source(session):
        return _out("unconfirmed", "calendar entry has no primary source", session)
    convened = session.get("convened", "")
    if convened and convened > today_s:
        if TERMINAL_ACTIONS.search(bill.get("last_action", "") or ""):
            return _out("unconfirmed", "listed under a session not yet convened, with a final-sounding last action",
                        session)
        return _out("prefiled", f"{session.get('name', '')} convenes {convened}", session)
    death = session.get("death_date", "")
    flag = str((legiscan_session or {}).get("sine_die", "")).strip()
    if not death:
        return _out("unconfirmed", "the calendar gives no date when unpassed bills die", session)
    if death > today_s:
        if flag == "1" and session.get("adjourned_sine_die", "") and \
                session["adjourned_sine_die"] <= today_s and session.get("death_rule") == "at_adjournment":
            return _out("unconfirmed", "LegiScan marks the session sine die before the calendar's date",
                        session, conflict="legiscan_sine_die_early")
        adj = session.get("adjourned_sine_die", "")
        if adj and adj <= today_s:
            return _out("pending_interim", f"bills die {death} unless passed", session)
        return _out("pending_in_session", f"bills die {death} unless passed", session)
    pattern = session.get("continuation_pattern", "")
    if pattern and re.search(pattern, bill.get("last_action", "") or ""):
        nxt = session.get("continued_to", "")
        return _out("carried_over", f"continued to {nxt}" if nxt else "", session)
    if status == "Enrolled":
        return _out("awaiting_final_action", "the session ended after both chambers passed it", session)
    if flag == "0":
        return _out("unconfirmed", "LegiScan does not mark the session sine die", session,
                    conflict="legiscan_not_sine_die")
    return _out("dead_session_ended", f"unpassed bills died {death}", session)


def config_problems(cfg: dict) -> list[str]:
    """Shape checks for a calendar config: {"states": {"XX": {...}}}."""
    probs: list[str] = []
    if cfg.get("format_version") != FORMAT_VERSION:
        probs.append(f"format_version must be {FORMAT_VERSION}")
    rules = set((cfg.get("death_rules") or {}).keys())
    seen_names: dict[tuple[str, str], str] = {}
    for st, entry in (cfg.get("states") or {}).items():
        if not re.fullmatch(r"[A-Z]{2}", st):
            probs.append(f"{st}: state must be a two-letter code")
        cr = entry.get("carryover") or {}
        if cr and not str(cr.get("source_url", "")).startswith("http"):
            probs.append(f"{st}: carryover rule needs a source_url")
        for s in entry.get("sessions") or []:
            key = s.get("key", "?")
            for f in ("key", "name", "kind", "legiscan_session_names", "sources"):
                if not s.get(f):
                    probs.append(f"{st} {key}: missing {f}")
            if s.get("death_date") and not s.get("death_rule"):
                probs.append(f"{st} {key}: a death_date needs its death_rule")
            if s.get("kind") not in (None, "regular", "special"):
                probs.append(f"{st} {key}: kind must be regular or special")
            if rules and s.get("death_rule") and s["death_rule"] not in rules:
                probs.append(f"{st} {key}: unknown death_rule {s['death_rule']!r}")
            for f in ("convened", "adjourned_sine_die", "death_date"):
                v = s.get(f, "")
                if v and not _DATE.fullmatch(v):
                    probs.append(f"{st} {key}: {f} must be YYYY-MM-DD")
            if s.get("death_rule") == "at_adjournment" and s.get("death_date") and \
                    s.get("adjourned_sine_die") and s["death_date"] != s["adjourned_sine_die"]:
                probs.append(f"{st} {key}: at_adjournment needs death_date equal to adjourned_sine_die")
            for src in s.get("sources") or []:
                if src.get("kind") not in SOURCE_KINDS:
                    probs.append(f"{st} {key}: source kind must be one of {SOURCE_KINDS}")
                if not str(src.get("url", "")).startswith("http"):
                    probs.append(f"{st} {key}: source needs a url")
                if not src.get("quote"):
                    probs.append(f"{st} {key}: source needs the quote it rests on")
            if s.get("continuation_pattern"):
                try:
                    re.compile(s["continuation_pattern"])
                except re.error as e:
                    probs.append(f"{st} {key}: continuation_pattern: {e}")
            if s.get("reviewed_by") and s.get("reviewed_by") == s.get("drafted_by"):
                probs.append(f"{st} {key}: reviewer must differ from drafter")
            for n in s.get("legiscan_session_names") or []:
                k = (st, n.strip().lower())
                if k in seen_names:
                    probs.append(f"{st}: LegiScan session name {n!r} in {seen_names[k]} and {key}")
                seen_names[k] = key
    return probs


def selftest() -> None:
    entry = {"sessions": [
        {"key": "XX-2026", "name": "2026 Regular Session", "kind": "regular",
         "legiscan_session_names": ["2026 Regular Session"], "convened": "2026-01-10",
         "adjourned_sine_die": "2026-04-01", "death_date": "2026-04-01", "death_rule": "at_adjournment",
         "continuation_pattern": r"(?i)continued to 2027", "continued_to": "2027 Regular Session",
         "sources": [{"kind": "legislature", "url": "https://example.org/j", "quote": "sine die"}],
         "drafted_by": "a", "reviewed_by": "b"},
        {"key": "XX-2027", "name": "2027 Regular Session", "kind": "regular",
         "legiscan_session_names": ["2027 Regular Session"], "convened": "2027-01-12",
         "adjourned_sine_die": "", "death_date": "", "death_rule": "at_adjournment",
         "sources": [{"kind": "legislature", "url": "https://example.org/c", "quote": "convenes"}],
         "drafted_by": "a", "reviewed_by": "b"},
        {"key": "XX-2025", "name": "2025-2026 Session", "kind": "regular",
         "legiscan_session_names": ["2025-2026 Session"], "convened": "2025-01-08",
         "adjourned_sine_die": "2026-06-30", "death_date": "2026-12-31", "death_rule": "at_term_end",
         "sources": [{"kind": "constitution", "url": "https://example.org/k", "quote": "term"}],
         "drafted_by": "a", "reviewed_by": ""}]}
    b = {"state": "XX", "session": "2026 Regular Session", "status": "Introduced", "last_action": ""}
    t = "2026-12-11"
    assert bill_verdict(b, entry, None, t)["verdict"] == "dead_session_ended"
    assert bill_verdict(b, entry, {"sine_die": "1"}, t)["is_dead"]
    assert bill_verdict(b, entry, {"sine_die": "0"}, t)["verdict"] == "unconfirmed"
    assert bill_verdict({**b, "last_action": "Continued to 2027 in Agriculture"}, entry, None, t)["verdict"] \
        == "carried_over"
    assert bill_verdict({**b, "status": "Enrolled"}, entry, None, t)["verdict"] == "awaiting_final_action"
    assert bill_verdict({**b, "status": "Passed"}, entry, None, t)["verdict"] == "enacted"
    assert bill_verdict({**b, "status": "6"}, entry, None, t)["verdict"] == "failed"
    assert bill_verdict({**b, "session": "2027 Regular Session"}, entry, None, t)["verdict"] == "prefiled"
    assert bill_verdict({**b, "session": "2027 Regular Session", "last_action": "Left in Committee Finance"},
                        entry, None, t)["verdict"] == "unconfirmed"
    assert bill_verdict({**b, "session": "2025-2026 Session"}, entry, None, t)["verdict"] == "unconfirmed"
    entry["sessions"][2]["reviewed_by"] = "c"
    assert bill_verdict({**b, "session": "2025-2026 Session"}, entry, None, t)["verdict"] == "pending_interim"
    assert bill_verdict({**b, "session": "Other"}, entry, None, t)["verdict"] == "unconfirmed"
    assert bill_verdict(b, None, None, t)["verdict"] == "unconfirmed"
    assert config_problems({"format_version": 1, "states": {"XX": entry}}) == []


def lock_problems(lock: dict, core_path: str) -> list[str]:
    import hashlib
    with open(core_path, "rb") as fh:
        digest = hashlib.sha256(fh.read()).hexdigest()
    probs = []
    if lock.get("format_version") != FORMAT_VERSION:
        probs.append(f"lock format_version {lock.get('format_version')} != core {FORMAT_VERSION}")
    if lock.get("core_sha256") != digest:
        probs.append(f"core sha256 {digest} != lock {lock.get('core_sha256')}")
    return probs


if __name__ == "__main__":
    selftest()
    print("legislative_session_core: selftest ok")
