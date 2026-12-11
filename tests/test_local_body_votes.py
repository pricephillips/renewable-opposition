"""scripts/local_body_votes.py: sourced local body votes (data-centers' codebook)."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))


def test_selftest_passes():
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "local_body_votes.py"), "--selftest"],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr


def test_every_vote_quotes_its_record():
    import local_body_votes as lv
    text = "On May 2, 2024, the county commission voted 3-2 to deny the solar permit."
    rows = lv.build([{"id": "c1", "state": "KS", "description": text, "source_url": "https://x.example/1"}], [])
    assert len(rows) == 1
    r = rows[0]
    assert r["sentence"] == text and r["source_url"] == "https://x.example/1"
    assert (r["votes_for"], r["votes_against"], r["split"], r["direction"]) == (3, 2, 1, "restrict")
    assert r["act_date"] == "2024-05-02" and r["date_basis"] == "sentence_day"


def test_codes_follow_data_centers_and_no_names_or_scores():
    import local_body_votes as lv
    assert lv.DIRECTIONS == ("restrict", "regulate", "advance", "procedural", "unclear")
    assert not {"person_name", "person_title", "outcome", "score", "severity_score"} & set(lv.FIELDS)
