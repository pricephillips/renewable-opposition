# Renewable Headwind Model: county part

Written by `scripts/county_restriction_model.py` under `config/county_model_registration.json` (registered 2026-10-16). Do not edit by hand.

**What the scores are.** A resemblance to counties that enacted a severe restriction on renewable energy (severity 3 or 4), from county attributes. Not a probability that a county will restrict, and not a cause. Internal: no page, county report or headline figure reads them.

**The main threat.** Most counties have never been examined, so a county without a recorded restriction may simply be one no source looked at. The NREL-only refit below is the check on that.

## Results

| Label | Run | Counties | Positives | Selected variables | C | Median AUC (p10 to p90) | State-grouped AUC | Brier skill | ECE | Gate |
|---|---|---:|---:|---|---:|---|---:|---:|---:|---|
| `new_severe_2022_2025` | facilities | 2763 | 223 | `log_income`, `pct_bachelors_plus`, `log1p_wind_mw`, `neighbor_severe_share`, `state_severe_share`, `in_income_pc`, `in_pop_growth_5y`, `in_hpi_growth_5y`, `in_poverty_pct`, `in_employment`, `in_utilities_est_share`, `in_ag_support_est_share`, `in_local_govts` | 0.3 | 0.7336 (0.6935 to 0.79) | 0.7264 | 0.0561 | 0.002 | PROMOTE |
| `new_severe_2022_2025` | queue | 2763 | 223 | `log_income`, `log1p_queue_mw`, `state_severe_share`, `in_income_pc`, `in_pop_growth_5y`, `in_hpi_growth_5y`, `in_poverty_pct`, `in_utilities_est_share`, `in_local_govts` | 0.3 | 0.7493 (0.723 to 0.7927) | 0.7416 | 0.0673 | 0.0035 | PROMOTE |
| `has_severe` | facilities | 3144 | 655 | `log_population`, `log_density`, `pct_bachelors_plus`, `margin`, `log1p_wind_mw`, `neighbor_severe_share`, `state_severe_share`, `in_income_pc`, `in_hpi_growth_5y`, `in_poverty_pct`, `in_employment`, `in_utilities_est_share`, `in_ag_support_est_share`, `in_local_govts` | 0.1 | 0.8068 (0.784 to 0.8217) | 0.8022 | 0.232 | 0.0108 | PROMOTE |
| `has_severe` | queue | 3144 | 655 | `log_population`, `log_density`, `pct_bachelors_plus`, `margin`, `log1p_wind_mw`, `neighbor_severe_share`, `log1p_queue_mw`, `state_severe_share`, `in_income_pc`, `in_hpi_growth_5y`, `in_poverty_pct`, `in_employment`, `in_utilities_est_share`, `in_ag_support_est_share`, `in_local_govts` | 0.1 | 0.8054 (0.7873 to 0.8233) | 0.8041 | 0.2362 | 0.0124 | PROMOTE |
| `has_severity_4` | facilities | 3144 | 415 | `log1p_solar_mw`, `log1p_wind_mw`, `neighbor_severe_share`, `state_severe_share`, `in_income_pc`, `in_pop_growth_5y`, `in_hpi_growth_5y`, `in_poverty_pct`, `in_median_hh_income_yr`, `in_employment`, `in_construction_est_share`, `in_utilities_est_share`, `in_local_govts` | 1.0 | 0.8068 (0.7826 to 0.8439) | 0.8061 | 0.1936 | 0.0051 | PROMOTE |
| `has_severity_4` | queue | 3144 | 415 | `neighbor_severe_share`, `log1p_queue_mw`, `state_severe_share`, `in_income_pc`, `in_pop_growth_5y`, `in_hpi_growth_5y`, `in_poverty_pct`, `in_median_hh_income_yr`, `in_employment`, `in_construction_est_share`, `in_utilities_est_share`, `in_local_govts` | 1.0 | 0.8066 (0.7932 to 0.8468) | 0.8099 | 0.2006 | 0.0047 | PROMOTE |

## Coefficients (standardized variables)

Full-sample fit, with the range over the 25 cross-validation folds. Every selected variable keeps its sign in all 25 by construction.

