"""Stage three of the model program: the promotion rule
(scripts/headwind_promotion.py) and the drift check (scripts/model_scorecard.py)."""
import json

import numpy as np

import headwind_promotion as hp
import model_scorecard as sc
from common import ROOT


def spec(**s3):
    rule = {"auc_gain_min": 0.01, "years_needed": 2, "calibration_stage": "pilot", "shuffles": 5, "seed": 0,
            "candidates": []}
    rule.update(s3)
    return {"stage_two": {"first_train_year": 2010, "test_years": [2022, 2023, 2024], "C": 1.0},
            "stage_three": rule, "stages": [{"stage": "pilot", "ece_max": 0.10}]}


def panel(seed=0, n=600):
    """Columns: a (the pool's signal), b (a real added signal), noise (none)."""
    rng = np.random.default_rng(seed)
    p = {}
    for t in range(2010, 2025):
        x = rng.normal(size=(n, 3))
        z = -3.0 + 1.0 * x[:, 0] + 1.2 * x[:, 1]
        y = (rng.random(n) < 1 / (1 + np.exp(-z))).astype(int)
        p[t] = {"fips": [str(i) for i in range(n)], "x": x, "y": y, "y4": y}
    return p


NAMES = ["a", "b", "noise"]


def test_candidates_are_new_inputs_then_the_config_list_once_each():
    s = {"stage_three": {"candidates": ["x", "in_a", "pool_var"]}}
    assert hp.candidates(s, ["pool_var"], ["in_a", "pool_var", "in_b"]) == ["in_a", "in_b", "x"]


def test_a_real_signal_is_promoted_and_noise_is_not():
    out = hp.run(panel(), NAMES, ["a"], ["b", "noise"], spec())
    by = {t["candidate"]: t for t in out["trials"]}
    assert by["b"]["promote"] and all(by["b"]["checks"].values())
    assert by["b"]["median_auc_gain"] > by["b"]["best_control_gain"]
    assert not by["noise"]["promote"] and not by["noise"]["checks"]["gain"]
    assert out["promote"] == ["b"]
    assert list(by["b"]["years"]) == ["2022", "2023", "2024"]
    md = hp.report(out)
    assert "| b | 3 |" in md and "Promoted: b." in md


def test_verdict_rules():
    years = {str(t): {"auc_gain": g, "ece_champion": 0.01, "ece_challenger": e}
             for t, g, e in ((2022, 0.02, 0.01), (2023, 0.02, 0.01), (2024, 0.0, 0.01))}
    s3 = spec()["stage_three"]
    ok = hp.verdict(years, [[0.0, 0.0, 0.0]], {"a": [1, 1, 1]}, {"a": [1, 1, 1], "c": [1, 1, 1]}, "c", s3, 0.1)
    assert ok["promote"]
    # Beaten by a shuffled control.
    assert not hp.verdict(years, [[0.03, 0.03, 0.03]], {"a": [1, 1, 1]}, {"a": [1, 1, 1], "c": [1, 1, 1]},
                          "c", s3, 0.1)["checks"]["controls"]
    # A pool variable loses its stable sign.
    lost = hp.verdict(years, [[0.0]], {"a": [1, 1, 1]}, {"a": [1, -1, 1], "c": [1, 1, 1]}, "c", s3, 0.1)
    assert lost["pool_signs_lost"] == ["a"] and not lost["promote"]
    # The candidate's own sign flips.
    assert not hp.verdict(years, [[0.0]], {"a": [1, 1, 1]}, {"a": [1, 1, 1], "c": [1, -1, 1]},
                          "c", s3, 0.1)["checks"]["signs"]
    # Worse calibration than the pool alone.
    bad = {k: dict(v, ece_challenger=0.5) for k, v in years.items()}
    assert not hp.verdict(bad, [[0.0]], {"a": [1, 1, 1]}, {"a": [1, 1, 1], "c": [1, 1, 1]},
                          "c", s3, 0.1)["checks"]["calibration"]


def test_a_candidate_without_values_is_listed_not_trialled():
    p = panel()
    for t in p:
        p[t]["x"][:, 2] = np.nan
    out = hp.run(p, NAMES, ["a"], ["noise"], spec())
    assert out["trials"] == [] and out["no_values"] == ["noise"]
    assert "Not trialled" in hp.report(out)


def test_no_candidate_report():
    out = hp.run(panel(), NAMES, ["a", "b"], [], spec())
    assert out["promote"] == [] and "No candidate is waiting" in hp.report(out)
    assert set(out["champion_signs"]) == {"a", "b"} and out["champion_unstable"] == []


def test_the_real_config_has_a_promotion_rule_and_drift_limits():
    m = json.loads((ROOT / "config" / "model_program.json").read_text())["models"]["headwind_county"]
    s3 = m["stage_three"]
    assert s3["auc_gain_min"] == 0.01 and s3["shuffles"] == 10
    assert s3["years_needed"] <= len(m["stage_two"]["test_years"])
    assert s3["calibration_stage"] in {s["stage"] for s in m["stages"]}
    assert m["drift"]["band_column"] in m["band"]["columns"]


# ── Drift ───────────────────────────────────────────────────────────────────
def rows(scores, bands):
    return [{"county_fips": str(i), "rank_score": str(s), "headwind_band": b}
            for i, (s, b) in enumerate(zip(scores, bands))]


LIMITS = {"min_rank_correlation": 0.9, "band_column": "headwind_band", "max_band_moved_share": 0.10}


def test_spearman_and_ties():
    assert abs(sc.spearman([1, 2, 3, 4], [10, 20, 30, 40]) - 1) < 1e-12
    assert abs(sc.spearman([1, 2, 3, 4], [4, 3, 2, 1]) + 1) < 1e-12
    assert sc._ranks([5, 1, 5]) == [2.5, 1.0, 2.5]
    assert sc.spearman([1, 2], [1, 2]) is None


def test_drift_flags_a_reordered_ranking_and_band_moves():
    a = rows(range(10), ["lower"] * 5 + ["higher"] * 5)
    same = sc.drift(a, rows(range(10), ["lower"] * 5 + ["higher"] * 5), LIMITS)
    assert not same["flagged"] and same["rank_correlation"] == 1.0 and same["band_moved"] == 0
    moved = sc.drift(a, rows(reversed(range(10)), ["higher"] * 5 + ["lower"] * 5), LIMITS)
    assert moved["flagged"] and len(moved["reasons"]) == 2 and moved["band_moved_share"] == 1.0
    # Only counties both vintages hold, and only banded ones, count.
    part = sc.drift(a, rows(range(10), ["lower"] * 5 + [""] * 5)[:8], LIMITS)
    assert part["counties"] == 8 and part["banded"] == 5
