"""The promotion rule for the Headwind county model (model program, stage three).

docs/model_program.md, stage three. A challenger replaces the current model
(the champion) only when the rule below holds on the rolling-origin yearly
backtests of stage two (scripts/headwind_forward.py): each model is fit on
county-years before the test year and scored on the test year.

The champion is the registered pool (config/county_model_registration.json,
read through scripts/county_restriction_model.py POOL). A challenger is the
pool plus one candidate: every plug-in input in config/headwind_inputs.json
that the pool does not list yet, and every variable named in
config/model_program.json (headwind_county.stage_three.candidates). So adding
an input file to the config is enough for the monthly job to trial it.

The rule (config/model_program.json, stage_three), all four must hold:
  gain       the challenger's AUC is at least auc_gain_min above the
             champion's on at least years_needed test years
  calibration  the challenger's 12-month chance meets the ECE target of the
             named stage on at least as many test years as the champion's
  controls   its median AUC gain beats the best median gain of `shuffles`
             controls, each the same challenger with the candidate's values
             shuffled across counties within every year
  signs      the candidate's coefficient keeps one sign in every test year's
             fit, and no pool variable that kept its sign in the champion
             loses it in the challenger

A pass changes nothing by itself. The monthly job opens an issue; the
renewables integrator appends the registration amendment in a pull request
(docs/SCOUT_BUILDS.md, path 3b) and the qc-auditor checks the branch.

Writes (internal)
  data/model/headwind_promotion.json   each candidate's measures and verdict
  data/model/headwind_promotion.md     the report

Usage
  python scripts/headwind_promotion.py [--audit]

--audit also puts each pool variable through the rule as if it were new (the
pool without it is the champion) and prints the table. It is a one-off check
of which registered variables would earn their place today; it takes a few
minutes and writes nothing.
"""
from __future__ import annotations

import argparse
import json
import statistics as st
import sys
from pathlib import Path

import numpy as np
from sklearn.metrics import roc_auc_score

sys.path.insert(0, str(Path(__file__).resolve().parent))
import calibration_gate  # noqa: E402
import county_restriction_model as crm  # noqa: E402
import headwind_forward as hf  # noqa: E402
import headwind_inputs  # noqa: E402
from common import ROOT, read_csv  # noqa: E402

PROGRAM_PATH = ROOT / "config" / "model_program.json"
JSON_PATH = ROOT / "data" / "model" / "headwind_promotion.json"
REPORT_PATH = ROOT / "data" / "model" / "headwind_promotion.md"


def candidates(spec: dict, pool: list[str], configured: list[str]) -> list[str]:
    """Plug-in inputs not in the pool yet, then the config's own list, once each."""
    out = []
    for n in [*configured, *spec.get("stage_three", {}).get("candidates", [])]:
        if n not in pool and n not in out:
            out.append(n)
    return out


def _fit_year(p: dict, t: int, train: list[int], ix: list[int], c: float, shuffle: int | None = None,
              rng: np.random.Generator | None = None):
    """Fit on the training years and score year t, with columns ix. With
    shuffle (a column position in ix), that column is shuffled across
    counties within every year first."""
    def x_of(s):
        x = p[s]["x"][:, ix]
        if shuffle is not None:
            x = x.copy()
            x[:, shuffle] = rng.permutation(x[:, shuffle])
        return x
    m = crm.model(c).fit(np.vstack([x_of(s) for s in train]), np.concatenate([p[s]["y"] for s in train]))
    return m.predict_proba(x_of(t))[:, 1], m[-1].coef_[0]


def _auc(pred, y) -> float | None:
    return float(roc_auc_score(y, pred)) if 0 < y.sum() < len(y) else None