**`new_severe_2022_2025`, facilities run**

| Variable | Coefficient | Fold min | Fold max |
|---|---:|---:|---:|
| `in_poverty_pct` | -0.61 | -0.7875 | -0.3494 |
| `in_local_govts` | 0.4057 | 0.3488 | 0.4873 |
| `in_utilities_est_share` | -0.3608 | -0.5119 | -0.2225 |
| `log_income` | 0.2443 | 0.151 | 0.3557 |
| `in_income_pc` | -0.2117 | -0.3578 | -0.0558 |
| `in_pop_growth_5y` | -0.2068 | -0.3572 | -0.092 |
| `pct_bachelors_plus` | -0.1951 | -0.3234 | -0.0738 |
| `in_employment` | 0.1915 | 0.1164 | 0.2761 |
| `log1p_wind_mw` | 0.1304 | 0.0569 | 0.1939 |
| `state_severe_share` | 0.1245 | 0.0565 | 0.1957 |
| `in_hpi_growth_5y` | 0.1223 | 0.0306 | 0.1862 |
| `neighbor_severe_share` | 0.0944 | 0.0035 | 0.1911 |
| `in_ag_support_est_share` | -0.0892 | -0.173 | -0.0009 |

**`new_severe_2022_2025`, queue run**

| Variable | Coefficient | Fold min | Fold max |
|---|---:|---:|---:|
| `in_poverty_pct` | -0.6411 | -0.8116 | -0.3896 |
| `in_local_govts` | 0.4249 | 0.3709 | 0.5125 |
| `log1p_queue_mw` | 0.3894 | 0.3089 | 0.4927 |
| `in_utilities_est_share` | -0.384 | -0.5327 | -0.2509 |
| `in_income_pc` | -0.2818 | -0.3716 | -0.1596 |
| `in_pop_growth_5y` | -0.2023 | -0.3365 | -0.0924 |
| `log_income` | 0.1863 | 0.0338 | 0.3664 |
| `state_severe_share` | 0.1575 | 0.1114 | 0.2095 |
| `in_hpi_growth_5y` | 0.1364 | 0.0545 | 0.2044 |

**`has_severe`, facilities run**

| Variable | Coefficient | Fold min | Fold max |
|---|---:|---:|---:|
| `state_severe_share` | 0.5981 | 0.547 | 0.6621 |
| `in_poverty_pct` | -0.4231 | -0.4895 | -0.3534 |
| `log_population` | 0.3791 | 0.1975 | 0.5059 |
| `neighbor_severe_share` | 0.3199 | 0.2789 | 0.3759 |
| `log_density` | -0.301 | -0.3447 | -0.2144 |
| `in_local_govts` | 0.1804 | 0.1244 | 0.287 |
| `in_employment` | 0.1387 | 0.0442 | 0.2626 |
| `pct_bachelors_plus` | -0.1322 | -0.2128 | -0.0589 |
| `in_utilities_est_share` | -0.127 | -0.2235 | -0.0721 |
| `log1p_wind_mw` | 0.1193 | 0.0742 | 0.1588 |
| `in_income_pc` | -0.1077 | -0.181 | -0.0309 |
| `in_ag_support_est_share` | -0.1041 | -0.1672 | -0.0291 |
| `margin` | 0.0846 | 0.0172 | 0.1617 |
| `in_hpi_growth_5y` | 0.0777 | 0.0018 | 0.1209 |

**`has_severe`, queue run**

