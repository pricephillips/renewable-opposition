"""Project outcome model: which recorded traits of past contested projects go
with a confirmed block rather than a confirmed advance (R4).

The renewables counterpart of data-centers' outcome_model.py (its "cost model
(blocked or advanced)"; Price, 2026-12-08: "Keep building out the renewable
model, use the dc one as a template"). The code is this repository's own.
The outputs share that model's format: metrics keys n, n_blocked,
roc_auc.p50, brier_skill and ece, and prediction columns project_id,
label_blocked and oof_pred_blocked, so either repository's tooling can read
the other's.

Everything about the fit is fixed in config/project_outcome_registration.json,
committed before the first fit: the label (blocked_confirmed against
advanced_confirmed), the inputs, the estimator, the validation and the gate.
A change after the first fit is a dated amendment there.

What it is not. A retrospective association on decided cases. It is not a
forecast for any pending project, says nothing about cause, is never
multiplied into a cost and stays internal (data-centers' refused_columns.py
keeps model outputs from clients). The gate says only whether the
associations are stable and calibrated enough to describe in the report.

Outputs (data/model/):
  project_outcome_features.csv     the exact input matrix, one row per project
  project_outcome_predictions.csv  out-of-fold predictions
  project_outcome_metrics.json     metrics and the gate's verdict
  project_outcome_report.md        the internal report

Usage
  python scripts/project_outcome_model.py
  python scripts/project_outcome_model.py --selftest
"""
from __future__ import annotations

import json
import math
import re
import statistics as st
import sys

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import GroupKFold, RepeatedStratifiedKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

import calibration_gate as cg
import group_registry as gr
from common import PROCESSED_DIR, ROOT, read_csv, write_csv

REGISTRATION = ROOT / "config" / "project_outcome_registration.json"
COVARIATES = ROOT / "data" / "reference" / "county_covariates.csv"
OUT_DIR = ROOT / "data" / "model"
POS, NEG = "blocked_confirmed", "advanced_confirmed"
SEED = 20261208


def _s(v) -> str:
    return "" if v is None else str(v).strip()


def _f(v) -> float | None:
    try:
        x = float(_s(v).replace(",", ""))
    except ValueError:
        return None
    return x if math.isfinite(x) else None


def raw_inputs(project: dict, cov: dict) -> dict:
    """The registered inputs before fold filling (None where missing)."""
    tech = set(t.strip() for t in _s(project.get("technology")).split(";"))
    cap = _f(project.get("capacity_mw"))
    m = re.search(r"\b(19|20)\d{2}\b", _s(project.get("event_date_text")))
    c = cov.get(_s(project.get("county_fips")), {})
    dens, inc = _f(c.get("pop_density_sqmi")), _f(c.get("median_hh_income"))
    return {
        "tech_solar": float("solar" in tech), "tech_wind": float("wind" in tech),
        "tech_storage": float("battery_storage" in tech),
        "log_capacity_mw": math.log1p(cap) if cap is not None and cap >= 0 else None,
        "capacity_missing": float(cap is None),
        "event_year": float(m.group(0)) if m else None,
        "named_group": float(bool(gr.split(project.get("opposition_groups")) and gr.urls(project.get("group_sources")))),
        "log_pop_density": math.log1p(dens) if dens is not None and dens >= 0 else None,
        "pct_bachelors_plus": _f(c.get("pct_bachelors_plus")),
        "log_median_hh_income": math.log(inc) if inc and inc > 0 else None,
        "dem_share_2p_2020": _f(c.get("dem_share_2p_2020")),
    }


def frame(projects, covariates, names):
    cov = {_s(r.get("county_fips")): r for r in covariates}
    rows = []
    for p in projects:
        o = _s(p.get("outcome"))
        if o not in (POS, NEG):
            continue
        rows.append({"project_id": _s(p.get("id")), "state": _s(p.get("state")).upper(),
                     "label_blocked": int(o == POS), **raw_inputs(p, cov)})
    x = np.array([[np.nan if r[n] is None else r[n] for n in names] for r in rows], dtype=float)
    y = np.array([r["label_blocked"] for r in rows], dtype=int)
    return rows, x, y


def fill(train: np.ndarray, test: np.ndarray):
    """Fill missing values with the training fold's column medians."""
    med = np.nanmedian(train, axis=0)
    med = np.where(np.isnan(med), 0.0, med)
    return (np.where(np.isnan(train), med, train), np.where(np.isnan(test), med, test))


def estimator():
    return make_pipeline(StandardScaler(), LogisticRegression(C=1.0, max_iter=2000))


