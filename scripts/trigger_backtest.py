"""Trigger backtest: which early signs came before a county's first severe rule (R4).

The renewables counterpart of data-centers' trigger_backtest.py (Price,
2026-12-08: "Keep building out the renewable model, use the dc one as a
template"). The code is this repository's own. The design is carried over
and fixed in config/trigger_backtest_registration.json, committed before the
first run. The unit is a county-year, because most renewables rules carry a
year and not a day.

The question. For each kind of early sign (a trigger), how often did a
county's first severe local rule (severity 3 or 4, the Headwind label)
follow within the year, compared with at-risk counties without the sign?
Each trigger reads only records dated before the year it is tested on.

Measures per trigger: hit rate and base rate, the Mantel-Haenszel rate ratio
pooled over (year, state) strata with a 90% interval from a bootstrap over
whole counties, recall, the median lead in years, the ratio on the earlier
and later half of the years, and the ratio among covered counties (those
with any local record by the origin; elsewhere a zero can mean no source
looked). Each trigger gets an evidence grade, A to D, by the registered rule.

Reports past rates only. It ships no score, gives no county-specific chance
and says nothing about cause. Nothing here reaches a page or a client.

Writes (internal, data/model/):
  trigger_backtest.json    every measure, per trigger
  trigger_backtest.md      the report
  trigger_evidence.csv     one row per trigger: label, grade, hits, ratio

Usage
  python scripts/trigger_backtest.py
  python scripts/trigger_backtest.py --selftest
"""
from __future__ import annotations

import json
import math
import statistics as st
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import county_labels  # noqa: E402
import county_opposition_measures as com  # noqa: E402
import geo  # noqa: E402
import headwind_forward as hf  # noqa: E402
from common import PROCESSED_DIR, ROOT, read_csv, write_csv  # noqa: E402

REGISTRATION = ROOT / "config" / "trigger_backtest_registration.json"
COVARIATES = ROOT / "data" / "reference" / "county_covariates.csv"
QUEUE = ROOT / "data" / "reference" / "queue_projects.csv"
OUT_DIR = ROOT / "data" / "model"
OUT_JSON = OUT_DIR / "trigger_backtest.json"
OUT_MD = OUT_DIR / "trigger_backtest.md"
OUT_CSV = OUT_DIR / "trigger_evidence.csv"
Z90 = 1.6449
EVIDENCE_FIELDS = ["trigger", "label", "level", "grade", "hits", "triggered", "hit_rate", "base_rate",
                   "rate_ratio", "ratio_low", "ratio_high", "recall", "lead_years"]


def _year(v) -> int | None:
    v = str(v or "").strip()
    return int(v[:4]) if v[:4].isdigit() else None


# ── The records, by county and year ─────────────────────────────────────────
def histories(restrictions, projects, actions, groups, queue) -> dict[str, dict[str, list]]:
    """kind -> fips -> list of (year, extra). Only dated records."""
    h: dict[str, dict[str, list]] = defaultdict(lambda: defaultdict(list))
    for r in restrictions:
        y = county_labels.year_of(r)
        if y is None:
            continue
        sev = (r.get("severity_score") or "").strip()
        for f in county_labels.counties_of(r):
            h["any_record"][f].append((y, None))
            if sev in county_labels.SEVERE:
                h["severe"][f].append((y, None))
            elif sev == "2":
                h["standard"][f].append((y, None))
    for f, items in com.items(projects, actions).items():
        for it in items:
            y = _year(it["date"])
            if y is None:
                continue
            h["contested"][f].append((y, None))
            h["any_record"][f].append((y, None))
            if it["sued"] or it["drive"] or it["protest"]:
                h["strong"][f].append((y, None))
    for g in groups:
        y, f = _year(g.get("known_from")), (g.get("fips") or "").strip()
        if y is not None and f and (g.get("tier") or "").strip() == "1":
            h["group"][f].append((y, None))
            h["any_record"][f].append((y, None))
    for q in queue:
        y, f = _year(q.get("request_date")), (q.get("county_fips") or "").strip()
        if y is None or not f:
            continue
        try:
            mw = float(q.get("capacity_mw") or 0)
        except ValueError:
            mw = 0.0
        h["queue"][f].append((y, mw))
    return h


