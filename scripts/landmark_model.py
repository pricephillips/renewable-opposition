"""Landmark model: an early warning for pending projects (R3, R4).

The renewables counterpart of data-centers' landmark_model.py (Price,
2026-12-08: "Keep building out the renewable model, use the dc one as a
template"). The code is this repository's own; the design is carried over
from data-centers' registration and fixed for this repository in
config/landmark_registration.json, committed before any fit.

The question. The project outcome model (project_outcome_model.py) reads
each project's whole record, so it cannot score a project that is still
pending. The landmark model asks the one question a pending project can be
asked: given a project still undecided W days after it was announced, how
often were projects like it blocked? Its inputs are only what was known by
announced_date + W, and its frame holds only decided projects that were
still undecided at that point (survivor conditioning).

Dates. announced_date is the earliest request date of the project's agreed
interconnection requests (a strong match in data/reference/queue_matches.csv).
decision_date is the published resolution_date at day precision. Neither is
ever inferred. A decided project missing one is listed in a worklist, so the
daily routine's readers can find the date in a document:
  data/review/decision_date_worklist.csv  announced, decided, no decision date
                                          (blocked arm first)
  data/review/announce_date_worklist.csv  decided with a decision date but no
                                          dated queue match

Gate. Each window W in the registration is counted first. A window below the
floors (40 projects, 12 in each arm) is infeasible and is never fit. When a
window passes, the registered selection rule picks one and the model is fit
with repeated cross-validation; the calibration gate then decides whether it
may be described. Nothing is auto-promoted, nothing reaches a page or a
client, and nothing is multiplied into a cost.

Outputs (data/model/):
  landmark_feasibility.csv   per window: frame counts and whether it is feasible
  landmark_report.md         the gate, the counts and, once fit, the metrics
  landmark_metrics.json      written only when a window is fit (data-centers'
                             keys: n, n_blocked, roc_auc.p50, brier_skill, ece)

Usage
  python scripts/landmark_model.py
  python scripts/landmark_model.py --selftest
"""
from __future__ import annotations

import datetime as dt
import json
import math
import re
import sys

import numpy as np

import calibration_gate as cg
from common import PROCESSED_DIR, REVIEW_DIR, ROOT, read_csv, write_csv

REGISTRATION = ROOT / "config" / "landmark_registration.json"
MATCHES = ROOT / "data" / "reference" / "queue_matches.csv"
COVARIATES = ROOT / "data" / "reference" / "county_covariates.csv"
ACTIVITY = PROCESSED_DIR / "opposition_group_activity.csv"
ACTIONS = REVIEW_DIR / "organizing_actions.csv"
OUT_DIR = ROOT / "data" / "model"
DECISION_WORKLIST = REVIEW_DIR / "decision_date_worklist.csv"
ANNOUNCE_WORKLIST = REVIEW_DIR / "announce_date_worklist.csv"
POS, NEG = "blocked_confirmed", "advanced_confirmed"
SEED = 20261208
WORK_FIELDS = ["id", "source_record_id", "project_name", "state", "county", "outcome", "announced_date",
               "decision_date_text", "queue_project_ids", "source_url"]


def _s(v) -> str:
    return "" if v is None else str(v).strip()


def day(v) -> dt.date | None:
    s = _s(v)[:10]
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", s):
        try:
            return dt.date.fromisoformat(s)
        except ValueError:
            return None
    return None


def floor_date(v) -> dt.date | None:
    """Day dates as they are; a month date floored to the 1st; else None."""
    s = _s(v)
    d = day(s)
    if d:
        return d
    m = re.fullmatch(r"(\d{4})-(\d{2})", s[:7]) if len(s) == 7 else None
    return dt.date(int(m.group(1)), int(m.group(2)), 1) if m else None


def _f(v) -> float | None:
    try:
        x = float(_s(v).replace(",", ""))
    except ValueError:
        return None
    return x if math.isfinite(x) else None


def anchors(projects, matches) -> list[dict]:
    """Every decided project with its announcement and decision dates (None
    when missing)."""
    strong = {_s(m.get("source_record_id")): m for m in matches if _s(m.get("match")) == "strong"}
    out = []
    for p in projects:
        o = _s(p.get("outcome"))
        if o not in (POS, NEG):
            continue
        m = strong.get(_s(p.get("source_record_id")))
        out.append({"project": p, "match": m, "outcome": o,
                    "announced": day(m.get("first_request_date")) if m else None,
                    "decided": day(p.get("resolution_date"))})
    return out


