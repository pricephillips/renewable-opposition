# Renewable Headwind Model: project part

Written by `scripts/headwind_model.py` under `config/headwind_model_registration.json` (registered 2026-11-20). Do not edit by hand. Internal, staff only. Read `docs/headwind_model.md` first.

**What it measures.** Among interconnection requests for solar, wind and storage, how far the county's record before the request (its local rules, its neighbours' rules, its own earlier requests and its attributes) sets the requests that withdrew apart from the others, beyond what the request itself says (year, size, technology, grid region). A withdrawal is not opposition: most have market or grid reasons. Associations only, never cause.

**Promotion rule.** The calibration gate says PROMOTE, and the county variables add at least 0.01 AUC over the request-only model, both in cross-validation and out of time. AUC is the chance that a withdrawn request, picked at random, scores above one that did not withdraw; 0.5 is a coin toss.

## Label: withdrawn, among resolved requests made 2010 to 2019 (registered, primary)

**Verdict: PROMOTE.** Requests: 6742 (5576 withdrew, 1166 reached operation).

| Measure | Request only | Request and county | Gain |
|---|---:|---:|---:|
| Cross-validated AUC (median of 25 folds) | 0.626 | 0.657 (p10 0.640, p90 0.668) | 0.031 |
| State-grouped AUC (5 folds by state) | 0.501 | 0.575 | 0.074 |
| Out of time: fit 2010 to 2016 (3656 requests), score 2017 to 2019 (3086) | 0.531 | 0.541 | 0.010 |

Calibration gate on the recalibrated score: PROMOTE. Brier skill 0.075, ECE 0.006. Regularization C = 1.0.

County variables kept (each keeps its sign on all 25 folds; standardized coefficients, positive means more often withdrew):

| Variable | Coefficient | Fold min | Fold max |
|---|---:|---:|---:|
| the state's earlier requests: share withdrawn (smoothed) | 0.283 | 0.250 | 0.337 |
| median household income (log) | -0.187 | -0.236 | -0.107 |
| neighbouring counties' earlier requests: share withdrawn (smoothed) | 0.176 | 0.146 | 0.213 |
| share with a bachelor's degree | 0.129 | 0.078 | 0.167 |
| the county's earlier requests: share withdrawn (smoothed) | 0.097 | 0.066 | 0.139 |
| share of neighbouring counties with a dated severe rule | 0.070 | 0.012 | 0.107 |
| a local rule on the technology with no year | 0.061 | 0.018 | 0.109 |
| presidential margin before the request (Democratic minus Republican) | 0.051 | 0.008 | 0.083 |
| the county's earlier requests: how many (log) | 0.049 | 0.017 | 0.086 |
| contested renewables projects in the county before the request (log) | -0.048 | -0.079 | -0.005 |
| solar and wind MW already operating (log) | -0.047 | -0.089 | -0.020 |
| a severe local rule (severity 3 or 4) on the technology, dated before the request | -0.020 | -0.056 | -0.000 |

Dropped for changing sign across folds: siting standards (severity 1 or 2) on the technology, dated before the request; population density (log); data center opposition events in the county before the request (log).

| Local rule in the county before the request | Requests with it | Share withdrew, with it | Share without it |
|---|---:|---:|---:|
| a severe local rule (severity 3 or 4) on the technology, dated before the request | 134 | 0.851 | 0.827 |
| siting standards (severity 1 or 2) on the technology, dated before the request | 166 | 0.898 | 0.825 |
| a local rule on the technology with no year | 1130 | 0.873 | 0.818 |

Check on contested projects: the county part of this score, applied to 170 contested projects with a confirmed outcome (86 blocked), ranks blocked above advanced projects with AUC 0.526.

Plug-in inputs (config/headwind_inputs.json, every one configured, registered or not), each added on its own to the model selected from the core county variables without plug-ins (AUC 0.657 in cross-validation, 0.541 out of time; C = 1.0). An input counts only if it keeps its sign on all 25 folds and adds at least 0.01 AUC both ways.

| Input | Requests with a value | Coefficient (median) | Same sign on every fold | Cross-validated AUC gain | Out-of-time AUC gain |
|---|---:|---:|---|---:|---:|
| log of per capita personal income in the county, the year before the request (BEA) | 100% | 0.012 | no | -0.000 | -0.000 |
| county population change over the five years before the year preceding the request (BEA) | 100% | -0.044 | no | -0.000 | -0.000 |
| county house price change over five years, as of the year before the request (FHFA) | 94% | 0.056 | yes | 0.001 | 0.004 |
| county poverty rate, the year before the request (SAIPE) | 100% | -0.003 | no | 0.000 | 0.000 |
| log of county median household income, the year before the request (SAIPE) | 100% | 0.330 | yes | 0.001 | 0.003 |
| log of county employment, the year before the request (County Business Patterns) | 100% | -0.075 | yes | -0.000 | -0.001 |
| share of county establishments in construction, the year before the request (County Business Patterns) | 100% | -0.054 | yes | -0.000 | -0.000 |
| share of county establishments in utilities, the year before the request (County Business Patterns) | 100% | 0.022 | yes | 0.000 | -0.000 |
| share of county establishments in agriculture support, the year before the request (County Business Patterns) | 100% | 0.108 | yes | 0.002 | -0.000 |
| log of the local governments in the county (incorporated places and town or township governments, 2024) | 100% | 0.038 | no | -0.000 | 0.001 |
| cropland share of the county's land, from the latest Census of Agriculture published before the request year | 100% | 0.008 | no | -0.002 | -0.000 |
| log of farm land and buildings value per acre (dollars, nominal), from the latest Census of Agriculture published before the request year | 100% | -0.159 | yes | -0.001 | 0.003 |