def _latest(rows: list, lo: int, hi: int, min_mw: float | None = None) -> int | None:
    ys = [y for y, x in rows if lo <= y <= hi and (min_mw is None or (x or 0) >= min_mw)]
    return max(ys) if ys else None


def condition(tid: str, spec: dict, f: str, t: int, h: dict, nbrs: list[str], state_peers: list[str]) -> int | None:
    """The year of the latest record that turns trigger tid on for county f in
    year t (reading years up to t - 1 only), or None when it is off."""
    hi = t - 1
    lo = hi - int(spec.get("years_back", 1)) + 1 if spec.get("years_back", 1) else -10**6
    if tid == "local_standard":
        return _latest(h["standard"].get(f, []), lo, hi)
    if tid == "neighbor_severe":
        return max((y for n in nbrs if (y := _latest(h["severe"].get(n, []), lo, hi)) is not None), default=None)
    if tid == "state_severe":
        return max((y for n in state_peers if (y := _latest(h["severe"].get(n, []), lo, hi)) is not None),
                   default=None)
    if tid == "contested_project":
        return _latest(h["contested"].get(f, []), lo, hi)
    if tid == "strong_tactic":
        return _latest(h["strong"].get(f, []), lo, hi)
    if tid == "named_group":
        return _latest(h["group"].get(f, []), lo, hi)
    if tid == "queue_new":
        return _latest(h["queue"].get(f, []), lo, hi)
    if tid == "queue_large":
        return _latest(h["queue"].get(f, []), lo, hi, float(spec.get("min_mw", 300)))
    raise KeyError(f"unknown trigger id {tid}")


CONDITIONS = ("local_standard", "neighbor_severe", "state_severe", "contested_project", "strong_tactic",
              "named_group", "queue_new", "queue_large")


def panel(reg: dict, covariates: list[dict], restrictions: list[dict], h: dict) -> dict:
    """County-year rows at risk: county index, year, state, outcome, covered,
    and per trigger whether it is on and the year of its latest record."""
    first, undated = hf.first_severe(restrictions)
    by_state = defaultdict(list)
    for c in covariates:
        by_state[c.get("state", "")].append(c["county_fips"])
    fips = [c["county_fips"] for c in covariates]
    index = {f: i for i, f in enumerate(fips)}
    trig = reg["triggers"]
    rows = {"county": [], "year": [], "state": [], "y": [], "covered": [],
            "on": {t["id"]: [] for t in trig}, "latest": {t["id"]: [] for t in trig}}
    for c in covariates:
        f, s = c["county_fips"], c.get("state", "")
        if f in undated:
            continue
        nbrs = geo.neighbors(f)
        peers = [g for g in by_state[s] if g != f]
        for t in range(reg["years"]["first"], reg["years"]["last"] + 1):
            if first.get(f, 10**4) < t:
                break
            rows["county"].append(index[f])
            rows["year"].append(t)
            rows["state"].append(s)
            rows["y"].append(int(first.get(f) == t))
            rows["covered"].append(int(any(y <= t - 1 for y, _ in h["any_record"].get(f, []))))
            for spec in trig:
                y = condition(spec["id"], spec, f, t, h, nbrs, peers)
                rows["on"][spec["id"]].append(int(y is not None))
                rows["latest"][spec["id"]].append(-1 if y is None else y)
    out = {k: np.array(v) for k, v in rows.items() if k not in ("on", "latest")}
    out["on"] = {k: np.array(v) for k, v in rows["on"].items()}
    out["latest"] = {k: np.array(v) for k, v in rows["latest"].items()}
    out["n_counties"] = len(fips)
    return out


