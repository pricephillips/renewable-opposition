"""Offline tests for the state legislative session model
(scripts/legislative_session_core.py, scripts/legislative_sessions.py) and its
LegiScan cross-check in scripts/fetch_legiscan.py. No query is sent."""
import json
from datetime import date

import fetch_legiscan as fl
import legislative_session_core as core
import legislative_sessions as ls
import pytest

TODAY = date(2026, 12, 11)


def test_core_selftest_and_lock():
    core.selftest()
    assert core.lock_problems(json.loads(ls.LOCK.read_text()), core.__file__) == []


def test_the_committed_calendar_passes_its_checks():
    assert ls.check(ls.load_config()) == []


def test_every_committed_session_was_read_twice():
    for st, entry in ls.load_config()["states"].items():
        for s in entry["sessions"]:
            assert core.verified(s), f"{st} {s['key']}: needs a drafter and a different reviewer"
            assert any(src["kind"] in core.PRIMARY_KINDS for src in s["sources"]), st


def _session(**kw):
    base = {"key": "XX-2026", "name": "2026 Session", "kind": "regular",
            "legiscan_session_names": ["2026 Regular Session"], "convened": "2026-01-10",
            "adjourned_sine_die": "2026-04-01", "death_date": "2026-04-01", "death_rule": "at_adjournment",
            "sources": [{"kind": "legislature", "url": "https://example.org/j", "quote": "sine die"}]}
    return {**base, **kw}


def _bill(**kw):
    return {"bill_id": "1", "state": "XX", "session": "2026 Regular Session", "bill_number": "HB1",
            "status": "Introduced", "last_action": "Referred to Energy", **kw}


def test_a_bill_is_never_dead_on_an_unreviewed_entry():
    entry = {"sessions": [_session(drafted_by="a", reviewed_by="")]}
    v = core.bill_verdict(_bill(), entry, None, TODAY)
    assert v["verdict"] == "unconfirmed" and not v["is_dead"]


def test_a_news_source_alone_never_kills_a_bill():
    entry = {"sessions": [_session(drafted_by="a", reviewed_by="b",
                                   sources=[{"kind": "news", "url": "https://n.example", "quote": "x"}])]}
    assert core.bill_verdict(_bill(), entry, None, TODAY)["verdict"] == "unconfirmed"


def test_legiscan_saying_the_session_is_open_blocks_a_death():
    entry = {"sessions": [_session(drafted_by="a", reviewed_by="b")]}
    assert core.bill_verdict(_bill(), entry, {"sine_die": "1"}, TODAY)["verdict"] == "dead_session_ended"
    v = core.bill_verdict(_bill(), entry, {"sine_die": "0"}, TODAY)
    assert v["verdict"] == "unconfirmed" and v["conflict"] == "legiscan_not_sine_die"


def test_a_two_year_term_keeps_bills_alive_until_it_ends():
    entry = {"sessions": [_session(drafted_by="a", reviewed_by="b", death_rule="at_term_end",
                                   adjourned_sine_die="", death_date="2027-01-13")]}
    v = core.bill_verdict(_bill(), entry, None, TODAY)
    assert v["verdict"] == "pending_in_session" and "2027-01-13" in v["label"]
    assert core.bill_verdict(_bill(), entry, None, "2027-01-13")["verdict"] == "dead_session_ended"


def test_statuses_join_leads_to_the_calendar_and_legiscan_flags():
    cfg = {"format_version": 1, "states": {"XX": {"sessions": [_session(drafted_by="a", reviewed_by="b")]}}}
    rows = ls.statuses([_bill()], cfg, [{"state": "XX", "session_name": "2026 Regular Session",
                                         "sine_die": "1"}], TODAY)
    assert rows[0]["verdict"] == "dead_session_ended" and rows[0]["is_dead"] == "yes"
    assert rows[0]["legiscan_sine_die"] == "1" and rows[0]["source_url"] == "https://example.org/j"


