"""Time to decision for contested projects: a survival model (R3).

The renewables counterpart of data-centers' survival_model.py (Price,
2026-12-08: "Keep building out the renewable model, use the dc one as a
template"). The code is this repository's own. data-centers' design is
fixed for this repository in config/survival_registration.json, committed
before the first fit.

The question. How long do contested solar, wind and storage projects take
from announcement to a confirmed final decision? A project still pending is
not dropped. It is censored: it counts as "no decision for at least this
long", from its announcement to its last known activity. So every project
with an announcement date adds information, not only the decided ones.

Dates. The announcement is the earliest request date of the project's agreed
interconnection requests (the landmark model's anchor). The decision is the
published resolution_date. A month date is floored to the 1st; a year-only
date is too coarse and the project is left out of the time axis. Neither
date is ever inferred.

Estimators (registered):
  - Kaplan-Meier survival of time to a confirmed decision, with a 90%
    interval (Greenwood), and its median.
  - Among confirmed decisions only: blocked against advanced, with a
    log-rank test.
  - A Cox model with a strong ridge penalty on four inputs, fit only with at
    least min_events_for_cox events. Hazard ratios are per standard
    deviation, with 90% intervals; the concordance index comes from 5-fold
    cross-validation.

A hazard ratio above 1 means a quicker decision in either direction. It is
an association in this record, never a cause. Nothing here reaches a page or
a client, and nothing is multiplied into a cost.

Writes (internal, data/model/):
  survival_report.md      the report
  survival_km.csv         the Kaplan-Meier table (days, survival, interval, at risk, events)
  survival_metrics.json   the counts and every estimate

Usage
  python scripts/survival_model.py
  python scripts/survival_model.py --selftest
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
from scipy.stats import chi2

sys.path.insert(0, str(Path(__file__).resolve().parent))
import landmark_model as lm  # noqa: E402
from common import PROCESSED_DIR, ROOT, read_csv, write_csv  # noqa: E402

REGISTRATION = ROOT / "config" / "survival_registration.json"
OUT_DIR = ROOT / "data" / "model"
OUT_MD = OUT_DIR / "survival_report.md"
OUT_KM = OUT_DIR / "survival_km.csv"
OUT_JSON = OUT_DIR / "survival_metrics.json"
EVENTS = ("blocked_confirmed", "advanced_confirmed")
Z90 = 1.6449
KM_FIELDS = ["days", "survival", "low", "high", "at_risk", "events"]


# ── The frame ───────────────────────────────────────────────────────────────
def frame(projects, matches, covariates, activity, actions) -> tuple[list[dict], dict]:
    """One row per project with an announcement date: duration in days,
    event flag, outcome and inputs; and the counts of what was left out."""
    strong = {lm._s(m.get("source_record_id")): m for m in matches if lm._s(m.get("match")) == "strong"}
    cov = {lm._s(r.get("county_fips")): r for r in covariates}
    act = lm._index(activity, "record", "date")
    acts = lm._index(actions, "source_record_id", "date", read_only=True)
    rows, left = [], {"no_announcement": 0, "decided_no_usable_date": 0, "no_activity_after_announcement": 0}
    for p in projects:
        m = strong.get(lm._s(p.get("source_record_id")))
        ann = lm.floor_date(m.get("first_request_date")) if m else None
        if not ann:
            left["no_announcement"] += 1
            continue
        o = lm._s(p.get("outcome"))
        if o in EVENTS:
            end = lm.floor_date(p.get("resolution_date"))
            if not end or end <= ann:
                left["decided_no_usable_date"] += 1
                continue
            event = 1
        else:
            dates = [lm.floor_date(p.get("event_date_text")), lm.floor_date(p.get("resolution_date")),
                     *act.get(lm._s(p.get("id")), []), *acts.get(lm._s(p.get("source_record_id")), [])]
            end = max((d for d in dates if d), default=None)
            if not end or end <= ann:
                left["no_activity_after_announcement"] += 1
                continue
            event = 0
        tech = {t.strip() for t in lm._s(p.get("technology")).split(";")}
        c = cov.get(lm._s(p.get("county_fips")), {})
        cap, dens = lm._f(m.get("queue_capacity_mw")), lm._f(c.get("pop_density_sqmi"))
        rows.append({"id": lm._s(p.get("id")), "outcome": o, "event": event, "days": (end - ann).days,
                     "tech_wind": float("wind" in tech), "tech_storage": float("battery_storage" in tech),
                     "log_queue_capacity_mw": math.log1p(cap) if cap is not None and cap >= 0 else None,
                     "log_pop_density": math.log1p(dens) if dens is not None and dens >= 0 else None})
    return rows, left


# ── Kaplan-Meier and log-rank ───────────────────────────────────────────────
def kaplan_meier(t: np.ndarray, e: np.ndarray) -> list[dict]:
    out, s, var = [], 1.0, 0.0
    for u in np.unique(t[e == 1]):
        n, d = int((t >= u).sum()), int(((t == u) & (e == 1)).sum())
        s *= 1 - d / n
        var += d / (n * (n - d)) if n > d else 0.0
        se = s * math.sqrt(var)
        out.append({"days": int(u), "survival": round(s, 4), "low": round(max(0.0, s - Z90 * se), 4),
                    "high": round(min(1.0, s + Z90 * se), 4), "at_risk": n, "events": d})
    return out


def km_median(table: list[dict], key: str = "survival") -> int | None:
    return next((r["days"] for r in table if r[key] <= 0.5), None)


def logrank(t: np.ndarray, e: np.ndarray, g: np.ndarray) -> dict:
    o_minus_e, var = 0.0, 0.0
    for u in np.unique(t[e == 1]):
        at = t >= u
        n, n1 = int(at.sum()), int((at & (g == 1)).sum())
        d = int(((t == u) & (e == 1)).sum())
        d1 = int(((t == u) & (e == 1) & (g == 1)).sum())
        o_minus_e += d1 - d * n1 / n
        if n > 1:
            var += d * (n1 / n) * (1 - n1 / n) * (n - d) / (n - 1)
    stat = o_minus_e ** 2 / var if var > 0 else 0.0
    return {"chi2": round(stat, 3), "p": round(float(chi2.sf(stat, 1)), 4)}


# ── Cox with a ridge penalty ────────────────────────────────────────────────
def cox_fit(x: np.ndarray, t: np.ndarray, e: np.ndarray, pen: float, iters: int = 50):
    """Breslow partial likelihood with 0.5 * pen * |b|^2; returns (b, cov)."""
    b = np.zeros(x.shape[1])
    order = np.argsort(-t, kind="stable")
    x, t, e = x[order], t[order], e[order]
    for _ in range(iters):
        w = np.exp(x @ b)
        g, h = -pen * b, -pen * np.eye(len(b))
        for i in np.where(e == 1)[0]:
            r = t >= t[i]
            ws = w[r]
            mu = ws @ x[r] / ws.sum()
            g += x[i] - mu
            h -= (x[r] * ws[:, None]).T @ x[r] / ws.sum() - np.outer(mu, mu)
        step = np.linalg.solve(h, g)
        b = b - step
        if np.abs(step).max() < 1e-8:
            break
    return b, np.linalg.inv(-h)


def concordance(risk: np.ndarray, t: np.ndarray, e: np.ndarray) -> float | None:
    num = den = 0.0
    for i in np.where(e == 1)[0]:
        later = t > t[i]
        den += later.sum()
        num += (risk[i] > risk[later]).sum() + 0.5 * (risk[i] == risk[later]).sum()
    return None if den == 0 else num / den


def standardize(x: np.ndarray, ref: np.ndarray) -> np.ndarray:
    med = np.nanmedian(ref, axis=0)
    ref = np.where(np.isnan(ref), med, ref)
    mu, sd = ref.mean(0), ref.std(0)
    sd[sd == 0] = 1.0
    return (np.where(np.isnan(x), med, x) - mu) / sd


def cox(rows: list[dict], reg: dict) -> dict:
    names = [c["name"] for c in reg["cox_inputs"]]
    x = np.array([[np.nan if r[n] is None else r[n] for n in names] for r in rows], float)
    t, e = np.array([r["days"] for r in rows], float), np.array([r["event"] for r in rows])
    if int(e.sum()) < reg["min_events_for_cox"]:
        return {"fit": False, "reason": f"{int(e.sum())} events, fewer than {reg['min_events_for_cox']}"}
    b, cv = cox_fit(standardize(x, x), t, e, reg["penalizer"])
    se = np.sqrt(np.diag(cv))
    ratios = {n: {"hazard_ratio": round(math.exp(bi), 3), "low": round(math.exp(bi - Z90 * s), 3),
                  "high": round(math.exp(bi + Z90 * s), 3)} for n, bi, s in zip(names, b, se)}
    rng = np.random.default_rng(reg["seed"])
    fold = rng.permutation(np.arange(len(t)) % reg["folds"])
    cs = []
    for k in range(reg["folds"]):
        tr, te = fold != k, fold == k
        if e[tr].sum() == 0 or e[te].sum() == 0:
            continue
        bk, _ = cox_fit(standardize(x[tr], x[tr]), t[tr], e[tr], reg["penalizer"])
        c = concordance(standardize(x[te], x[tr]) @ bk, t[te], e[te])
        if c is not None:
            cs.append(c)
    return {"fit": True, "inputs": names, "per": "one standard deviation", "hazard_ratios": ratios,
            "cv_concordance": {"median": round(float(np.median(cs)), 3), "folds": [round(c, 3) for c in cs]}
            if cs else None}


# ── Report ──────────────────────────────────────────────────────────────────
def _months(d) -> str:
    return "not reached" if d is None else f"{d} days (about {round(d / 30.44)} months)"


def report(reg: dict, m: dict) -> str:
    c = m["counts"]
    lines = ["# Time to decision: survival model (internal)", "",
             f"Registration: `config/survival_registration.json` ({reg['registered']}). Script: "
             "`scripts/survival_model.py`. The design is data-centers' `survival_model.py`.", "",
             f"Frame: {c['projects']} contested projects with an announcement date. {c['events']} reached a confirmed "
             f"decision ({c['blocked']} blocked, {c['advanced']} advanced). {c['censored']} are censored: still pending "
             "or not confirmed, counted from the announcement to their last known activity.", "",
             f"Left out: {c['left_out']['no_announcement']} with no announcement date, "
             f"{c['left_out']['decided_no_usable_date']} decided with no usable decision date, and "
             f"{c['left_out']['no_activity_after_announcement']} with no activity after the announcement.", "",
             "## How long a decision takes", "",
             f"Median time from announcement to a confirmed decision (Kaplan-Meier): {_months(m['km_median_days'])}. "
             f"The 90% interval of the median runs from {_months(m['km_median_low'])} to "
             f"{_months(m['km_median_high'])}. Without the censored projects the median would be "
             f"{_months(m['naive_median_days'])}, which leaves out every project still waiting.", "",
             "Among confirmed decisions only: median "
             f"{_months(m['median_blocked_days'])} for blocked projects and {_months(m['median_advanced_days'])} for "
             f"advanced ones. Log-rank chi-square {m['logrank']['chi2']}, p = {m['logrank']['p']}.", "",
             "## Cox model", ""]
    cx = m["cox"]
    if not cx["fit"]:
        lines.append(f"Not fit: {cx['reason']}.")
    else:
        lines += ["Hazard ratios per standard deviation of each input, with 90% intervals. Above 1 means a quicker "
                  "confirmed decision, in either direction.", "", "| Input | Hazard ratio | 90% interval |",
                  "|---|---:|---|"]
        lines += [f"| {n} | {v['hazard_ratio']} | {v['low']} to {v['high']} |" for n, v in cx["hazard_ratios"].items()]
        cc = cx["cv_concordance"]
        lines += ["", f"Cross-validated concordance: {cc['median'] if cc else 'not computed'} (0.5 is chance)."]
    lines += ["", "## Reading", "", reg["reading"], "",
              "The frame is small, and the record of decisions grows as the daily routine reads documents. A month "
              "date carries up to 30 days of error."]
    return "\n".join(lines) + "\n"


def run(projects=None, matches=None, covariates=None, activity=None, actions=None, write=True) -> dict:
    reg = json.loads(REGISTRATION.read_text(encoding="utf-8"))
    rows, left = frame(read_csv(PROCESSED_DIR / "contested_projects.csv") if projects is None else projects,
                       read_csv(lm.MATCHES) if matches is None else matches,
                       read_csv(lm.COVARIATES) if covariates is None else covariates,
                       read_csv(lm.ACTIVITY) if activity is None else activity,
                       read_csv(lm.ACTIONS) if actions is None else actions)
    t, e = np.array([r["days"] for r in rows], float), np.array([r["event"] for r in rows])
    table = kaplan_meier(t, e) if len(rows) else []
    dec = [r for r in rows if r["event"]]
    td = np.array([r["days"] for r in dec], float)
    gb = np.array([int(r["outcome"] == "blocked_confirmed") for r in dec])
    med = lambda xs: int(np.median(xs)) if len(xs) else None  # noqa: E731
    m = {"registered": reg["registered"],
         "counts": {"projects": len(rows), "events": int(e.sum()), "censored": int(len(rows) - e.sum()),
                    "blocked": int(gb.sum()), "advanced": int(len(dec) - gb.sum()), "left_out": left},
         "km_median_days": km_median(table), "km_median_low": km_median(table, "low"),
         "km_median_high": km_median(table, "high"), "naive_median_days": med(td),
         "median_blocked_days": med(td[gb == 1]), "median_advanced_days": med(td[gb == 0]),
         "logrank": logrank(td, np.ones(len(td), int), gb) if len(dec) else {"chi2": None, "p": None},
         "cox": cox(rows, reg) if rows else {"fit": False, "reason": "no rows"}}
    if write:
        OUT_DIR.mkdir(parents=True, exist_ok=True)
        OUT_JSON.write_text(json.dumps(m, indent=2) + "\n", encoding="utf-8")
        OUT_MD.write_text(report(reg, m), encoding="utf-8")
        write_csv(OUT_KM, table, KM_FIELDS)
    return m


def selftest() -> int:
    t = np.array([5, 8, 8, 12, 20], float)
    e = np.array([1, 1, 0, 1, 0])
    km = kaplan_meier(t, e)
    rng = np.random.default_rng(1)
    x = rng.normal(size=(200, 1))
    tt = rng.exponential(1 / np.exp(0.8 * x[:, 0]))
    ee = (rng.random(200) < 0.8).astype(int)
    b, _ = cox_fit(x, tt, ee, 0.0)
    lr_same = logrank(np.array([1, 2, 3, 4, 5, 6], float), np.ones(6, int), np.array([1, 0, 0, 1, 1, 0]))
    lr_diff = logrank(np.array([1, 2, 3, 10, 11, 12], float), np.ones(6, int), np.array([1, 1, 1, 0, 0, 0]))
    ann = {"source_record_id": "R1", "match": "strong", "first_request_date": "2020-01-15"}
    projects = [{"id": "c1", "source_record_id": "R1", "outcome": "pending", "event_date_text": "2021-03",
                 "technology": "wind"},
                {"id": "c2", "source_record_id": "R2", "outcome": "blocked_confirmed", "resolution_date": "2022"}]
    rows, left = frame(projects, [ann, {**ann, "source_record_id": "R2"}], [], [], [])
    checks = [
        ("Kaplan-Meier steps", [r["survival"] for r in km] == [0.8, 0.6, 0.3]),
        ("censored rows stay at risk", km[1]["at_risk"] == 4 and km[2]["at_risk"] == 2),
        ("median read off the curve", km_median(km) == 12),
        ("Cox recovers a known effect", 0.6 < b[0] < 1.0),
        ("concordance of a perfect ranking", concordance(np.array([3.0, 2.0, 1.0]), np.array([1.0, 2.0, 3.0]),
                                                         np.array([1, 1, 1])) == 1.0),
        ("log-rank: no difference", lr_same["p"] > 0.3),
        ("log-rank: a clear difference", lr_diff["p"] < 0.05),
        ("a pending project is censored at its last activity",
         len(rows) == 1 and rows[0]["event"] == 0 and rows[0]["days"] == 411),
        ("a year-only decision date is left out", left["decided_no_usable_date"] == 1),
    ]
    for name, ok in checks:
        print(("PASS " if ok else "FAIL ") + name)
    bad = [n for n, ok in checks if not ok]
    print(f"{len(checks) - len(bad)}/{len(checks)} passed")
    return 1 if bad else 0


def main(argv) -> int:
    if "--selftest" in argv:
        return selftest()
    m = run()
    print(json.dumps({k: m[k] for k in ("counts", "km_median_days", "naive_median_days", "logrank")}, indent=1))
    print(f"Wrote {OUT_MD.relative_to(ROOT)}, {OUT_KM.relative_to(ROOT)}, {OUT_JSON.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