def worklists(rows) -> tuple[list[dict], list[dict]]:
    def row(a):
        p, m = a["project"], a["match"] or {}
        return {"id": _s(p.get("id")), "source_record_id": _s(p.get("source_record_id")),
                "project_name": _s(p.get("project_name")), "state": _s(p.get("state")),
                "county": _s(p.get("county")), "outcome": a["outcome"],
                "announced_date": a["announced"].isoformat() if a["announced"] else "",
                "decision_date_text": _s(p.get("resolution_date")) or _s(p.get("event_date_text")),
                "queue_project_ids": _s(m.get("queue_project_ids")), "source_url": _s(p.get("source_url"))}
    decision = sorted((row(a) for a in rows if a["announced"] and not a["decided"]),
                      key=lambda r: (r["outcome"] != POS, r["state"], r["project_name"]))
    announce = sorted((row(a) for a in rows if a["decided"] and not a["announced"]),
                      key=lambda r: (r["outcome"] != POS, r["state"], r["project_name"]))
    return decision, announce


def frame(rows, window: int) -> list[dict]:
    return [a for a in rows if a["announced"] and a["decided"] and (a["decided"] - a["announced"]).days > window]


def feasibility(rows, reg) -> list[dict]:
    fl = reg["floors"]
    out = []
    for w in reg["windows_days"]:
        fr = frame(rows, w)
        nb = sum(1 for a in fr if a["outcome"] == POS)
        n = len(fr)
        ok = n >= fl["n"] and nb >= fl["n_blocked"] and (n - nb) >= fl["n_not_blocked"]
        out.append({"window_days": w, "n": n, "n_blocked": nb, "n_not_blocked": n - nb,
                    "feasible": "yes" if ok else "no"})
    return out


def features(a: dict, window: int, cov: dict, activity: dict, actions: dict) -> dict:
    p, m = a["project"], a["match"] or {}
    tech = set(t.strip() for t in _s(p.get("technology")).split(";"))
    cut = a["announced"] + dt.timedelta(days=window)
    c = cov.get(_s(p.get("county_fips")), {})
    cap, dens = _f(m.get("queue_capacity_mw")), _f(c.get("pop_density_sqmi"))
    dated = lambda xs: sum(1 for d in xs if d and d <= cut)  # noqa: E731
    return {
        "tech_solar": float("solar" in tech), "tech_wind": float("wind" in tech),
        "tech_storage": float("battery_storage" in tech),
        "log_queue_capacity_mw": math.log1p(cap) if cap is not None and cap >= 0 else None,
        "log_pop_density": math.log1p(dens) if dens is not None and dens >= 0 else None,
        "pct_bachelors_plus": _f(c.get("pct_bachelors_plus")),
        "dem_share_2p_2020": _f(c.get("dem_share_2p_2020")),
        "groups_in_window": float(dated(activity.get(_s(p.get("id")), []))),
        "actions_in_window": float(dated(actions.get(_s(p.get("source_record_id")), []))),
    }


def fit_window(fr, window, names, cov, activity, actions) -> dict:
    from sklearn.linear_model import LogisticRegression
    from sklearn.metrics import roc_auc_score
    from sklearn.model_selection import RepeatedStratifiedKFold
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    x = np.array([[np.nan if (v := features(a, window, cov, activity, actions)[n]) is None else v for n in names]
                  for a in fr], dtype=float)
    y = np.array([int(a["outcome"] == POS) for a in fr])
    aucs, briers, base_briers = [], [], []
    oof_sum, oof_n = np.zeros(len(y)), np.zeros(len(y))
    for tr, te in RepeatedStratifiedKFold(n_splits=5, n_repeats=10, random_state=SEED).split(x, y):
        med = np.nanmedian(x[tr], axis=0)
        med = np.where(np.isnan(med), 0.0, med)
        a, b = np.where(np.isnan(x[tr]), med, x[tr]), np.where(np.isnan(x[te]), med, x[te])
        prob = make_pipeline(StandardScaler(), LogisticRegression(C=1.0, max_iter=2000)).fit(a, y[tr]).predict_proba(b)[:, 1]
        oof_sum[te] += prob
        oof_n[te] += 1
        aucs.append(roc_auc_score(y[te], prob))
        base = y[tr].mean()
        briers.append(float(np.mean((prob - y[te]) ** 2)))
        base_briers.append(float(np.mean((base - y[te]) ** 2)))
    oof = oof_sum / np.maximum(oof_n, 1)
    q = np.percentile(aucs, [10, 50, 90])
    return {"window_days": window, "n": int(len(y)), "n_blocked": int(y.sum()),
            "roc_auc": {"p10": float(q[0]), "p50": float(q[1]), "p90": float(q[2])},
            "brier_median": float(np.median(briers)), "base_brier_median": float(np.median(base_briers)),
            "calibration": cg.gate(list(map(float, oof)), list(map(int, y)))}


