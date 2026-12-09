"""scripts/opposition_intensity.py: sourced counts of people taking part in
local opposition (data-centers' kinds and columns)."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))


def test_selftest_passes():
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "opposition_intensity.py"), "--selftest"],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr


def test_every_count_quotes_its_record():
    import opposition_intensity as oi
    rows = oi.build([{"id": "c1", "description": "About 200 residents packed the gym.",
                      "source_url": "https://x.example/1"}], [], [])
    assert len(rows) == 1 and rows[0]["phrase"] in "About 200 residents packed the gym."
    assert rows[0]["source_url"] == "https://x.example/1"


def test_no_outcome_or_score_column():
    import opposition_intensity as oi
    assert not {"outcome", "score", "blocked", "severity_score"} & set(oi.FIELDS)
    assert set(oi.KINDS) == {"turnout", "rally", "speakers", "comments", "petition_signatures", "group_members"}
