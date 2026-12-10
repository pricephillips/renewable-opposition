"""scripts/trigger_backtest.py: the registered trigger backtest (data-centers'
design, with a county-year unit)."""
import csv
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))


def test_selftest_passes():
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "trigger_backtest.py"), "--selftest"],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr


def test_registration_names_known_triggers_and_grades():
    import trigger_backtest as tb
    reg = json.loads((ROOT / "config" / "trigger_backtest_registration.json").read_text(encoding="utf-8"))
    assert all(t["id"] in tb.CONDITIONS and t["label"] for t in reg["triggers"])
    assert all(u["reason"] for u in reg["untested"])
    assert reg["grades"]["min_hits_a"] > reg["grades"]["min_hits_c"]
    assert reg["years"]["first"] < reg["years"]["last"]


def test_no_trigger_reads_its_own_year():
    import trigger_backtest as tb
    h = {"standard": {"1": [(2021, None)]}, "severe": {"2": [(2021, None)]}, "contested": {"1": [(2021, None)]},
         "strong": {"1": [(2021, None)]}, "group": {"1": [(2021, None)]}, "queue": {"1": [(2021, 900.0)]}}
    for tid in tb.CONDITIONS:
        spec = {"years_back": 0 if tid == "named_group" else 1, "min_mw": 300}
        assert tb.condition(tid, spec, "1", 2021, h, ["2"], ["2"]) is None, tid
        assert tb.condition(tid, spec, "1", 2022, h, ["2"], ["2"]) == 2021, tid


def test_evidence_file_lists_every_trigger():
    path = ROOT / "data" / "model" / "trigger_evidence.csv"
    if not path.exists():
        return
    reg = json.loads((ROOT / "config" / "trigger_backtest_registration.json").read_text(encoding="utf-8"))
    rows = list(csv.DictReader(path.open(encoding="utf-8")))
    assert [r["trigger"] for r in rows] == [t["id"] for t in reg["triggers"]] + [u["id"] for u in reg["untested"]]
    assert {r["grade"] for r in rows} <= {"A", "B", "C", "D", "untested"}
