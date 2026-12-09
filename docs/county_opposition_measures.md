# County measures of local opposition

`scripts/county_opposition_measures.py` counts the local opposition on record in each county, cut at set dates. It is the renewables counterpart of `county_history_measures.py` in pricephillips/data-centers. The code is this repository's own. Measures that mean the same thing in both repositories keep the same column names, so each repository can read the other's file. The build writes `data/processed/county_opposition_measures.csv` every time it runs.

data-centers counts local news items. This file counts this repository's own sourced records: contested projects, organizing actions, local restrictions and named opposition groups.

## How dates work

Each row is one county at one cut date (`as_of`). A measure counts only records dated on or before that date, so a cut at the end of 2022 reads no later record. A record with no date is not counted. The cut dates are in `config/opposition_tracking.json` (`measures.as_of`). The word `latest` (or `today`) stands for the newest record date in the inputs, so the same inputs always give the same file. A county gets a row for a cut date only when it has at least one record by that date.

## Columns

| Column | What it counts | Shared with data-centers |
|---|---|---|
| `conflict_items` | contested projects dated in the county | yes |
| `conflict_years` | calendar years with a contested project | yes |
| `types_contested` | technologies among the contested projects | yes |
| `energy_conflicts` | the same as `conflict_items`, since every project here is an energy project | yes |
| `heavy_use_conflicts` | left empty: these records hold no other kinds of development | yes |
| `strong_tactics` | contested projects whose record reports a lawsuit, a petition or referendum drive, or a protest or rally | yes |
| `named_groups` | contested projects that name an opposition group with a source | yes |
| `stopped_steps` | left empty: outcome counts by county stay out of this file | yes |
| `years_since_conflict` | years from the latest contested project to the cut date (20 when none) | yes |
| `lawsuits` | contested projects with litigation on record | no |
| `petition_referendum` | contested projects whose record reports a petition, referendum or recall drive, or that have a read row in `data/review/organizing_actions.csv` | no |
| `protest_rally` | contested projects whose record reports a protest, rally or march | no |
| `restrictions_enacted` | dated local restriction instruments (county or municipal) enacted in the county | no |
| `moratoria_enacted` | the moratoria among them | no |
| `groups_same_county`, `groups_same_company`, `groups_next_door`, `groups_other_development` | opposition groups in each tier of `data/processed/opposition_groups_county.csv` known by the cut date | no |
| `first_record` | the earliest dated record of any kind in the county | no |
| `examined` | `yes` when a county check was run (`data/review/examination_log.csv`) | no |

The tactic counts read the record's own text (its description, long description and opposition type), which comes from the record's source. A count says what the record reports. It does not say how often a tactic happened.

## What the file does not say

The file is descriptive. It holds no outcome and no score. A zero in a county that was never examined (`examined` is `no`) means only that nothing is on record. Nothing here says that opposition caused a decision.

No measure enters the Renewable Headwind Score unless it passes a registered test first, as data-centers did for its own measures. In data-centers, the opposition records, the named groups and the land-use appeals all showed no gain over its score (tested from December 3 to 4, 2026). The test here is the promotion rule of the model program (`docs/model_program.md`, stage three). It is fixed in advance, and it cuts each measure before the year it forecasts.

## The test against the Headwind Score

`scripts/build_headwind_opposition.py` cuts four of the measures at the end of every year and writes them to `data/reference/headwind_inputs/county_opposition.csv`. The four measures are contested projects, strong tactics, named groups in the county and named groups in a bordering county. Each one is a plug-in input in `config/headwind_inputs.json`. A county-year reads the counts from the end of the year before, so a record from the forecast year never enters. A county with no record reads 0, not a missing value. The monthly model inputs job rebuilds the file and puts each input through the promotion rule. An input enters the score only when it passes all four checks and a registration amendment adds it.

On December 9, 2026, none of the four passed (`data/model/headwind_promotion.md`). None added 0.01 AUC in any of the four test years from 2022 to 2025. Contested projects came closest, with a median gain of 0.0042, but the best shuffled control gained 0.0059. Named groups in the county also changed sign between years. This matches the data-centers result. In both, the county's own record of opposition adds no measurable gain to a ranking that already holds its neighbours' and its state's restrictions. The record also grows each month, so the rule tests the four inputs again in every monthly run.
