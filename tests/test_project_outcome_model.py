"""scripts/project_outcome_model.py: the registered project outcome model,
in data-centers outcome_model.py's output format."""
import csv
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_selftest_passes():
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "project_outcome_model.py"), "--selftest"],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr


def test_registration_fixes_label_inputs_and_gate():
    reg = json.loads((ROOT / "config" / "project_outcome_registration.json").read_text(encoding="utf-8"))
    assert reg["label"]["positive"] == "outcome blocked_confirmed"
    assert {"n", "n_positive", "auc", "brier_skill", "ece_max"} <= set(reg["gate"])
    names = [i["name"] for i in reg["inputs"]]
    assert "has_litigation" not in names  # can follow the decision


def test_committed_outputs_share_the_data_center_format():
    m = json.loads((ROOT / "data" / "model" / "project_outcome_metrics.json").read_text(encoding="utf-8"))
    assert {"n", "n_blocked", "roc_auc", "brier_skill", "ece", "gate"} <= set(m)
    assert "p50" in m["roc_auc"]
    with (ROOT / "data" / "model" / "project_outcome_predictions.csv").open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    assert rows and list(rows[0]) == ["project_id", "label_blocked", "oof_pred_blocked"]
    assert len(rows) == m["n"]