def select(fits: list[dict]) -> dict | None:
    """The registered rule: admissible if median Brier beats the base rate;
    best median AUC; within 0.01 is a tie; shortest tied window wins."""
    ok = [f for f in fits if f["brier_median"] < f["base_brier_median"]]
    if not ok:
        return None
    best = max(f["roc_auc"]["p50"] for f in ok)
    return min((f for f in ok if f["roc_auc"]["p50"] >= best - 0.01), key=lambda f: f["window_days"])


def report(reg, feas, chosen, decision, announce) -> str:
    lines = ["# Landmark model (internal)", "",
             "An early warning for pending projects: given a project still undecided W days after it was announced, "
             "how often were projects like it blocked. Registration: `config/landmark_registration.json` "
             f"(registered {reg['registered']}), carried over from data-centers' landmark model.", "",
             "## Frame counts by window", "",
             "| Window (days) | Projects | Blocked | Not blocked | Feasible |", "|---|---|---|---|---|"]
    for r in feas:
        lines.append(f"| {r['window_days']} | {r['n']} | {r['n_blocked']} | {r['n_not_blocked']} | {r['feasible']} |")
    fl = reg["floors"]
    lines += ["", f"A window is feasible with at least {fl['n']} projects and {fl['n_blocked']} in each arm.", ""]
    if chosen:
        cal = chosen["calibration"]
        lines += [f"Selected window: {chosen['window_days']} days. Median AUC {chosen['roc_auc']['p50']:.3f} "
                  f"(p10 {chosen['roc_auc']['p10']:.3f}, p90 {chosen['roc_auc']['p90']:.3f}); Brier skill "
                  f"{cal['brier_skill_score']:.3f}; ECE {cal['ece']:.3f}; calibration gate {cal['verdict']}.", ""]
    elif any(r["feasible"] == "yes" for r in feas):
        lines += ["No feasible window beat the base-rate Brier score, so no model is selected.", ""]
    else:
        lines += ["No window is feasible, so no model is fit. The frame grows as decision dates are read:", ""]
    lines += [f"- `data/review/decision_date_worklist.csv`: {len(decision)} decided project(s) with an announcement "
              f"date but no day-precision decision date ({sum(1 for r in decision if r['outcome'] == POS)} blocked).",
              f"- `data/review/announce_date_worklist.csv`: {len(announce)} decided project(s) with a decision date "
              "but no dated interconnection request.", "",
              "Nothing here is a forecast for a named project, says anything about cause, reaches a page or a client, "
              "or is multiplied into a cost.", ""]
    return "\n".join(lines)


def _index(rows, key, date_key, read_only=False):
    out = {}
    for r in rows:
        if read_only and _s(r.get("access")) not in ("opened", "archived"):
            continue
        out.setdefault(_s(r.get(key)), []).append(floor_date(r.get(date_key)))
    return out


