"""scripts/opposition_groups.py: opposition groups over time and by county
tier, in data-centers' column format (docs/opposition_groups.md)."""
import csv
import subprocess
import sys
from pathlib import Path

import opposition_groups as og

ROOT = Path(__file__).resolve().parent.parent

SCRIPT = ROOT / "scripts" / "opposition_groups.py"


def test_selftest_passes():
    r = subprocess.run([sys.executable, str(SCRIPT), "--selftest"], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr


def test_columns_start_with_the_data_center_format():
    # data-centers opposition_groups.py GROUP_COLS, COUNTY_COLS, STATE_COLS,
    # ACT_COLS (2026-12-03). Our own columns may only follow them.
    dc_group = ["group_id", "group_name", "group_type", "first_recorded", "last_recorded", "n_records",
                "n_counties", "n_states", "max_petition_signatures", "signatures_date", "signatures_source",
                "facebook", "website", "instagram", "petition_url"]
    dc_county = ["fips", "group_id", "group_name", "tier", "tier_label", "basis", "matched_on", "known_from",
                 "known_from_source"]
    dc_state = ["state", "group_id", "group_name", "n_counties_in_state", "statewide_records", "known_from",
                "known_from_source"]
    dc_act = ["group_id", "group_name", "group_type", "date", "state", "fips", "scope", "company", "project",
              "source_url", "petition_signatures", "facebook", "website", "instagram", "petition_url"]
    assert og.GROUP_COLS[:len(dc_group)] == dc_group
    assert og.COUNTY_COLS[:len(dc_county)] == dc_county
    assert og.STATE_COLS == dc_state
    assert og.ACT_COLS[:len(dc_act)] == dc_act


def test_published_files_hold_no_outcome_and_every_row_has_a_source():
    # The committed files (the autouse fixture points og.OUT_* at a temp dir).
    for name in ("opposition_group_activity.csv", "opposition_groups_county.csv"):
        path = ROOT / "data" / "processed" / name
        with path.open(encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        assert not {"outcome", "decided", "blocked_share", "success_rate"} & set(rows[0] if rows else {})
        for r in rows:
            src = r.get("source_url") or r.get("known_from_source")
            assert src.startswith("http"), r