## Label: withdrawn within three years, requests made 2010 to 2022 in CAISO, ISO-NE, MISO and PJM (added after the first fit)

**Verdict: HOLD.** Requests: 9694 (4547 withdrew within three years, 5147 did not).

| Measure | Request only | Request and county | Gain |
|---|---:|---:|---:|
| Cross-validated AUC (median of 25 folds) | 0.670 | 0.677 (p10 0.665, p90 0.689) | 0.007 |
| State-grouped AUC (5 folds by state) | 0.647 | 0.654 | 0.006 |
| Out of time: fit 2010 to 2018 (4069 requests), score 2019 to 2022 (5625) | 0.547 | 0.557 | 0.010 |

Calibration gate on the recalibrated score: PROMOTE. Brier skill 0.087, ECE 0.030. Regularization C = 0.01.

County variables kept (each keeps its sign on all 25 folds; standardized coefficients, positive means more often withdrew within three years):

| Variable | Coefficient | Fold min | Fold max |
|---|---:|---:|---:|
| the county's earlier requests: how many (log) | 0.131 | 0.096 | 0.159 |
| presidential margin before the request (Democratic minus Republican) | 0.127 | 0.107 | 0.147 |
| median household income (log) | -0.101 | -0.116 | -0.077 |
| solar and wind MW already operating (log) | -0.098 | -0.118 | -0.068 |
| siting standards (severity 1 or 2) on the technology, dated before the request | -0.070 | -0.088 | -0.052 |
| the state's earlier requests: share withdrawn (smoothed) | 0.028 | 0.012 | 0.050 |

Dropped for changing sign across folds: a severe local rule (severity 3 or 4) on the technology, dated before the request; a local rule on the technology with no year; share of neighbouring counties with a dated severe rule; the county's earlier requests: share withdrawn (smoothed); population density (log); share with a bachelor's degree; contested renewables projects in the county before the request (log); data center opposition events in the county before the request (log); neighbouring counties' earlier requests: share withdrawn (smoothed).

| Local rule in the county before the request | Requests with it | Share withdrew within three years, with it | Share without it |
|---|---:|---:|---:|
| a severe local rule (severity 3 or 4) on the technology, dated before the request | 267 | 0.434 | 0.470 |
| siting standards (severity 1 or 2) on the technology, dated before the request | 483 | 0.335 | 0.476 |
| a local rule on the technology with no year | 1861 | 0.447 | 0.474 |

Check on contested projects: the county part of this score, applied to 170 contested projects with a confirmed outcome (86 blocked), ranks blocked above advanced projects with AUC 0.478.

Plug-in inputs (config/headwind_inputs.json, every one configured, registered or not), each added on its own to the model selected from the core county variables without plug-ins (AUC 0.677 in cross-validation, 0.557 out of time; C = 0.01). An input counts only if it keeps its sign on all 25 folds and adds at least 0.01 AUC both ways.

| Input | Requests with a value | Coefficient (median) | Same sign on every fold | Cross-validated AUC gain | Out-of-time AUC gain |
|---|---:|---:|---|---:|---:|
| log of per capita personal income in the county, the year before the request (BEA) | 100% | -0.029 | no | -0.001 | -0.001 |
| county population change over the five years before the year preceding the request (BEA) | 100% | 0.031 | yes | -0.001 | -0.006 |
| county house price change over five years, as of the year before the request (FHFA) | 98% | 0.009 | no | 0.000 | 0.000 |
| county poverty rate, the year before the request (SAIPE) | 100% | 0.187 | yes | 0.003 | 0.002 |
| log of county median household income, the year before the request (SAIPE) | 100% | -0.127 | yes | -0.000 | -0.000 |
| log of county employment, the year before the request (County Business Patterns) | 100% | 0.023 | no | -0.001 | 0.001 |
| share of county establishments in construction, the year before the request (County Business Patterns) | 100% | -0.010 | no | -0.000 | -0.000 |
| share of county establishments in utilities, the year before the request (County Business Patterns) | 100% | 0.031 | yes | 0.000 | -0.000 |
| share of county establishments in agriculture support, the year before the request (County Business Patterns) | 100% | 0.108 | yes | 0.003 | 0.006 |
| log of the local governments in the county (incorporated places and town or township governments, 2024) | 100% | -0.054 | yes | -0.001 | -0.000 |
| cropland share of the county's land, from the latest Census of Agriculture published before the request year | 100% | -0.165 | yes | 0.002 | 0.013 |
| log of farm land and buildings value per acre (dollars, nominal), from the latest Census of Agriculture published before the request year | 100% | -0.097 | yes | 0.001 | 0.002 |

## Limits

- Withdrawal is the outcome, and most withdrawals have market or grid reasons. The model cannot separate a withdrawal forced by local opposition from one forced by an interconnection cost.
- A county's record is only as complete as its examination: most counties have not been examined, so "no rule before the request" can mean no source looked.
- Many local rules have no year and cannot be placed before or after a request; they are flagged, not counted.
- The census covariates are 2020 to 2024 values for requests made 2010 to 2022; the election margin is the one before each request.
- The registered label leaves out requests still active, so it leans toward requests that resolved quickly. The three-year label keeps them, but only in the four regions that date their withdrawals.