def fit(x: np.ndarray, y: np.ndarray, groups: list[str], names: list[str]) -> dict:
    rskf = RepeatedStratifiedKFold(n_splits=5, n_repeats=10, random_state=SEED)
    aucs, coefs = [], []
    oof_sum, oof_n = np.zeros(len(y)), np.zeros(len(y))
    for tr, te in rskf.split(x, y):
        a, b = fill(x[tr], x[te])
        m = estimator().fit(a, y[tr])
        p = m.predict_proba(b)[:, 1]
        oof_sum[te] += p
        oof_n[te] += 1
        aucs.append(roc_auc_score(y[te], p))
        coefs.append(m[-1].coef_[0].copy())
    oof = oof_sum / np.maximum(oof_n, 1)
    # States held out.
    state_auc = None
    if len(set(groups)) >= 5:
        pred = np.zeros(len(y))
        for tr, te in GroupKFold(n_splits=5).split(x, y, groups):
            a, b = fill(x[tr], x[te])
            pred[te] = estimator().fit(a, y[tr]).predict_proba(b)[:, 1]
        state_auc = float(roc_auc_score(y, pred))
    q = np.percentile(aucs, [10, 50, 90])
    cf = np.array(coefs)
    importance = []
    for j, n in enumerate(names):
        col = cf[:, j]
        importance.append({"input": n, "coef_median": float(np.median(col)),
                           "coef_p10": float(np.percentile(col, 10)), "coef_p90": float(np.percentile(col, 90)),
                           "same_sign_share": float(max((col > 0).mean(), (col < 0).mean()))})
    importance.sort(key=lambda r: -abs(r["coef_median"]))
    g = cg.gate(list(map(float, oof)), list(map(int, y)))
    return {"oof": oof, "auc": {"p10": float(q[0]), "p50": float(q[1]), "p90": float(q[2])},
            "auc_states_held_out": state_auc, "importance": importance, "calibration": g}


def verdict(n: int, pos: int, res: dict, gate: dict) -> tuple[str, list[str]]:
    reasons = []
    cal = res["calibration"]
    bss = cal.get("brier_skill_score")
    ece = cal.get("ece")
    if n < gate["n"]:
        reasons.append(f"n {n} < {gate['n']}")
    if pos < gate["n_positive"]:
        reasons.append(f"blocked cases {pos} < {gate['n_positive']}")
    if res["auc"]["p50"] < gate["auc"]:
        reasons.append(f"median AUC {res['auc']['p50']:.3f} < {gate['auc']}")
    if bss is not None and bss < gate["brier_skill"]:
        reasons.append(f"Brier skill {bss:.3f} < {gate['brier_skill']}")
    if ece is not None and ece > gate["ece_max"]:
        reasons.append(f"ECE {ece:.3f} > {gate['ece_max']}")
    return ("PASS" if not reasons else "HOLD"), reasons


def report(reg, n, pos, res, status, reasons) -> str:
    cal = res["calibration"]
    bss = cal.get("brier_skill_score")
    lines = [
        "# Project outcome model (internal)", "",
        "Which recorded traits of past contested projects go with a confirmed block rather than a confirmed "
        "advance. This is an association on decided cases. It is not a forecast for any project, it says "
        "nothing about cause, and it is never multiplied into a cost. Registration: "
        "`config/project_outcome_registration.json` (registered " + reg["registered"] + ").", "",
        f"- Projects: {n} decided ({pos} blocked, {n - pos} advanced).",
        f"- AUC over 50 folds (5-fold, 10 repeats): p10 {res['auc']['p10']:.3f}, median {res['auc']['p50']:.3f}, "
        f"p90 {res['auc']['p90']:.3f}.",
        f"- AUC with whole states held out: "
        + (f"{res['auc_states_held_out']:.3f}." if res["auc_states_held_out"] is not None else "not computed."),
        f"- Out-of-fold Brier skill against the base rate: {bss:.3f}; ECE (5 bins): {cal.get('ece'):.3f}.",
        f"- Gate (data-centers' outcome model floors): **{status}**"
        + (" (" + "; ".join(reasons) + ")." if reasons else "."), "",
        "## Inputs, by size of association", "",
        "Coefficients are on standardized inputs; a positive one goes with a block. Same-sign share is the "
        "share of the 50 fits in which the coefficient kept the sign of its majority.", "",
        "| Input | Median coefficient | p10 to p90 | Same-sign share |", "|---|---|---|---|"]
    for r in res["importance"]:
        lines.append(f"| `{r['input']}` | {r['coef_median']:+.3f} | {r['coef_p10']:+.3f} to {r['coef_p90']:+.3f} "
                     f"| {r['same_sign_share']:.2f} |")
    lines += ["", "## Limits", "",
              "- The decided cases are those a source reported and an agent confirmed, not a sample of all projects.",
              "- Dates are mostly years, so no input is cut at the decision date; inputs that can follow the "
              "decision (litigation, state law, the county score) were left out at registration.",
              "- Nothing here reaches a page or a client.", ""]
    return "\n".join(lines)