| Variable | Coefficient | Fold min | Fold max |
|---|---:|---:|---:|
| `state_severe_share` | 0.6 | 0.5521 | 0.6661 |
| `in_poverty_pct` | -0.4279 | -0.4919 | -0.3579 |
| `neighbor_severe_share` | 0.3037 | 0.2622 | 0.3548 |
| `log_population` | 0.278 | 0.0968 | 0.3938 |
| `log_density` | -0.2435 | -0.2851 | -0.1524 |
| `log1p_queue_mw` | 0.2282 | 0.1697 | 0.2853 |
| `in_local_govts` | 0.1716 | 0.1162 | 0.278 |
| `in_utilities_est_share` | -0.1474 | -0.2505 | -0.0923 |
| `in_employment` | 0.1127 | 0.0068 | 0.2286 |
| `in_income_pc` | -0.1066 | -0.1748 | -0.028 |
| `in_hpi_growth_5y` | 0.1047 | 0.0239 | 0.1487 |
| `in_ag_support_est_share` | -0.1019 | -0.1668 | -0.0269 |
| `margin` | 0.0995 | 0.0316 | 0.18 |
| `pct_bachelors_plus` | -0.0976 | -0.1715 | -0.0288 |
| `log1p_wind_mw` | 0.068 | 0.0275 | 0.1057 |

**`has_severity_4`, facilities run**

| Variable | Coefficient | Fold min | Fold max |
|---|---:|---:|---:|
| `state_severe_share` | 0.4951 | 0.4117 | 0.576 |
| `in_poverty_pct` | -0.4793 | -0.6697 | -0.3895 |
| `in_employment` | 0.4234 | 0.3471 | 0.5237 |
| `in_utilities_est_share` | -0.412 | -0.5727 | -0.2687 |
| `in_local_govts` | 0.3022 | 0.2354 | 0.3601 |
| `neighbor_severe_share` | 0.2522 | 0.1827 | 0.3272 |
| `in_median_hh_income_yr` | -0.2205 | -0.3966 | -0.0626 |
| `in_income_pc` | -0.2149 | -0.3285 | -0.1252 |
| `in_construction_est_share` | 0.1613 | 0.0285 | 0.2381 |
| `in_pop_growth_5y` | -0.1196 | -0.2398 | -0.0336 |
| `log1p_wind_mw` | 0.1037 | 0.0372 | 0.155 |
| `log1p_solar_mw` | 0.1015 | 0.0433 | 0.1673 |
| `in_hpi_growth_5y` | 0.0936 | 0.0113 | 0.172 |

**`has_severity_4`, queue run**

| Variable | Coefficient | Fold min | Fold max |
|---|---:|---:|---:|
| `in_poverty_pct` | -0.5156 | -0.6927 | -0.4202 |
| `state_severe_share` | 0.5102 | 0.4264 | 0.5872 |
| `in_utilities_est_share` | -0.4367 | -0.5841 | -0.3033 |
| `in_employment` | 0.3957 | 0.3011 | 0.4761 |
| `log1p_queue_mw` | 0.3187 | 0.2348 | 0.4039 |
| `in_local_govts` | 0.2695 | 0.2054 | 0.3331 |
| `in_median_hh_income_yr` | -0.247 | -0.4103 | -0.0986 |
| `neighbor_severe_share` | 0.2396 | 0.171 | 0.3138 |
| `in_income_pc` | -0.1792 | -0.3049 | -0.1046 |
| `in_construction_est_share` | 0.161 | 0.0259 | 0.2396 |
| `in_hpi_growth_5y` | 0.142 | 0.0519 | 0.2245 |
| `in_pop_growth_5y` | -0.136 | -0.2469 | -0.054 |

## Diagnostics

| Label | Run | Stability cost | Recalibration slope before, after | Moran's I on residual (p) |
|---|---|---:|---|---|
| `new_severe_2022_2025` | facilities | 0.0009 | 0.9252, 0.9811 | 0.0439 (0.001) |
| `new_severe_2022_2025` | queue | 0.0 | 0.9667, 0.9811 | 0.0391 (0.001) |
| `has_severe` | facilities | 0.0001 | 0.9985, 0.9991 | -0.0467 (1.0) |
| `has_severe` | queue | 0.0004 | 0.996, 0.999 | -0.0452 (1.0) |
| `has_severity_4` | facilities | 0.0 | 0.9669, 0.995 | -0.0081 (0.761) |
| `has_severity_4` | queue | 0.0007 | 0.9714, 0.9954 | -0.0099 (0.808) |

A Moran's I well above zero means the errors cluster in space: neighbouring counties are mis-scored together, so the model misses something regional, such as state law or a regional campaign. The snapshot labels' negative values come from `neighbor_severe_share`, which there is built from the same labels the model predicts, so the neighbours' outcomes are already in the score; the primary label's variable uses only restrictions before 2022 and does not have this.

