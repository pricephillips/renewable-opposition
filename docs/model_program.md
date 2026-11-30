# Model improvement program: Renewable Headwind Model, then the cost model

**Status:** November 29, 2026. Stages one to three of the Headwind program are built: frozen monthly vintages (each a month's county scores saved and never edited) with a forward scorecard (a script that scores each vintage against the outcomes recorded after it), rolling yearly backtests, and the promotion rule with a drift check. The monthly grading of the two improvement tracks (section 7) is also built. Everything else here is a plan. The program serves Build-Out goals R1 to R5 and D16.

Price asked for a program that takes the renewables models to a final state, where they need little oversight, give high output and carry low risk and cost. The Renewable Headwind Model comes first and the cost model second. This page says what "final" means for each model in measurable terms, the stages that get there, the automatic steps that replace a person's review, and what each run costs. It mirrors the data center model work in data-centers (research scouts, challengers that report and never ship, a boosted challenger behind the calibration gate) and shares formats with it rather than copying code.

## 1. What "final" means

### Renewable Headwind Model, county part

The model is final when the scorecard (`scripts/model_scorecard.py`) shows the sellable stage open and nothing in its upkeep waits on a person. In numbers:

| Gate | Measure | Target | Where it is checked |
|---|---|---|---|
| Ranking | forward AUC (area under the ROC curve: the chance that a county which later enacted a severe rule scores above one that did not) of the score the band is cut from | 0.70 or more | scorecard, each matured vintage |
| Accuracy | Brier skill of the 12-month chance (accuracy gain over the base rate) | 0.10 or more | scorecard |
| Calibration | ECE of the 12-month chance (expected calibration error: the average gap between stated chances and observed shares) | 0.05 or less | scorecard |
| Track record | matured yearly periods in a row that pass | 2 | scorecard stage rule |
| Upkeep | runs, freezes, scores and opens or closes stages with no person | every month | `model-inputs.yml` |
| Change control | a new input or method replaces the current one only by the promotion rule (section 3) | every change | the challenger trial and its pull request |

The targets live in `config/model_program.json`, the one place the scorecard reads them. `docs/headwind_strategy.md` explains why each level was chosen. A matured period is a vintage whose 12-month horizon has ended. The earliest dates are set by time, not work: the first live vintage is frozen on December 6, 2026, so the pilot stage can open in December 2027 at the earliest and the sellable stage in December 2028.

### Renewable Headwind Model, project part

The project part ranks later interconnection requests at an AUC of 0.546, close to a coin toss. It stays internal. It is final when it either reaches the pilot targets on a forward test or is retired at the end of 2027. The county part does not depend on it.

### Cost model

The cost model predicts nothing, so its final state is measured by parity with the data center cost model and by upkeep. It is final when every gate below holds:

| Gate | Measure | Target |
|---|---|---|
| Shared core | `scripts/cost_ledger.py` runs on the pinned `cost_core.py`; a `config/cost_format.lock` matches the one in data-centers | no copied cost code left |
| Spec 039 parity | market-scoped anchors, the carrying cost on deployed capital, per-site cost cards, a staff-only page | all four built |
| Sources | every anchor has a source URL and a re-verify-by date | 100 percent |
| Freshness | anchors past their re-verify-by date | none older than 30 days |
| Coverage | decided contested projects with dates, each priced or withheld with a stated reason | 100 percent accounted for |
| Framing | no probability multiplied into any cost; the cost layer stays internal | a test fails otherwise |

## 2. How it runs without oversight

Every step is a script on a schedule or an agent pair (a drafting agent and an independent reviewing agent). Merging a pull request is the only step a person takes. No new schedule is added: each step rides a job that already runs.

| Step | What does it | When |
|---|---|---|
| Measure | `scripts/model_vintage.py` freezes the month's scores; `scripts/model_scorecard.py` scores every vintage and applies the stage rule | monthly, in `model-inputs.yml` (built) |
| Alert | the same job opens an issue when a stage opens or closes | monthly (built) |
| Propose | the shared research scouts, Gov Data Scout and Repo Scout in data-centers; the wanted inputs in `config/headwind_inputs.json` | their own schedules (existing) |
| Trial | the renewables integrator tries a picked paper or input as a challenger in `headwind_compare.py` or `headwind_search.py` (`docs/SCOUT_BUILDS.md`, path 3b) | the weekly build session (existing) |
| Promote | `scripts/headwind_promotion.py` applies the promotion rule (section 3) and opens an issue on a pass; the qc-auditor agent checks the amendment's branch | monthly (built), then the trial's pull request |
| Feed | the Renewable Daily Check dates undated severe rules (severity 3 or 4) with the instrument-reader and blind-reviewer agents | daily (stage four) |
| Guard | drift between vintages, input freshness, the refusal list in data-centers, the stop rule | monthly and on every build |

## 3. Stages: Renewable Headwind Model

**Stage one: measure (built November 26, 2026).** The month's scores are frozen with the commit and input hashes that made them, and never edited. The scorecard scores each vintage on the rules enacted after its date, applies the stage rule to decide whether each stage opens, and labels backtests and unfinished horizons so they never open a stage. The county model now also writes `forward__<run>`, the held-back model's score for each county with no severe rule through 2025, which the scorecard reads as a 12-month chance.

The first backtest (a test on past data: the model as of December 31, 2025, scored on the 2026 rules recorded so far) was run locally on November 26, 2026 and is not committed. It gave AUC 0.756 for the band's score, AUC 0.713 for the chance score and ECE 0.002, all within the pilot targets, and Brier skill 0.011 against a pilot target of 0.05. The monthly run of December 6, 2026 is set to freeze this backtest and the first live vintage in the repository.

**Stage two: make the 12-month chance accurate.** The low Brier skill is the first gap. Three changes, each tried as a challenger: a label fit to a 12-month window rather than four years; recalibration on the latest full year before each freeze (`docs/headwind_strategy.md`, section 6); and rolling-origin backtests (fit through year Y minus 1, score year Y, for 2022 to 2025), which give four forward periods now for internal decisions. Gate: Brier skill 0.05 or more on at least three of the four rolling years, with AUC no lower than today.

Built on November 28, 2026 as `scripts/headwind_forward.py`, which runs in the monthly job (`data/model/headwind_forward.md`). It fits five challengers on each test year from 2022 to 2025, using only the years before it: the current four-year score turned into one year, a yearly model, the yearly model recalibrated on its last training year, the yearly model with its level set to the last year's event rate, and a yearly model fit on the last four years only. All five rank about as well as today's score (median AUC 0.749 to 0.755). None reaches a Brier skill of 0.05 in any year. The best median is 0.013 (the recalibrated yearly model). The report also gives a ceiling: the Brier skill a perfectly calibrated version of each ranking would reach on its own test year. It is 0.022 to 0.038 in every year. With about 2 percent of at-risk counties (those with no severe rule before the year) enacting a first severe rule each year, a ranking this strong cannot reach 0.05 over 12 months, however it is calibrated. Better calibration alone will not close the gap. The ranking has to improve, which is what stages three and four work on. Until Price decides otherwise, `config/model_program.json` sets no Brier skill target for the pilot stage, because the pilot band shows no chance. The sellable and premium stages keep theirs.

**Stage three: the promotion rule.** A challenger replaces the current model only when it adds at least 0.01 forward AUC on at least three of the four rolling years, keeps the calibration gate, beats the best of ten shuffled controls, and keeps every variable's sign stable. The integrator appends the registration amendment, and the qc-auditor checks the branch. The same stage adds a drift check: a vintage whose ranking correlates below 0.9 with the last one, or that moves more than 10 percent of counties between bands, opens an issue.

Built on November 29, 2026 as `scripts/headwind_promotion.py`, which runs in the monthly job after stage two (`data/model/headwind_promotion.md`). The current model is the registered pool of variables. Each challenger is the pool plus one candidate, and both are fit on the county-years before each test year from 2022 to 2025. The candidates are every input in `config/headwind_inputs.json` that the pool does not list yet, then any variable named in `config/model_program.json` (`stage_three.candidates`). So adding an input file to the config is enough for the next monthly run to put it through the rule. A shuffled control is the same challenger with the candidate's values shuffled across counties within each year. The calibration check asks that the 12-month chance meets the pilot stage's ECE target on at least as many test years as the pool alone. The sign check asks that the candidate keeps one sign in every year and that no pool variable with a stable sign loses it. A pass opens an issue, and the registration amendment comes in a pull request from the build session. No candidate is waiting today, because every configured input is already in the pool.

The report also lists the pool's coefficients for each test year. Four of the 20 pool variables change sign between years: the bachelor's degree share, solar capacity, income per person and the yearly median household income. A one-off check (`python scripts/headwind_promotion.py --audit`, run on November 29, 2026) put each pool variable through the rule as if it were new, against the pool without it. Only the state's share of counties with a severe rule (`state_severe_share`) passes all four checks: it adds at least 0.01 AUC in all four years, and 0.018 at the median. The local governments input (`in_local_govts`) adds 0.0105 at the median, but 0.01 or more in only two years, and it also fails the sign check. Each of the other 18 pool variables adds less than 0.01 in every year once the rest of the pool is in. A smaller pool is therefore a challenger to try in stage four.

The drift check is part of `scripts/model_scorecard.py`. It compares the two latest live vintages on the counties both hold: the rank correlation (Spearman) of the score the band is cut from, and the share of counties whose band changed. The limits (0.9 and 10 percent) are in `config/model_program.json` (`drift`). The first comparison comes with the second live vintage, in January 2027.

**Stage four: the data that moves the score.** In the wide search, more county attributes added nothing to the score, so the next inputs are dated records. In order of need: dates for the 1,062 undated rule rows (a small daily slice in the Renewable Daily Check, R3); cropland share from the USDA Census of Agriculture, with no NASS key (built, below); and state siting law effective dates from LegiScan.

The dating step was built on November 30, 2026. On that day 1,051 published instruments (1,062 rows) carried no year, and 277 of them were severe. In `data/model/county_labels.csv`, 205 counties had an undated severe rule (`has_undated_severe` = 1), and the at-risk frame leaves them out. The Renewable Daily Check now dates five a day (`docs/VERIFICATION_ROUTINE.md`, section 5d). `scripts/verification_batch.py --dates` picks severe rules first, and then those that touch more counties. The instrument-reader and the blind-reviewer each read the instrument or the minutes that adopted it. An agreed date goes in `data/review/date_resolutions.csv`, and the build lays it on the undated rows. At five a day, the 277 severe instruments take about 55 days (about eight weeks) if every reading finds its document.

The farmland inputs were built on November 30, 2026. `scripts/fetch_headwind_nass_census.py` reads the USDA Census of Agriculture from the NASS bulk file, which needs no key, and writes the cropland share of each county's land and the farm land value per acre for every census from 1997 to 2022. They are two inputs in `config/headwind_inputs.json`, read with a two-year lag because each census comes out about two years after its reference year. The bulk file is read directly because the data-centers copy could not be reached when the inputs were built. Both inputs went through the promotion rule, and neither passes. Cropland share comes closer. It keeps its sign and beats the shuffled controls. However, it adds 0.007 AUC at the median and 0.01 or more in only one year, and it makes the sign of the agriculture support share unstable. Land value per acre adds 0.0003 at the median. On the project part, on the "withdrawn within three years" label, cropland share adds 0.013 AUC out of time and 0.002 in cross-validation. Registration needs 0.01 in both.

The smaller pool was tried the same day as a sixth stage two challenger, `yearly_sparse`: the yearly model with an L1 penalty (a penalty on the size of the coefficients that sets the weakest to zero, so weak variables drop out). The penalty's strength is chosen on the last training year only, so the test year plays no part in the choice. It ranks counties as well as the full pool (median AUC 0.7489 against 0.7488). It keeps 13 or 14 variables in 2022 and 2023 and 5 or 6 in 2024 and 2025. Four variables are kept in every year: the neighboring and same-state shares of counties with a severe rule, queue capacity and local governments. In these backtests, the smaller pool gives the same ranking with fewer inputs to keep current. Changing the pool is a registration amendment, so it waits for a pull request that proposes one.

**Stage five: the project part decision.** At the end of 2027 the project part either meets the pilot targets on a forward test or is retired. Grid cost (the LBNL cost studies) stays deferred until its license is known.

## 4. Stages: cost model

**Stage C1: the shared core.** Pin `cost_core.py` from data-centers with a `config/cost_format.lock`, move `scripts/cost_ledger.py` onto it, and delete the copied code. This closes the gap the staff admin page lists.

Built on November 30, 2026, as step 2 of the shared core plan Price approved on November 13 (`docs/shared_cost_core_plan.md` in data-centers). `scripts/cost_core.py` is the same bytes as data-centers' `cost_core.py`, and `config/cost_format.lock` pins its SHA-256 with the same values as the data-centers lock. `scripts/cost_ledger.py` and `scripts/cost_cfo.py` now take the anchor format, the date spans, escalation, capital at risk, the deferral cost and the wording guard from the core, so the copied code is gone. Every file under `data/cost/` and the stale anchor report came out byte for byte the same before and after the change, on the run dates of November 12 and November 30, 2026. `tests/test_cost_ledger.py` fails when the core and the lock differ, and the weekly shared formats job (`shared-formats.yml`) compares the lock with the data-centers one.

**Stage C2: spec 039 parity in the ledger.** Market-scoped anchors and the carrying cost on deployed capital.

**Stage C3: what staff read.** Per-site cost cards and a staff-only cost page.

**Stage C4: upkeep with no person.** The weekly cost job already keeps one issue open for stale anchors. Each stale anchor becomes a card for a reading agent and a blind reviewer, and the record-editor applies what both readings agree on. A coverage check accounts for every decided contested project with dates, priced or withheld with a reason.

Three calls in spec 039 belong to Price and shape C2 and C3: which anchors take markets and from which publishers, where the staff page lives, and whether the cost files stay in this public repository.

## 5. Cost per run

| Part | Actions minutes | Claude usage |
|---|---|---|
| Stage one: freeze and scorecard | under 1 minute a month, inside the monthly job | none |
| Stage two: rolling-origin backtests | under 1 minute a month, inside the same job (12 seconds locally) | none |
| Stage three: promotion rule and drift check | about 17 to 18 seconds per waiting candidate, plus 10 seconds to build the yearly data (both locally), inside the same job | none |
| Challenger trials | one proof run per trial | inside the weekly build session, only when a pick exists |
| Dating undated rules | none beyond the daily job | five items a day inside the Daily Check (section 5d) |
| Cost upkeep | the weekly cost job (existing) | a reading pair only when an anchor is stale |

## 6. Sharing with data-centers

`config/model_program.json`, the vintage files and `data/model/vintages/manifest.csv` make up a shared format (no script is shared). The data center models can adopt the same entries and pin the format, as `variable_core.py` is pinned, without either repository copying the other's scripts.

## 7. Standing improvement: pipeline depth and algorithm breadth

Price asked on November 26, 2026 for a structure that keeps improving the renewables pipeline (depth) and the algorithm (breadth). This page reads the two words as two tracks. Depth is how complete, sourced and dated the record is: the sources, extractors, county checks, verification and rule dates the models learn from. Breadth is how widely the models are tested and how far they have reached: the Headwind Model's inputs, the challengers tried, its stages, and the cost model's parity.

Each track is a list of measures in `config/improvement_program.json`. A measure names the file it is read from, a target and a date, and the routine that moves it. `scripts/improvement_scorecard.py` grades every measure once a month in the model inputs job, after the model scorecard. Each grade is met, on pace or behind, or missing when the measure's file cannot be read. On pace means the value is at least where a straight line from its first grade to its target date would put it today (at most, for a measure where lower is better, such as overdue outcomes). A milestone (a yes or no measure, such as the cost core pin) is on pace until its date. The grades go to `data/model/improvement_history.csv`, one row per measure per month.

A measure graded behind two months in a row opens one issue that month. The issue lists each such measure with the routine that moves it (such as the Renewable Daily Check, a county sweep, the scouts or the build session). The grading costs no Claude usage and under a minute of Actions time. It changes no schedule: the routines it names keep their own prompts and pace.

The first grade (November 26, 2026) set each measure's starting point. A negative check is a reviewed record that someone searched the county's codes, minutes and news for a restriction and found none. A county counts as examined by a county check when `data/review/examination_log.csv` lists it.

| Track | Measure | Value | Target |
|---|---|---:|---:|
| Depth | Severe restrictions checked against a document read | 0.108 | 0.5 by 2027-06-30 |
| Depth | Counties with a record or a negative check | 0.439 | 0.75 by 2027-12-31 |
| Depth | Counties in the county check log | 0.005 | 0.25 by 2027-12-31 |
| Depth | Severe restrictions with an enactment year | 0.814 | 0.95 by 2027-06-30 |
| Depth | Sources with an archived copy | 0.575 | 0.9 by 2027-03-31 |
| Depth | Contested project outcomes overdue for a reading | 123 | 20 by 2027-06-30 |
| Depth | Development scout candidates resolved | 0 | 300 by 2027-06-30 |
| Breadth | Wanted Headwind input themes with an input built | 0.429 | 0.6 by 2027-06-30 |
| Breadth | Papers, methods or tools trialled with an outcome | 0 | 6 by 2027-06-30 |
| Breadth | Headwind pilot stage open | not graded yet | open by 2027-12-31 |
| Breadth | Cost model on the shared cost core | 0 | 1 by 2027-03-31 |

The targets are a first setting. A target changes in the config, with the reason in the pull request. A new measure (a source family, a state, another technology) is one more entry of a kind the script already knows.
