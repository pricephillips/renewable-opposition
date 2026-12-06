# Model scorecard

Built 2026-12-06 by `scripts/model_scorecard.py` from the frozen vintages in `data/model/vintages/` and the targets in `config/model_program.json`. Internal.

Each vintage is scored on the outcomes recorded since it was frozen. A **provisional** row's horizon has not ended, so its counts are still growing. A **backtest** row was made after its date. Neither kind opens a stage; only matured live vintages do.

## Renewable Headwind Model, county part

Horizon 12 months. Rank score `has_severe__queue`, chance score `forward__queue`.

| Vintage | Kind | Horizon ends | Status | Counties | Events | Left out | AUC | AUC (chance) | Brier skill | ECE |
|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| backtest_2025-12-31 | backtest | 2026-12-31 | provisional | 2540 | 51 | 0 | 0.757 | 0.708 | 0.011 | 0.000 |
| 2026-12-06 | live | 2027-12-06 | provisional | 2489 | 0 | 0 |  |  |  | 0.019 |

| Stage | Targets (AUC, Brier skill, ECE) | Periods needed | State | Passes in a row |
|---|---|---:|---|---:|
| pilot | 0.65, not set, 0.1 | 1 | closed | 0 |
| sellable | 0.7, 0.1, 0.05 | 2 | closed | 0 |
| premium | 0.75, 0.15, 0.03 | 3 | closed | 0 |

Periods scored: 0. Stop rule: pilot must open by 2027-12-31.

Drift: needs two live vintages.