def trial(p: dict, names: list[str], champion: list[str], candidate: str, spec: dict) -> dict:
    """Champion and champion plus candidate on every test year, with the
    shuffled controls."""
    s2, s3 = spec["stage_two"], spec["stage_three"]
    ece_max = next(s["ece_max"] for s in spec["stages"] if s["stage"] == s3["calibration_stage"])
    rng = np.random.default_rng(s3.get("seed", 0))
    champ_ix = [names.index(n) for n in champion]
    chall = [*champion, candidate]
    chall_ix = [names.index(n) for n in chall]
    years, shuffled = {}, [[] for _ in range(s3["shuffles"])]
    champ_coef = {n: [] for n in champion}
    chall_coef = {n: [] for n in chall}
    for t in s2["test_years"]:
        train = list(range(s2["first_train_year"], t))
        y = p[t]["y"]
        pc, bc = _fit_year(p, t, train, champ_ix, s2["C"])
        px, bx = _fit_year(p, t, train, chall_ix, s2["C"])
        for n, b in zip(champion, bc):
            champ_coef[n].append(float(b))
        for n, b in zip(chall, bx):
            chall_coef[n].append(float(b))
        a_c, a_x = _auc(pc, y), _auc(px, y)
        gain = None if a_c is None or a_x is None else a_x - a_c
        for k in range(s3["shuffles"]):
            ps, _ = _fit_year(p, t, train, chall_ix, s2["C"], shuffle=len(chall) - 1, rng=rng)
            a_s = _auc(ps, y)
            if a_c is not None and a_s is not None:
                shuffled[k].append(a_s - a_c)
        e_c = calibration_gate.ece([float(v) for v in pc], [int(v) for v in y])
        e_x = calibration_gate.ece([float(v) for v in px], [int(v) for v in y])
        years[str(t)] = {"n": int(len(y)), "events": int(y.sum()),
                         "auc_champion": None if a_c is None else round(a_c, 4),
                         "auc_challenger": None if a_x is None else round(a_x, 4),
                         "auc_gain": None if gain is None else round(gain, 4),
                         "ece_champion": e_c, "ece_challenger": e_x,
                         "coef_candidate": round(float(bx[-1]), 4)}
    return verdict(years, shuffled, champ_coef, chall_coef, candidate, s3, ece_max)


def verdict(years: dict, shuffled: list[list[float]], champ_coef: dict, chall_coef: dict, candidate: str,
            s3: dict, ece_max: float) -> dict:
    """Apply the four parts of the rule to a trial's measures."""
    gains = [v["auc_gain"] for v in years.values() if v["auc_gain"] is not None]
    gain_years = sum(1 for g in gains if g >= s3["auc_gain_min"])
    median_gain = st.median(gains) if gains else None
    controls = [st.median(s) for s in shuffled if s]
    best_control = max(controls) if controls else None
    cal_c = sum(1 for v in years.values() if v["ece_champion"] <= ece_max)
    cal_x = sum(1 for v in years.values() if v["ece_challenger"] <= ece_max)
    stable_before = {n for n, cs in champ_coef.items() if crm.is_sign_stable(cs)}
    lost = sorted(n for n in stable_before if not crm.is_sign_stable(chall_coef[n]))
    candidate_stable = crm.is_sign_stable(chall_coef[candidate])
    checks = {
        "gain": gain_years >= s3["years_needed"],
        "calibration": cal_x >= cal_c,
        "controls": median_gain is not None and best_control is not None and median_gain > best_control,
        "signs": candidate_stable and not lost,
    }
    return {"candidate": candidate, "years": years, "years_with_gain": gain_years,
            "median_auc_gain": None if median_gain is None else round(median_gain, 4),
            "best_control_gain": None if best_control is None else round(best_control, 4),
            "years_calibrated": {"champion": cal_c, "challenger": cal_x},
            "candidate_sign_stable": candidate_stable, "pool_signs_lost": lost,
            "checks": checks, "promote": all(checks.values())}


def champion_signs(p: dict, names: list[str], champion: list[str], spec: dict) -> dict[str, list[float]]:
    """The champion's coefficient for each pool variable in every test year's fit."""
    s2 = spec["stage_two"]
    ix = [names.index(n) for n in champion]
    out = {n: [] for n in champion}
    for t in s2["test_years"]:
        _, b = _fit_year(p, t, list(range(s2["first_train_year"], t)), ix, s2["C"])
        for n, v in zip(champion, b):
            out[n].append(round(float(v), 4))
    return out


def has_values(p: dict, names: list[str], candidate: str) -> bool:
    """False when the candidate has no value in some year (an unknown name,
    or a file that does not reach back that far): it cannot be trialled."""
    j = names.index(candidate)
    return all(not np.isnan(p[t]["x"][:, j]).all() for t in p)


def run(p: dict, names: list[str], champion: list[str], cands: list[str], spec: dict) -> dict:
    no_values = [c for c in cands if not has_values(p, names, c)]
    trials = [trial(p, names, champion, c, spec) for c in cands if c not in no_values]
    signs = champion_signs(p, names, champion, spec)
    return {"test_years": spec["stage_two"]["test_years"], "rule": spec["stage_three"],
            "champion": champion, "champion_signs": signs,
            "champion_unstable": [n for n, cs in signs.items() if not crm.is_sign_stable(cs)],
            "trials": trials, "no_values": no_values,
            "promote": [t["candidate"] for t in trials if t["promote"]]}


def _yn(b: bool) -> str:
    return "yes" if b else "no"


