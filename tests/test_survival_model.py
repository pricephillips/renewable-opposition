"""scripts/survival_model.py: the registered time-to-decision model
(data-centers' design)."""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))


def test_selftest_passes():
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "survival_model.py"), "--selftest"],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr


def test_registration_carries_the_data_center_design():
    reg = json.loads((ROOT / "config" / "survival_registration.json").read_text(encoding="utf-8"))
    assert reg["min_events_for_cox"] == 25 and reg["penalizer"] == 0.5 and reg["folds"] == 5
    assert [c["name"] for c in reg["cox_inputs"]] == ["tech_wind", "tech_storage", "log_queue_capacity_mw",
                                                      "log_pop_density"]


def test_only_confirmed_decisions_are_events():
    import survival_model as sm
    m = {"source_record_id": "R", "match": "strong", "first_request_date": "2020-01-01"}
    projects = [{"id": "a", "source_record_id": "R", "outcome": "blocked_unverified", "resolution_date": "2021-05-02"},
                {"id": "b", "source_record_id": "R", "outcome": "advanced_confirmed", "resolution_date": "2021-05-02"}]
    rows, _ = sm.frame(projects, [m], [], [], [])
    assert [(r["id"], r["event"]) for r in rows] == [("a", 0), ("b", 1)]