# ── Measures ────────────────────────────────────────────────────────────────
def wilson(k: int, n: int) -> tuple[float | None, float | None]:
    if n == 0:
        return None, None
    p = k / n
    d = 1 + Z90 ** 2 / n
    c = (p + Z90 ** 2 / (2 * n)) / d
    w = Z90 * math.sqrt(p * (1 - p) / n + Z90 ** 2 / (4 * n * n)) / d
    return round(c - w, 4), round(c + w, 4)


def mh_ratio(strata: np.ndarray, on: np.ndarray, y: np.ndarray, w: np.ndarray | None = None) -> float | None:
    """Mantel-Haenszel rate ratio over strata, with optional row weights."""
    w = np.ones(len(y)) if w is None else w
    k = int(strata.max()) + 1 if len(strata) else 0
    a = np.bincount(strata, weights=w * on * y, minlength=k)
    n1 = np.bincount(strata, weights=w * on, minlength=k)
    c = np.bincount(strata, weights=w * (1 - on) * y, minlength=k)
    n0 = np.bincount(strata, weights=w * (1 - on), minlength=k)
    nn = n1 + n0
    ok = (n1 > 0) & (n0 > 0)
    num = float(np.sum(a[ok] * n0[ok] / nn[ok]))
    den = float(np.sum(c[ok] * n1[ok] / nn[ok]))
    return None if den == 0 or num == 0 else num / den


def _strata(p: dict, state_level: bool, mask: np.ndarray) -> np.ndarray:
    keys = p["year"][mask].astype(str) if state_level else np.char.add(p["year"][mask].astype(str), p["state"][mask])
    _, inv = np.unique(keys, return_inverse=True)
    return inv