def report(out: dict) -> str:
    r = out["rule"]
    lines = ["# Headwind promotion rule (model program, stage three)", "",
             "Built by `scripts/headwind_promotion.py`. Internal. Each candidate is added to the registered pool "
             "and fit, like the pool alone, on county-years before each test year, then scored on that year's "
             "first severe restrictions (severity 3 or 4). A candidate is promoted only when all four checks "
             "hold:", "",
             f"- Gain: AUC at least {r['auc_gain_min']} above the pool alone on at least {r['years_needed']} of "
             f"{len(out['test_years'])} test years.",
             f"- Calibration: the 12-month chance meets the {r['calibration_stage']} stage's ECE target on at "
             "least as many test years as the pool alone.",
             f"- Controls: the median AUC gain beats the best of {r['shuffles']} controls, each with the "
             "candidate's values shuffled across counties within every year.",
             "- Signs: the candidate's coefficient keeps one sign in every test year, and no pool variable that "
             "kept its sign loses it.", "",
             "A pass changes nothing by itself: the monthly job opens an issue, and the registration amendment "
             "comes in a pull request.", ""]
    if not out["trials"]:
        lines += ["No candidate is waiting: every configured input is already in the pool, and "
                  "`stage_three.candidates` in `config/model_program.json` is empty.", ""]
    else:
        lines += ["| Candidate | Years with gain | Median AUC gain | Best control gain | Years calibrated "
                  "(pool, with candidate) | Sign stable | Pool signs lost | Promote |",
                  "|---|---:|---:|---:|---|---|---|---|"]
        for t in out["trials"]:
            lines.append(f"| {t['candidate']} | {t['years_with_gain']} | {t['median_auc_gain']} "
                         f"| {t['best_control_gain']} | {t['years_calibrated']['champion']}, "
                         f"{t['years_calibrated']['challenger']} | {_yn(t['candidate_sign_stable'])} "
                         f"| {', '.join(t['pool_signs_lost']) or 'none'} | {_yn(t['promote'])} |")
        lines.append("")
    if out.get("no_values"):
        lines += [f"Not trialled, because some year has no value: {', '.join(out['no_values'])}.", ""]
    lines += ["## The pool's coefficients by test year", "",
              "Standardized coefficients of the pool alone, one fit per test year. A variable whose sign changes "
              "between years is listed as unstable; the rule only asks that a candidate does not make a stable "
              "one unstable.", "",
              "| Variable | " + " | ".join(str(t) for t in out["test_years"]) + " | Stable |",
              "|---|" + "---:|" * len(out["test_years"]) + "---|"]
    for n, cs in out["champion_signs"].items():
        lines.append(f"| {n} | " + " | ".join(str(c) for c in cs) + f" | {_yn(n not in out['champion_unstable'])} |")
    lines += ["", f"Promoted: {', '.join(out['promote']) or 'none'}.", ""]
    return "\n".join(lines)


def audit(p: dict, names: list[str], champion: list[str], spec: dict) -> list[dict]:
    """Each pool variable through the rule, against the pool without it."""
    return [trial(p, names, [n for n in champion if n != v], v, spec) for v in champion]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--audit", action="store_true")
    args = ap.parse_args()
    spec = json.loads(PROGRAM_PATH.read_text(encoding="utf-8"))["models"]["headwind_county"]
    s2 = spec["stage_two"]
    champion = list(crm.POOL)
    cands = candidates(spec, champion, headwind_inputs.configured())
    names = [*champion, *cands]
    years = range(s2["first_train_year"], max(s2["test_years"]) + 1)
    p = hf.panel(read_csv(crm.COVARIATES_PATH), read_csv(crm.RESTRICTIONS_PATH), years, names)
    out = run(p, names, champion, cands, spec)
    JSON_PATH.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    REPORT_PATH.write_text(report(out), encoding="utf-8")
    for t in out["trials"]:
        print(f"{t['candidate']}: {t['checks']} promote {t['promote']}")
    print(f"Candidates trialled: {len(cands)}; promoted: {out['promote'] or 'none'}; "
          f"pool variables with an unstable sign: {out['champion_unstable'] or 'none'}")
    print(f"Wrote {JSON_PATH.relative_to(ROOT)}, {REPORT_PATH.relative_to(ROOT)}")
    if args.audit:
        print("| Pool variable | Years with gain | Median AUC gain | Best control gain | Checks failed | Passes |")
        print("|---|---:|---:|---:|---|---|")
        for t in audit(p, names, champion, spec):
            failed = ", ".join(k for k, v in t["checks"].items() if not v) or "none"
            print(f"| {t['candidate']} | {t['years_with_gain']} | {t['median_auc_gain']} | {t['best_control_gain']} "
                  f"| {failed} | {_yn(t['promote'])} |")
    return 0


if __name__ == "__main__":
    sys.exit(main())