def run(projects=None, covariates=None, write=True) -> dict:
    reg = json.loads(REGISTRATION.read_text(encoding="utf-8"))
    names = [i["name"] for i in reg["inputs"]]
    projects = read_csv(PROCESSED_DIR / "contested_projects.csv") if projects is None else projects
    covariates = read_csv(COVARIATES) if covariates is None else covariates
    rows, x, y = frame(projects, covariates, names)
    n, pos = len(y), int(y.sum())
    res = fit(x, y, [r["state"] for r in rows], names)
    status, reasons = verdict(n, pos, res, reg["gate"])
    cal = res["calibration"]
    metrics = {"model": "project_outcome", "registration": reg["registered"], "n": n, "n_blocked": pos,
               "roc_auc": res["auc"], "auc_states_held_out": res["auc_states_held_out"],
               "brier": cal.get("brier"), "brier_skill": cal.get("brier_skill_score"),
               "ece": cal.get("ece"), "gate": status, "gate_reasons": reasons,
               "importance": res["importance"]}
    if write:
        OUT_DIR.mkdir(parents=True, exist_ok=True)
        write_csv(OUT_DIR / "project_outcome_features.csv",
                  [{k: ("" if v is None else v) for k, v in r.items()} for r in rows],
                  ["project_id", "state", "label_blocked"] + names)
        write_csv(OUT_DIR / "project_outcome_predictions.csv",
                  [{"project_id": r["project_id"], "label_blocked": r["label_blocked"],
                    "oof_pred_blocked": round(float(p), 4)} for r, p in zip(rows, res["oof"])],
                  ["project_id", "label_blocked", "oof_pred_blocked"])
        (OUT_DIR / "project_outcome_metrics.json").write_text(json.dumps(metrics, indent=2, sort_keys=True) + "\n",
                                                              encoding="utf-8")
        (OUT_DIR / "project_outcome_report.md").write_text(report(reg, n, pos, res, status, reasons), encoding="utf-8")
    return metrics


def selftest() -> int:
    rng = np.random.default_rng(1)
    projects, cov = [], []
    states = ["IA", "OH", "NY", "CA", "TX", "PA", "MI"]
    for i in range(160):
        blocked = i % 2
        f = f"{19000 + i:05d}"
        cov.append({"county_fips": f, "pop_density_sqmi": str(50 + 400 * blocked + rng.normal(0, 80)),
                    "median_hh_income": "60000", "pct_bachelors_plus": "0.3", "dem_share_2p_2020": "0.5"})
        projects.append({"id": f"p{i}", "state": states[i % 7], "county_fips": f,
                         "outcome": POS if blocked else NEG, "technology": "solar" if i % 3 else "wind",
                         "capacity_mw": "" if i % 10 == 0 else "100", "event_date_text": "2021"})
    projects.append({"id": "pend", "outcome": "pending"})
    m = run(projects, cov, write=False)
    checks = [
        ("pending projects left out", m["n"] == 160),
        ("a real association is found", m["roc_auc"]["p50"] > 0.8),
        ("density carries it", m["importance"][0]["input"] == "log_pop_density"),
        ("format keys shared with data-centers", all(k in m for k in ("n", "n_blocked", "roc_auc", "brier_skill", "ece"))),
        ("gate reads the floors", m["gate"] in ("PASS", "HOLD")),
    ]
    bad = [c for c, ok in checks if not ok]
    for c, ok in checks:
        print(("PASS " if ok else "FAIL ") + c)
    print(f"{len(checks) - len(bad)}/{len(checks)} passed")
    return 1 if bad else 0


def main(argv) -> int:
    if "--selftest" in argv:
        return selftest()
    m = run()
    print(f"Project outcome model: n {m['n']} ({m['n_blocked']} blocked), median AUC {m['roc_auc']['p50']:.3f}, "
          f"states held out {m['auc_states_held_out']}, Brier skill {m['brier_skill']:.3f}, ECE {m['ece']:.3f}: "
          f"{m['gate']}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
