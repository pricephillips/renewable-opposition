# Trigger backtest (internal)

Registration: `config/trigger_backtest_registration.json` (2026-12-09). Script: `scripts/trigger_backtest.py`. The design is data-centers' `trigger_backtest.py`, with a county-year unit.

Frame: 30617 at-risk county-years from 2015 to 2025, with 349 first severe rules. Each trigger reads only records dated before the year it is tested on.

Every rate here is a past association: it says what tended to follow, never what caused it. The record grew sharply in 2025 and 2026, so a recent trigger partly marks a county the sources now reach. Records dated before a year may have been found later.

| Trigger | Grade | Hits / triggered | Hit rate | Base rate | Rate ratio (90%) | Early, late, covered | Recall | Lead (years) |
|---|---|---:|---:|---:|---|---|---:|---:|
| A local siting standard (severity 2) enacted in the county in the last two years | C | 21 / 757 | 0.0277 | 0.011 | 1.003 (0.664 to 1.406) | 0.511, 1.056, 0.813 | 0.0602 | 1.0 |
| A bordering county had a severe rule enacted in the last year | B | 72 / 1756 | 0.041 | 0.0096 | 1.373 (1.031 to 1.711) | 2.049, 1.253, 0.724 | 0.2063 | 1.0 |
| Another county in the state had a severe rule enacted in the last year | A | 260 / 12907 | 0.0201 | 0.005 | 2.997 (2.477 to 3.71) | 4.105, 2.728, 2.102 | 0.745 | 1.0 |
| A contested project on record in the county in the last year | C | 10 / 221 | 0.0452 | 0.0112 | 2.026 (0.969 to 3.409) | None, 2.198, 1.744 | 0.0287 | 1.0 |
| A lawsuit, petition or referendum drive, or protest over a project in the county in the last two years | C | 8 / 159 | 0.0503 | 0.0112 | 2.321 (0.971 to 3.687) | 3.416, 2.224, 1.775 | 0.0229 | 2.0 |
| A named local opposition group in the county known by the origin | D | 2 / 101 | 0.0198 | 0.0114 | 1.785 (0.637 to 5.553) | None, 2.073, 0.978 | 0.0057 | 6.5 |
| A solar, wind or storage interconnection request in the county in the last year | A | 138 / 7247 | 0.019 | 0.009 | 1.722 (1.362 to 2.084) | 2.311, 1.589, 1.509 | 0.3954 | 1.0 |
| A request of 300 MW or more in the county in the last year | A | 29 / 1384 | 0.021 | 0.0109 | 1.502 (1.047 to 2.028) | 2.018, 1.43, 1.976 | 0.0831 | 1.0 |

Grades (registered): A, a strong record; B, some record; C, weak; D, no sign. The early half is before 2020. A state-level trigger is stratified by year only.

## Not tested

- A state siting law enacted in the last year: data/processed/state_policies.csv carries no effective date yet (model program, stage four).
- A moratorium proposed at the county: the record keeps a restriction's current status only, so a proposal later enacted is not on file as a proposal.
