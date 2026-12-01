"""Queue matches and their review: fixtures only, no network."""
import copy

import queue_matches as qm


def request(qid, name, status="active", county="19001", mw="100", tech="wind", **dates):
    r = {"queue_project_id": qid, "entity": "MISO", "utility": "", "q_id": qid.split(":")[-1],
         "project_name": name, "developer": "", "status": status, "technology": tech, "capacity_mw": mw,
         "request_date": dates.get("request_date", "2019-01-01"), "ia_date": "",
         "withdrawn_date": dates.get("withdrawn_date", ""), "operational_date": "", "state": "IA",
         "county": "Adair", "county_fips": county, "poi_name": ""}
    r["_core"] = qm.fm.core(name)
    r["_tech"] = qm.fm.techs(tech)
    return r


def project(name, outcome="pending", rid="S26P-1", mw="100"):
    return {"id": "con_x", "source_record_id": rid, "state": "IA", "county": "Adair County",
            "county_fips_all": "19001", "project_name": name, "technology": "wind", "capacity_mw": mw,
            "outcome": outcome, "finality_evidence": "", "source_url": "https://example.org/a"}


BY_STATE = {"IA": [
    request("miso:1", "Prairie Ridge Wind"),
    request("miso:2", "Hawkeye Ridge Wind", county="19003"),
    request("miso:3", "Corncrib Wind", status="withdrawn", withdrawn_date="2021-05-01"),
]}


def test_unreviewed_rows_follow_the_name_rules_and_the_worklist_takes_the_possible_ones():
    rows = qm.match_rows([project("Prairie Ridge Wind"), project("Hawkeye Ridge Wind", rid="S26P-2")], BY_STATE)
    by = {r["source_record_id"]: r for r in rows}
    assert by["S26P-1"]["match"] == "strong" and by["S26P-1"]["queue_project_ids"] == "miso:1"
    assert by["S26P-2"]["match"] == "possible" and by["S26P-2"]["review"] == ""
    todo = qm.worklist(rows)
    assert [w["key"] for w in todo] == ["S26P-2"] and todo[0]["why"] == "possible match"


def test_a_conflicting_strong_match_goes_first_until_a_reading_settles_it():
    rows = qm.match_rows([project("Corncrib Wind", outcome="advanced_confirmed"),
                          project("Hawkeye Ridge Wind", rid="S26P-2")], BY_STATE)
    todo = qm.worklist(rows)
    assert todo[0]["key"] == "S26P-1" and todo[0]["match"] == "strong" and todo[0]["conflict"]
    res = {"S26P-1": {"key": "S26P-1", "verdict": "same_project", "queue_project_ids": "miso:3",
                      "candidate_ids": "miso:3", "checked_on": "2026-12-01",
                      "evidence_url": "https://example.org/docket"}}
    rows = qm.match_rows([project("Corncrib Wind", outcome="advanced_confirmed")], BY_STATE, res)
    assert rows[0]["queue_project_ids"] == "miso:3" and rows[0]["matched_on"].startswith("an agreed reading")
    assert rows[0]["conflict"] and rows[0]["review"].startswith("same_project")
    assert qm.worklist(rows) == []


def test_an_agreed_reading_makes_a_possible_match_strong_and_drops_what_it_ruled_out():
    res = {"S26P-2": {"key": "S26P-2", "verdict": "same_project", "queue_project_ids": "miso:2",
                      "candidate_ids": "miso:2", "checked_on": "2026-12-01", "evidence_url": "https://e.org"}}
    rows = qm.match_rows([project("Hawkeye Ridge Wind", rid="S26P-2")], BY_STATE, res)
    assert rows[0]["match"] == "strong" and rows[0]["queue_project_ids"] == "miso:2"
    res["S26P-2"].update(verdict="different_project", queue_project_ids="")
    assert qm.match_rows([project("Hawkeye Ridge Wind", rid="S26P-2")], BY_STATE, res) == []


def test_a_request_that_appears_after_the_reading_is_still_matched():
    res = {"S26P-2": {"key": "S26P-2", "verdict": "different_project", "queue_project_ids": "",
                      "candidate_ids": "miso:2", "checked_on": "2026-12-01", "evidence_url": "https://e.org"}}
    by_state = copy.deepcopy(BY_STATE)
    by_state["IA"].append(request("miso:9", "Hawkeye Ridge Wind", county="19005"))
    rows = qm.match_rows([project("Hawkeye Ridge Wind", rid="S26P-2")], by_state, res)
    assert rows[0]["queue_project_ids"] == "miso:9" and rows[0]["match"] == "possible"


def _packet(agent, same, verdict="same_project", kind="draft"):
    return {"packet": kind, "queue": "queue_match", "key": "S26P-2", "agent": agent, "date": "2026-12-01",
            "result": "read", "verdict": verdict, "same_ids": same, "candidate_ids": ["miso:2"],
            "source_url": "https://example.org/docket", "access": "opened", "archived_url": "",
            "source_kind": "official", "evidence_date": "2020-03", "quote": "Ridge Wind, MISO J123.",
            "note": "The docket cites the queue number.", "attempts": []}


def test_card_lists_every_candidate_without_the_matchers_level():
    card = qm.card("S26P-2", projects=[project("Hawkeye Ridge Wind", rid="S26P-2")], by_state=BY_STATE)
    assert [r["queue_project_id"] for r in card["queue_requests"]] == ["miso:2"]
    assert card["expect"]["candidate_ids"] == ["miso:2"] and "match" not in card["project"]
    assert "_core" not in card["queue_requests"][0]


def test_check_ties_the_verdict_to_same_ids():
    assert qm.check(_packet("agent:queue-match-reader-1 (x)", ["miso:2"])) == []
    errs = qm.check(_packet("agent:queue-match-reader-1 (x)", [], verdict="same_project"))
    assert any("same_project names at least one" in e for e in errs)
    errs = qm.check(_packet("agent:queue-match-reader-1 (x)", ["miso:7"]))
    assert any("only ids from candidate_ids" in e for e in errs)
    assert any("agent:" in e for e in qm.check(_packet("someone", ["miso:2"])))


def test_reconcile_writes_only_when_both_readings_agree():
    d = _packet("agent:queue-match-reader-1 (x)", ["miso:2"])
    r = _packet("agent:blind-reviewer-2 (y)", ["miso:2"], kind="review")
    row, differ = qm.reconcile(d, r, "2026-12-01")
    assert differ == [] and row["queue_project_ids"] == "miso:2" and row["verdict"] == "same_project"
    assert row["reviewer"] == "agent:queue-match-reader-1 + agent:blind-reviewer-2"
    r2 = _packet("agent:blind-reviewer-2 (y)", [], verdict="different_project", kind="review")
    row, differ = qm.reconcile(d, r2, "2026-12-01")
    assert row is None and differ
    row, differ = qm.reconcile(d, _packet("agent:queue-match-reader-1 (z)", ["miso:2"], kind="review"), "x")
    assert row is None and "same agent" in differ[0]
