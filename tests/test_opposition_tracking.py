"""Developers (tier 2), group leads and county opposition measures
(scripts/project_developers.py, group_leads.py, county_opposition_measures.py)."""
import csv
import subprocess
import sys
from pathlib import Path

import county_opposition_measures as com

ROOT = Path(__file__).resolve().parent.parent


def _selftest(name):
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / name), "--selftest"], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr


def test_developer_selftest():
    _selftest("project_developers.py")


def test_group_leads_selftest():
    _selftest("group_leads.py")


def test_measures_selftest():
    _selftest("county_opposition_measures.py")


def test_measures_share_the_data_center_column_names():
    # data-centers county_history_measures.py PRIMARY + SECONDARY (2026-12-04).
    dc = ["conflict_items", "conflict_years", "types_contested", "energy_conflicts", "heavy_use_conflicts",
          "strong_tactics", "named_groups", "stopped_steps", "years_since_conflict"]
    assert set(dc) <= set(com.FIELDS)


def test_published_measures_hold_no_outcome():
    path = ROOT / "data" / "processed" / "county_opposition_measures.csv"
    with path.open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    assert rows
    assert not {"outcome", "blocked", "decided", "success_rate"} & set(rows[0])
    assert all(r["stopped_steps"] == "" for r in rows)


def test_developer_rows_need_a_read_source():
    with (ROOT / "data" / "review" / "project_developers.csv").open(encoding="utf-8") as f:
        for r in csv.DictReader(f):
            assert r["source_url"].startswith("http"), r
            assert r["access"] in ("opened", "archived", ""), r