def measure(p: dict, tid: str, state_level: bool, boot: int, seed: int) -> dict:
    on, y = p["on"][tid], p["y"]
    every = np.ones(len(y), bool)
    s = _strata(p, state_level, every)
    hits, trig = int((on * y).sum()), int(on.sum())
    base_n, base_k = int((1 - on).sum()), int(((1 - on) * y).sum())
    rr = mh_ratio(s, on, y)
    rng = np.random.default_rng(seed)
    counties = np.unique(p["county"])
    draws = []
    for _ in range(boot):
        pick = rng.choice(counties, size=len(counties), replace=True)
        w = np.bincount(pick, minlength=p["n_counties"])[p["county"]].astype(float)
        r = mh_ratio(s, on, y, w)
        if r is not None:
            draws.append(r)
    lo_hi = (round(float(np.quantile(draws, 0.05)), 3), round(float(np.quantile(draws, 0.95)), 3)) if draws else (None, None)
    years = sorted(set(p["year"].tolist()))
    mid = years[len(years) // 2]
    halves = {}
    for name, m in (("early", p["year"] < mid), ("late", p["year"] >= mid), ("covered", p["covered"] == 1)):
        r = mh_ratio(_strata(p, state_level, m), on[m], y[m]) if m.any() else None
        halves[name] = None if r is None else round(r, 3)
    leads = [int(t - l) for t, l, o, yy in zip(p["year"], p["latest"][tid], on, y) if o and yy]
    return {"hits": hits, "triggered": trig, "hit_rate": round(hits / trig, 4) if trig else None,
            "hit_rate_90": wilson(hits, trig),
            "base_rate": round(base_k / base_n, 4) if base_n else None,
            "rate_ratio": None if rr is None else round(rr, 3), "ratio_90": lo_hi,
            "recall": round(hits / int(y.sum()), 4) if y.sum() else None,
            "lead_years": float(st.median(leads)) if leads else None,
            "ratio_early": halves["early"], "ratio_late": halves["late"], "ratio_covered": halves["covered"],
            "split_year": mid}


def grade(m: dict, g: dict) -> str:
    rr, lo = m["rate_ratio"], m["ratio_90"][0]
    if rr is None or rr <= 1 or m["hits"] < g["min_hits_c"]:
        return "D"
    if lo is None or lo <= 1:
        return "C"
    checks = [m["hits"] >= g["min_hits_a"]] + [(m[k] or 0) > 1 for k in ("ratio_early", "ratio_late", "ratio_covered")]
    return "A" if all(checks) else "B"


# ── Report ──────────────────────────────────────────────────────────────────
def report(reg: dict, p: dict, results: dict) -> str:
    n, ev = len(p["y"]), int(p["y"].sum())
    lines = ["# Trigger backtest (internal)", "",
             f"Registration: `config/trigger_backtest_registration.json` ({reg['registered']}). Script: "
             "`scripts/trigger_backtest.py`. The design is data-centers' `trigger_backtest.py`, with a county-year "
             "unit.", "",
             f"Frame: {n} at-risk county-years from {reg['years']['first']} to {reg['years']['last']}, with {ev} first "
             "severe rules. Each trigger reads only records dated before the year it is tested on.", "",
             "Every rate here is a past association: it says what tended to follow, never what caused it. The record "
             "grew sharply in 2025 and 2026, so a recent trigger partly marks a county the sources now reach. Records "
             "dated before a year may have been found later.", "",
             "| Trigger | Grade | Hits / triggered | Hit rate | Base rate | Rate ratio (90%) | Early, late, covered | "
             "Recall | Lead (years) |",
             "|---|---|---:|---:|---:|---|---|---:|---:|"]
    for spec in reg["triggers"]:
        m = results[spec["id"]]
        lines.append(f"| {spec['label']} | {m['grade']} | {m['hits']} / {m['triggered']} | {m['hit_rate']} | "
                     f"{m['base_rate']} | {m['rate_ratio']} ({m['ratio_90'][0]} to {m['ratio_90'][1]}) | "
                     f"{m['ratio_early']}, {m['ratio_late']}, {m['ratio_covered']} | {m['recall']} | {m['lead_years']} |")
    lines += ["", "Grades (registered): A, a strong record; B, some record; C, weak; D, no sign. "
              f"The early half is before {results[reg['triggers'][0]['id']]['split_year']}. "
              "A state-level trigger is stratified by year only.", "", "## Not tested", ""]
    lines += [f"- {u['label']}: {u['reason']}" for u in reg.get("untested", [])]
    return "\n".join(lines) + "\n"


def run(write: bool = True) -> dict:
    reg = json.loads(REGISTRATION.read_text(encoding="utf-8"))
    bad = [t["id"] for t in reg["triggers"] if t["id"] not in CONDITIONS]
    if bad:
        raise SystemExit(f"trigger_backtest: unknown trigger ids {bad}; add a condition first")
    restrictions = read_csv(PROCESSED_DIR / "restrictions.csv")
    h = histories(restrictions, read_csv(PROCESSED_DIR / "contested_projects.csv"), read_csv(com.ACTIONS),
                  read_csv(PROCESSED_DIR / "opposition_groups_county.csv"), read_csv(QUEUE))
    p = panel(reg, read_csv(COVARIATES), restrictions, h)
    results = {}
    for spec in reg["triggers"]:
        m = measure(p, spec["id"], spec.get("level") == "state", reg["bootstrap"]["draws"], reg["bootstrap"]["seed"])
        m["grade"] = grade(m, reg["grades"])
        results[spec["id"]] = m
    out = {"registered": reg["registered"], "county_years": int(len(p["y"])), "events": int(p["y"].sum()),
           "triggers": results, "untested": [u["id"] for u in reg.get("untested", [])]}
    if write:
        OUT_DIR.mkdir(parents=True, exist_ok=True)
        OUT_JSON.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
        OUT_MD.write_text(report(reg, p, results), encoding="utf-8")
        rows = [{"trigger": s["id"], "label": s["label"], "level": s.get("level", "county"),
                 "grade": results[s["id"]]["grade"], "hits": results[s["id"]]["hits"],
                 "triggered": results[s["id"]]["triggered"], "hit_rate": results[s["id"]]["hit_rate"],
                 "base_rate": results[s["id"]]["base_rate"], "rate_ratio": results[s["id"]]["rate_ratio"],
                 "ratio_low": results[s["id"]]["ratio_90"][0], "ratio_high": results[s["id"]]["ratio_90"][1],
                 "recall": results[s["id"]]["recall"], "lead_years": results[s["id"]]["lead_years"]}
                for s in reg["triggers"]]
        rows += [{"trigger": u["id"], "label": u["label"], "level": "", "grade": "untested"} for u in reg.get("untested", [])]
        write_csv(OUT_CSV, rows, EVIDENCE_FIELDS)
    return out


def selftest() -> int:
    s = np.array([0, 0, 0, 0, 1, 1, 1, 1])
    on = np.array([1, 1, 0, 0, 1, 1, 0, 0])
    y = np.array([1, 0, 0, 0, 1, 1, 1, 0])
    rr = mh_ratio(s, on, y)
    h = {"standard": {"1": [(2019, None)]}, "severe": {"2": [(2020, None)], "3": [(2018, None)]},
         "contested": {}, "strong": {}, "group": {"1": [(2015, None)]},
         "queue": {"1": [(2020, 50.0), (2020, 400.0)]}}
    m = {"hits": 25, "rate_ratio": 2.0, "ratio_90": (1.2, 3.0), "ratio_early": 1.5, "ratio_late": 2.5,
         "ratio_covered": 1.1}
    g = {"min_hits_a": 20, "min_hits_c": 5}
    checks = [
        ("Mantel-Haenszel ratio pools strata", rr is not None and abs(rr - 3.0) < 1e-9),
        ("a standard in the window turns on", condition("local_standard", {"years_back": 2}, "1", 2021, h, [], []) == 2019),
        ("a standard before the window is off", condition("local_standard", {"years_back": 1}, "1", 2021, h, [], []) is None),
        ("the trigger year is never read", condition("neighbor_severe", {"years_back": 1}, "1", 2020, h, ["2"], []) is None),
        ("a neighbour's rule last year turns on", condition("neighbor_severe", {"years_back": 1}, "1", 2021, h, ["2", "3"], []) == 2020),
        ("years_back 0 is cumulative", condition("named_group", {"years_back": 0}, "1", 2021, h, [], []) == 2015),
        ("the MW floor holds", condition("queue_large", {"years_back": 1, "min_mw": 300}, "1", 2021, h, [], []) == 2020
         and condition("queue_large", {"years_back": 1, "min_mw": 500}, "1", 2021, h, [], []) is None),
        ("grade A", grade(m, g) == "A"),
        ("grade B when covered counties show no ratio", grade({**m, "ratio_covered": 0.9}, g) == "B"),
        ("grade C when the interval reaches 1", grade({**m, "ratio_90": (0.9, 3.0)}, g) == "C"),
        ("grade D with few hits", grade({**m, "hits": 3}, g) == "D"),
        ("every registered trigger has a condition",
         all(t["id"] in CONDITIONS for t in json.loads(REGISTRATION.read_text(encoding="utf-8"))["triggers"])),
    ]
    for name, ok in checks:
        print(("PASS " if ok else "FAIL ") + name)
    bad = [n for n, ok in checks if not ok]
    print(f"{len(checks) - len(bad)}/{len(checks)} passed")
    return 1 if bad else 0


def main(argv) -> int:
    if "--selftest" in argv:
        return selftest()
    out = run()
    for k, m in out["triggers"].items():
        print(f"{k}: grade {m['grade']}, {m['hits']}/{m['triggered']} hits, ratio {m['rate_ratio']} {m['ratio_90']}")
    print(f"Wrote {OUT_MD.relative_to(ROOT)}, {OUT_JSON.relative_to(ROOT)}, {OUT_CSV.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