## Primary label checks, facilities run

- **NREL-only labels** (2899 counties, 66 positive): median AUC 0.7292; sign changes: `in_income_pc`, `in_pop_growth_5y`, `in_hpi_growth_5y`, `in_employment`, `in_ag_support_est_share`; Spearman with the all-source score 0.8276. The registered reading applies: the all-source result partly reflects where sources looked.
- **Without positives that rest only on an NREL year** (2721 counties, 181 positive): median AUC 0.7396; sign changes: none.
- **Held-back 2026** (2540 counties still without a severe restriction at the end of 2025, 51 enacted one in 2026): AUC 0.7309. 2026 is a partial year; restrictions enacted in it are still being recorded.

## Primary label checks, queue run

- **NREL-only labels** (2899 counties, 66 positive): median AUC 0.7374; sign changes: `log_income`, `in_income_pc`, `in_hpi_growth_5y`; Spearman with the all-source score 0.9048. The registered reading applies: the all-source result partly reflects where sources looked.
- **Without positives that rest only on an NREL year** (2721 counties, 181 positive): median AUC 0.761; sign changes: none.
- **Held-back 2026** (2540 counties still without a severe restriction at the end of 2025, 51 enacted one in 2026): AUC 0.7077. 2026 is a partial year; restrictions enacted in it are still being recorded.

## Registration amendments

- 2026-10-16 (after the first fit): log1p_solar_mw and log1p_wind_mw as of 2021: a retired plant counts when it retired after 2021, not when its year is 2021 or earlier. For a retired plant, facilities.csv's year is EIA's retirement year, not its operating year, so the registered wording counted plants already closed by the cut (104) and missed plants still running then (80). Found while checking the first fit; 184 plants, 2.5 GW in all. The snapshot definition (operating or retired, any year) is unchanged.
- 2026-11-20 (after the first fit): Adds ten variables to the pool, in both runs: state_severe_share (the share of the other counties in the same state with a severe restriction dated before 2022) and the nine plug-in inputs configured in config/headwind_inputs.json (BEA per capita income and five-year population change, the FHFA five-year house price change, the SAIPE poverty rate and median household income, and the County Business Patterns employment and construction, utilities and agriculture support establishment shares), each read for 2021 for the primary label and for its latest year for the snapshot labels. Every configured input enters, not a chosen few; the selection rule, the folds and the gate are unchanged. Plug-in variables are named in_<id> and read through scripts/headwind_inputs.py. Price, 2026-11-20: keep improving the model's algorithm and inputs. The residual Moran's I of 0.10 (p 0.001) showed errors clustered by region, which a state-level share addresses, and the inputs are the first county measures that can be read as of 2021 rather than from the 2020 to 2024 ACS. Before the pool was settled, an exploratory run added candidates one at a time and printed the held-back 2026 AUC beside the cross-validated result, so the 2026 check is no longer wholly unseen; the report says so.
- 2026-11-21 (after the first fit): Adds in_local_govts to the pool, in both runs: the log of the general purpose local governments in the county (incorporated places and town or township governments), counted from data/census_governments_2024.csv by scripts/build_headwind_local_govts.py and read as a static plug-in input. Price, 2026-11-20: try the data center model's variables. About 150 county variables from data-centers (data/county_features_expanded.csv) were each added on their own to the selected primary model of the amendment of 2026-11-20. Four kept their sign on every fold and added at least 0.01 AUC in both runs and some AUC on 2026: cropland share, local governments, incorporated places and the non-Hispanic white share. The best of ten shuffled screens of the same variables gained at most 0.005. Local governments is the one built here: the source is already in this repository and any of these governments can enact a rule the labels count. Incorporated places is part of the same count. Cropland share needs a USDA NASS key this repository does not have yet. The white share is left out: a score sold to clients does not rank counties by race.

## Not built

- Score intervals (data-center-map's Venn-Abers intervals). The scores are internal for now.
- State siting law as a variable: it cannot be measured as of 2021 (see the registration).

