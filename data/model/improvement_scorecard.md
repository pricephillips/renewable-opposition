# Improvement scorecard

Graded 2026-12-06 by `scripts/improvement_scorecard.py` against the targets in `config/improvement_program.json`. Internal. A measure is met, on pace (on or above a straight line from its first grade to its target date) or behind.

## Pipeline depth: a complete, sourced and dated record

| Goal | Measure | Value | Target | By | Status | Moved by |
|---|---|---:|---:|---|---|---|
| R1 | Severe restrictions (severity 3 or 4) checked against a document read | 0.122 | 0.5 | 2027-06-30 | behind | Renewable Daily Check (docs/VERIFICATION_ROUTINE.md); /verify-evidence |
| R2 | Counties with a record or a negative check | 0.439 | 0.75 | 2027-12-31 | behind | /sweep-counties (county-examiner, docs/COUNTY_CHECK.md) |
| R2 | Counties in the county check log | 0.008 | 0.25 | 2027-12-31 | behind | /sweep-counties (county-examiner, docs/COUNTY_CHECK.md) |
| R3 | Severe restrictions with an enactment year | 0.816 | 0.95 | 2027-06-30 | behind | instrument-reader and status-checker readings (/verify-evidence, /check-status) |
| R1 | Sources with an archived copy | 0.521 | 0.9 | 2027-03-31 | behind | source-archive.yml |
| R3 | Contested project outcomes overdue for a reading | 121 | 20 | 2027-06-30 | behind | Renewable Daily Check, outcome half (outcome-reader) |
| R3 | Development scout candidates resolved by a reading | 2 | 300 | 2027-06-30 | behind | Renewable Daily Check, development candidates (docs/development_scout.md) |
| R3 | Uncertain queue matches waiting for a reading | 29 | 0 | 2027-03-31 | on pace | Renewable Daily Check, queue matches (docs/VERIFICATION_ROUTINE.md, section 5e) |

## Algorithm breadth: models tested widely and promoted only by rule

| Goal | Measure | Value | Target | By | Status | Moved by |
|---|---|---:|---:|---|---|---|
| R4 | Wanted Headwind input themes with at least one input built | 0.429 | 0.6 | 2027-06-30 | behind | shared scouts in data-centers, then the renewables integrator (docs/SCOUT_BUILDS.md) |
| R4 | Papers, methods or tools trialled with a recorded outcome | 0 | 6 | 2027-06-30 | behind | the weekly renewables build session (docs/SCOUT_BUILDS.md, path 3b) |
| R4 | Renewable Headwind Model pilot stage open (1 open, 0 closed) | 0 | 1 | 2027-12-31 | on pace | docs/model_program.md, stages two to four |
| D16 | Cost model runs on the shared cost core (lock present) | 1 | 1 | 2027-03-31 | met | docs/model_program.md, stage C1 |

## Behind two months in a row

None.