def run(projects=None, matches=None, covariates=None, activity=None, actions=None, write=True) -> dict:
    reg = json.loads(REGISTRATION.read_text(encoding="utf-8"))
    projects = read_csv(PROCESSED_DIR / "contested_projects.csv") if projects is None else projects
    matches = read_csv(MATCHES) if matches is None else matches
    covariates = read_csv(COVARIATES) if covariates is None else covariates
    activity = read_csv(ACTIVITY) if activity is None else activity
    actions = read_csv(ACTIONS) if actions is None else actions
    rows = anchors(projects, matches)
    feas = feasibility(rows, reg)
    decision, announce = worklists(rows)
    names = [i["name"] for i in reg["inputs_at_announcement"] + reg["inputs_in_window"]]
    cov = {_s(r.get("county_fips")): r for r in covariates}
    act, acts = _index(activity, "record", "date"), _index(actions, "source_record_id", "date", read_only=True)
    fits = [fit_window(frame(rows, r["window_days"]), r["window_days"], names, cov, act, acts)
            for r in feas if r["feasible"] == "yes"]
    chosen = select(fits)
    result = {"feasibility": feas, "chosen": chosen, "decision_worklist": len(decision),
              "announce_worklist": len(announce)}
    if write:
        OUT_DIR.mkdir(parents=True, exist_ok=True)
        write_csv(OUT_DIR / "landmark_feasibility.csv", feas,
                  ["window_days", "n", "n_blocked", "n_not_blocked", "feasible"])
        write_csv(DECISION_WORKLIST, decision, WORK_FIELDS)
        write_csv(ANNOUNCE_WORKLIST, announce, WORK_FIELDS)
        (OUT_DIR / "landmark_report.md").write_text(report(reg, feas, chosen, decision, announce), encoding="utf-8")
        if chosen:
            cal = chosen["calibration"]
            (OUT_DIR / "landmark_metrics.json").write_text(json.dumps({"model": "landmark", "registration": reg["registered"],
                                           "window_days": chosen["window_days"], "n": chosen["n"],
                                           "n_blocked": chosen["n_blocked"], "roc_auc": chosen["roc_auc"],
                                           "brier_skill": cal["brier_skill_score"], "ece": cal["ece"],
                                           "gate": cal["verdict"]}, indent=2, sort_keys=True) + "\n",
                               encoding="utf-8")
        elif (OUT_DIR / "landmark_metrics.json").exists():
            (OUT_DIR / "landmark_metrics.json").unlink()  # a closed gate leaves no model behind (data-centers' rule)
    return result


def selftest() -> int:
    rng = np.random.default_rng(3)
    projects, matches, cov = [], [], []
    for i in range(120):
        blocked = i % 2
        f = f"{20000 + i:05d}"
        a = dt.date(2018, 1, 1) + dt.timedelta(days=int(rng.integers(0, 900)))
        gap = 400 if i % 10 else 20  # every tenth decided within 30 days
        projects.append({"id": f"p{i}", "source_record_id": f"R{i}", "state": "IA", "county_fips": f,
                         "outcome": POS if blocked else NEG, "technology": "solar",
                         "resolution_date": "" if i % 13 == 0 else (a + dt.timedelta(days=gap)).isoformat()})
        matches.append({"source_record_id": f"R{i}", "match": "strong", "first_request_date": a.isoformat(),
                        "queue_capacity_mw": "100", "queue_project_ids": f"q{i}"})
        cov.append({"county_fips": f, "pop_density_sqmi": str(40 + 500 * blocked + rng.normal(0, 60)),
                    "pct_bachelors_plus": "0.3", "dem_share_2p_2020": "0.5"})
    projects.append({"id": "nomatch", "source_record_id": "RX", "outcome": POS, "resolution_date": "2020-01-01"})
    activity = [{"record": "p1", "date": "2018-02"}]
    r = run(projects, matches, cov, activity, [], write=False)
    feas = {x["window_days"]: x for x in r["feasibility"]}
    checks = [
        ("survivor conditioning drops early decisions", feas[30]["n"] < 120 - 9),
        ("undated decisions left out and listed", r["decision_worklist"] == 10),
        ("decided without a queue date listed", r["announce_worklist"] == 1),
        ("feasible windows are fit and one is chosen", r["chosen"] is not None),
        ("the chosen window finds the signal", r["chosen"] and r["chosen"]["roc_auc"]["p50"] > 0.8),
        ("shortest tied window wins", r["chosen"] and r["chosen"]["window_days"] == 30),
        ("floor_date floors a month", floor_date("2024-05") == dt.date(2024, 5, 1) and floor_date("2024") is None),
    ]
    small = run(projects[:30], matches[:30], cov[:30], [], [], write=False)
    checks.append(("below the floors nothing is fit", small["chosen"] is None
                   and all(x["feasible"] == "no" for x in small["feasibility"])))
    bad = [c for c, ok in checks if not ok]
    for c, ok in checks:
        print(("PASS " if ok else "FAIL ") + c)
    print(f"{len(checks) - len(bad)}/{len(checks)} passed")
    return 1 if bad else 0


def main(argv) -> int:
    if "--selftest" in argv:
        return selftest()
    r = run()
    f = ", ".join(f"{x['window_days']}d {x['n']} ({x['n_blocked']}/{x['n_not_blocked']})" for x in r["feasibility"])
    print(f"Landmark model: {f}; chosen: {r['chosen']['window_days'] if r['chosen'] else 'none'}; "
          f"decision-date worklist {r['decision_worklist']}, announce-date worklist {r['announce_worklist']}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
