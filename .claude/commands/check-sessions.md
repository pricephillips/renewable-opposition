---
description: Confirm states' legislative session calendars (sine die dates, carryover rules, prefiling) so every state bill lead reads alive or dead with certainty - legislative-clerk drafts, blind-reviewer reads again, apply writes only what both agree on
argument-hint: "[states, e.g. VA or VA,MD; blank for the worklist]"
---

Confirm the session calendar in `config/legislative_sessions.json` for: $ARGUMENTS (when blank, every state that `python scripts/legislative_sessions.py worklist` lists, most leads first).

Before starting, read the docstrings of `scripts/legislative_sessions.py` and `scripts/legislative_session_core.py`, and `.claude/agents/legislative-clerk.md`.

## Why

A bill that never reached a final action dies with its session, by its state's rules. `scripts/legislative_sessions.py status` calls a bill dead only from a calendar entry that two independent readings agree on. A state without one reads "unconfirmed", never dead.

## Steps

Name the run `<today>-sessions`; packets go in `.packets/<run>/session/`. No step waits for a person.

1. **Cards.** For each state, `python scripts/legislative_sessions.py card <ST> > .packets/<run>/session/<ST>.card.json`. The card holds the sessions to cover and the fields to fill, and nothing any reading concluded.
2. **Draft.** Start a `legislative-clerk` per batch of up to eight states, with the cards, a signature `agent:legislative-clerk-<n> (Claude Code, <today>)` and the packet paths `.packets/<run>/session/<ST>.draft.json`.
3. **Second reading.** Start a `blind-reviewer` per batch with the same cards only (never a draft), a different signature, and `.packets/<run>/session/<ST>.review.json`. It reads the legislature's records itself (blind-reviewer, queue `session`).
4. **Apply.** For each state, `python scripts/legislative_sessions.py apply <ST>.draft.json <ST>.review.json`. It writes a session only where the two readings give the same convened, sine die and death dates and the same death rule, with a primary source (legislature, constitution, statute or NCSL). It prints every disputed session; those stay out and the state's bills read "unconfirmed". A dispute goes to a fresh pair of readings in the next run, never to a person.
5. **Status.** `python scripts/legislative_sessions.py check`, then `python scripts/legislative_sessions.py status`, which rewrites `data/review/state_bill_status.csv`.

## Checks, commit, PR

Run `pytest tests/test_legislative_sessions.py`. Commit `config/legislative_sessions.json` and `data/review/state_bill_status.csv` only, and open one pull request that lists the states written and the sessions disputed.
