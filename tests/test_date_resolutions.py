"""Agreed enactment dates (data/review/date_resolutions.csv) for instruments the
source left undated: the packets that carry them, the rows they lay on, and the
batch that picks the next ones to read."""
from datetime import date

import county_labels
import pytest
import resolutions
import review_packets as rp
import verification_batch as vb

TODAY = date(2026, 11, 30)
DRAFTER = "agent:instrument-reader-1 (Claude Code, 2026-11-30)"
REVIEWER = "agent:blind-reviewer-1 (Claude Code, 2026-11-30)"
URL = "https://library.municode.com/ga/butts_county/codes/code_of_ordinances"
HEAD = "instrument_id,date_enacted,evidence_url,checked_on,reviewer,access,archived_url\n"


def row(iid="nrel:wind:13035", tech="wind", sev="4", **kw):
    return {"instrument_id": iid, "technology": tech, "state": "GA", "jurisdiction": "Butts County",
            "severity_score": sev, "date_enacted_iso": "", "date_text": "", "county_fips_all": "13035", **kw}


def _write(path, lines):
    path.write_text(HEAD + "".join(line + "\n" for line in lines), encoding="utf-8")
    return path


# ── The review file laid over the published rows ───────────────────────────

def test_an_agreed_date_lands_on_every_undated_row_and_the_label_reads_it(tmp_path):
    rows = [row(), row(tech="solar")]
    assert county_labels.year_of(rows[0]) is None
    f = _write(tmp_path / "d.csv", [f"nrel:wind:13035,2019-05-02,{URL},2026-11-30,a + b,opened,"])
    assert resolutions.apply_date_resolutions(rows, f) == []
    for r in rows:
        assert r["date_enacted_iso"] == "2019-05-02" and r["date_evidence_url"] == URL
        assert r["date_checked_on"] == "2026-11-30" and county_labels.year_of(r) == 2019


def test_a_published_date_is_kept_and_a_contradicting_one_is_an_error(tmp_path):
    dated = row(date_enacted_iso="2019-05")
    f = _write(tmp_path / "d.csv", [f"nrel:wind:13035,2019-05-02,{URL},2026-11-30,a + b,opened,"])
    assert resolutions.apply_date_resolutions([dated], f) == []
    assert dated["date_enacted_iso"] == "2019-05" and "date_evidence_url" not in dated
    g = _write(tmp_path / "e.csv", [f"nrel:wind:13035,2021,{URL},2026-11-30,a + b,opened,"])
    assert "contradicts" in resolutions.apply_date_resolutions([row(date_enacted_iso="2019-05")], g)[0]


@pytest.mark.parametrize("line, msg", [
    (f"nrel:wind:99999,2019,{URL},2026-11-30,a + b,opened,", "no restriction"),
    (f"nrel:wind:13035,May 2019,{URL},2026-11-30,a + b,opened,", "YYYY"),
    (f"nrel:wind:13035,2027-01,{URL},2026-11-30,a + b,opened,", "after the reading"),
    ("nrel:wind:13035,2019,,2026-11-30,a + b,opened,", "evidence_url"),
    (f"nrel:wind:13035,2019,{URL},2026-11-30,a + b,snippet,", "never dates"),
])
def test_a_bad_date_row_is_an_error_and_changes_nothing(tmp_path, line, msg):
    r = row()
    errors = resolutions.apply_date_resolutions([r], _write(tmp_path / "d.csv", [line]))
    assert len(errors) == 1 and msg in errors[0] and r["date_enacted_iso"] == ""


def test_the_real_file_exists_with_the_columns_the_packets_write():
    assert resolutions.DATE_PATH.read_text(encoding="utf-8").splitlines()[0].split(",") == resolutions.DATE_FIELDS


# ── Packets ─────────────────────────────────────────────────────────────────

def card():
    return rp.build_card("date", "nrel:wind:13035", [row()], [], [], [])


def reading(packet="draft", agent=DRAFTER, **kw):
    p = {"packet": packet, "queue": "date", "key": "nrel:wind:13035", "agent": agent, "date": "2026-11-30",
         "result": "read", "source_url": URL, "access": "opened", "archived_url": "", "source_kind": "minutes",
         "document": "Butts County Board of Commissioners, minutes of 2019-05-02", "relation": "adopts",
         "quote": "Motion carried to adopt the amendment prohibiting wind energy facilities.",
         "fields": [{"field": "date_enacted_iso", "record": "", "document": "2019-05-02", "agrees": False}],
         "date_enacted": "2019-05-02", "note": "The board adopted the prohibition on 2 May 2019.", "attempts": []}
    p.update(kw)
    return p


def test_the_date_card_carries_the_record_and_points_at_the_date_file():
    c = card()
    assert c["queue"] == "date" and c["review_file"].endswith("date_resolutions.csv")
    assert c["record"]["severity_score"] == "4"


def test_a_date_packet_needs_a_date_from_the_instrument_or_its_adoption():
    assert rp.check_packet(reading(), TODAY) == ([], [])
    assert any("date_enacted" in e for e in rp.check_packet(reading(date_enacted="May 2019"), TODAY)[0])
    assert any("after the reading" in e for e in rp.check_packet(reading(date_enacted="2027"), TODAY)[0])
    assert any("amends" in e for e in rp.check_packet(reading(relation="amends"), TODAY)[0])
    assert any("source_kind" in e for e in rp.check_packet(reading(source_kind="news"), TODAY)[0])


def test_agreeing_dates_write_the_more_precise_one_and_differing_years_dispute():
    res = rp.reconcile(card(), reading(), reading("review", REVIEWER, date_enacted="2019-05"), [], TODAY)
    assert res["result"] == "written" and res["differences"] == []
    assert list(res["row"]) == resolutions.DATE_FIELDS
    assert res["row"]["date_enacted"] == "2019-05-02" and res["row"]["reviewer"] == f"{DRAFTER} + {REVIEWER}"
    bad = rp.reconcile(card(), reading(), reading("review", REVIEWER, date_enacted="2018"), [], TODAY)
    assert bad["result"] == "disputed" and bad["row"] is None
    assert bad["differences"][0].startswith("date_enacted")


# ── The batch ───────────────────────────────────────────────────────────────

def test_severe_undated_instruments_come_first_and_dated_ones_never():
    published = [row("a", sev="2"), row("b", sev="3", county_fips_all="13035;13037"), row("c", sev="4"),
                 row("d", sev="4", date_text="adopted 2012"), row("e", sev="4")]
    work = [{"instrument_id": "e", "priority": "1", "located_url": "https://e.example.gov/o.pdf"}]
    rows = vb.date_rows(published, work, [{"instrument_id": "c"}])
    assert [r["instrument_id"] for r in rows] == ["e", "b", "a"]
    batch = vb.pick([], [], [{"date": "2026-11-29", "queue": "date", "key": "e", "outcome": "not_read"}],
                    TODAY, 0, 0, dates=rows, n_dates=5)
    assert [(b["queue"], b["key"]) for b in batch] == [("date", "b"), ("date", "a")]
