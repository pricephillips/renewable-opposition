# Project outcome model (internal)

Which recorded traits of past contested projects go with a confirmed block rather than a confirmed advance. This is an association on decided cases. It is not a forecast for any project, it says nothing about cause, and it is never multiplied into a cost. Registration: `config/project_outcome_registration.json` (registered 2026-12-08).

- Projects: 197 decided (99 blocked, 98 advanced).
- AUC over 50 folds (5-fold, 10 repeats): p10 0.447, median 0.560, p90 0.638.
- AUC with whole states held out: 0.525.
- Out-of-fold Brier skill against the base rate: -0.037; ECE (5 bins): 0.103.
- Gate (data-centers' outcome model floors): **HOLD** (median AUC 0.560 < 0.7; Brier skill -0.037 < 0.05; ECE 0.103 > 0.1).

## Inputs, by size of association

Coefficients are on standardized inputs; a positive one goes with a block. Same-sign share is the share of the 50 fits in which the coefficient kept the sign of its majority.

| Input | Median coefficient | p10 to p90 | Same-sign share |
|---|---|---|---|
| `capacity_missing` | +0.379 | +0.264 to +0.490 | 1.00 |
| `tech_storage` | -0.276 | -0.374 to -0.151 | 1.00 |
| `named_group` | -0.246 | -0.339 to -0.184 | 1.00 |
| `log_capacity_mw` | +0.206 | +0.076 to +0.305 | 1.00 |
| `tech_solar` | +0.140 | -0.067 to +0.297 | 0.84 |
| `log_pop_density` | +0.079 | -0.074 to +0.175 | 0.80 |
| `log_median_hh_income` | -0.062 | -0.205 to +0.053 | 0.78 |
| `tech_wind` | +0.013 | -0.239 to +0.158 | 0.54 |
| `pct_bachelors_plus` | +0.009 | -0.126 to +0.206 | 0.54 |
| `event_year` | +0.005 | -0.094 to +0.112 | 0.54 |
| `dem_share_2p_2020` | +0.003 | -0.165 to +0.157 | 0.50 |

## Limits

- The decided cases are those a source reported and an agent confirmed, not a sample of all projects.
- Dates are mostly years, so no input is cut at the decision date; inputs that can follow the decision (litigation, state law, the county score) were left out at registration.
- Nothing here reaches a page or a client.
