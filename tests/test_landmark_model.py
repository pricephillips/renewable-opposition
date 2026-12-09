"""scripts/landmark_model.py: the registered landmark model (data-centers'
design), its frame counts and its date worklists."""
import csv
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_selftest_passes():
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "landmark_model.py"), "--selftest"],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr


def test_registration_carries_the_data_center_design():
    reg = json.loads((ROOT / "config" / "landmark_registration.json").read_text(encoding="utf-8"))
    assert reg["windows_days"] == [30, 60, 90, 120, 180]
    assert reg["floors"] == {"n": 40, "n_blocked": 12, "n_not_blocked": 12}


def test_no_model_is_left_behind_when_no_window_is_feasible():
    with (ROOT / "data" / "model" / "landmark_feasibility.csv").open(encoding="utf-8") as f:
        feas = list(csv.DictReader(f))
    assert feas
    if all(r["feasible"] == "no" for r in feas):
        assert not (ROOT / "data" / "model" / "landmark_metrics.json").exists()