@pytest.mark.parametrize("d, r, differs", [
    ({"death_date": "2026-04-01"}, {"death_date": "2026-04-02"}, ["death_date"]),
    ({"death_rule": "at_term_end"}, {"death_rule": "at_adjournment"}, ["death_rule"]),
    ({"convened": "2026-01-10"}, {"convened": "2027-01-10"}, ["convened"]),
    ({"convened": "2026-01-10"}, {"convened": "2026-01-11"}, []),
    ({"death_rule": "at_term_end", "death_date": "2026-11-30", "adjourned_sine_die": "2026-11-30"},
     {"death_rule": "at_term_end", "death_date": "2026-11-30", "adjourned_sine_die": ""}, []),
])
def test_readings_must_agree_on_what_changes_a_verdict(d, r, differs):
    diffs, _ = ls.verdict_differences(_session(**d), _session(**r), TODAY.isoformat())
    assert diffs == differs


def test_two_future_death_dates_keep_the_later():
    diffs, merged = ls.verdict_differences(_session(death_rule="at_term_end", death_date="2027-01-05"),
                                           _session(death_rule="at_term_end", death_date="2027-01-06"),
                                           TODAY.isoformat())
    assert diffs == [] and merged["death_date"] == "2027-01-06"


def test_apply_writes_only_agreed_sessions_with_both_signatures():
    cfg = {"format_version": 1, "death_rules": {"at_adjournment": "", "at_term_end": ""}, "states": {}}
    special = _session(key="XX-SP", name="Special", kind="special", legiscan_session_names=["Special 1"],
                       convened="2026-05-01", adjourned_sine_die="2026-05-03", death_date="2026-05-03")
    draft = {"state": "XX", "signature": "a", "sessions": [_session(), special]}
    review = {"state": "XX", "signature": "b",
              "sessions": [_session(), {**special, "adjourned_sine_die": "2026-05-04", "death_date": "2026-05-04"}]}
    written, disputed = ls.apply(cfg, draft, review, TODAY)
    assert written == ["XX XX-2026"] and len(disputed) == 1
    s = cfg["states"]["XX"]["sessions"][0]
    assert s["drafted_by"] == "a" and s["reviewed_by"] == "b" and core.config_problems(cfg) == []
    with pytest.raises(SystemExit):
        ls.apply(cfg, draft, {**review, "signature": "a"}, TODAY)


class SessionListClient:
    def __init__(self):
        self.calls, self.queries = [], 0

    def call(self, op, **params):
        self.calls.append((op, params))
        self.queries += 1
        return {"status": "OK", "sessions": [{"session_id": 7, "sine_die": 1, "prefile": 0, "prior": 1}]}


def test_legiscan_is_asked_only_where_the_calendar_says_bills_died():
    cal = {"legiscan_session_check": {"refresh_days": 30, "max_calls_per_run": 5},
           "states": {"XX": {"sessions": [_session()]}, "YY": {"sessions": [
               _session(legiscan_session_names=["2027 Session"], death_date="")]}}}
    known = {"7": {"session_id": "7", "state": "XX", "session_name": "2026 Regular Session", "sine_die": ""},
             "8": {"session_id": "8", "state": "YY", "session_name": "2027 Session", "sine_die": ""},
             "9": {"session_id": "9", "state": "ZZ", "session_name": "2026 Regular Session", "sine_die": ""}}
    assert fl.sine_die_states(known, cal, TODAY) == ["XX"]
    client = SessionListClient()
    stats = {"errors": [], "session_lists_read": 0}
    fl._check_sine_die(client, known, cal, TODAY, stats)
    assert client.calls == [("getSessionList", {"state": "XX"})]
    assert known["7"]["sine_die"] == "1" and known["7"]["sine_die_checked_on"] == TODAY.isoformat()
    # Read once: the flag is 1 now, so the next run asks nothing.
    assert fl.sine_die_states(known, cal, TODAY) == []
