# Headwind promotion rule (model program, stage three)

Built by `scripts/headwind_promotion.py`. Internal. Each candidate is added to the registered pool and fit, like the pool alone, on county-years before each test year, then scored on that year's first severe restrictions (severity 3 or 4). A candidate is promoted only when all four checks hold:

- Gain: AUC at least 0.01 above the pool alone on at least 3 of 4 test years.
- Calibration: the 12-month chance meets the pilot stage's ECE target on at least as many test years as the pool alone.
- Controls: the median AUC gain beats the best of 10 controls, each with the candidate's values shuffled across counties within every year.
- Signs: the candidate's coefficient keeps one sign in every test year, and no pool variable that kept its sign loses it.

A pass changes nothing by itself: the monthly job opens an issue, and the registration amendment comes in a pull request.

| Candidate | Years with gain | Median AUC gain | Best control gain | Years calibrated (pool, with candidate) | Sign stable | Pool signs lost | Promote |
|---|---:|---:|---:|---|---|---|---|
| in_cropland_share | 0 | 0.0074 | 0.0008 | 4, 4 | yes | none | no |
| in_land_value_acre | 0 | -0.0009 | 0.0012 | 4, 4 | no | none | no |
| in_opp_conflicts | 0 | 0.0042 | 0.0059 | 4, 4 | yes | none | no |
| in_opp_strong_tactics | 0 | 0.0009 | 0.0011 | 4, 4 | yes | none | no |
| in_opp_groups_same_county | 0 | -0.0006 | 0.0014 | 4, 4 | no | none | no |
| in_opp_groups_next_door | 0 | -0.0004 | 0.0012 | 4, 4 | yes | none | no |

## The pool's coefficients by test year

Standardized coefficients of the pool alone, one fit per test year. A variable whose sign changes between years is listed as unstable; the rule only asks that a candidate does not make a stable one unstable.

| Variable | 2022 | 2023 | 2024 | 2025 | Stable |
|---|---:|---:|---:|---:|---|
| log_population | 0.1295 | 0.1323 | 0.0856 | 0.078 | yes |
| log_density | 0.13 | 0.1647 | 0.168 | 0.1262 | yes |
| log_income | -0.2145 | -0.2556 | -0.2939 | -0.2018 | yes |
| pct_bachelors_plus | 0.0569 | -0.0824 | -0.0668 | -0.0597 | no |
| margin | -0.0418 | -0.1342 | -0.1032 | -0.0658 | yes |
| log1p_solar_mw | 0.0197 | -0.044 | 0.0079 | 0.018 | no |
| log1p_wind_mw | -0.1375 | -0.1079 | -0.0089 | -0.01 | yes |
| neighbor_severe_share | 0.1755 | 0.1787 | 0.1622 | 0.1128 | yes |
| log1p_queue_mw | 0.4813 | 0.4835 | 0.4232 | 0.4214 | yes |
| state_severe_share | 0.1893 | 0.2158 | 0.2001 | 0.228 | yes |
| in_income_pc | 0.0013 | 0.1882 | 0.0862 | -0.0132 | no |
| in_pop_growth_5y | -0.1818 | -0.1022 | -0.1625 | -0.1941 | yes |
| in_hpi_growth_5y | 0.0266 | 0.1022 | 0.1463 | 0.1591 | yes |
| in_poverty_pct | -0.3325 | -0.2725 | -0.3089 | -0.4057 | yes |
| in_median_hh_income_yr | -0.1076 | 0.0388 | 0.1703 | 0.1768 | no |
| in_employment | 0.135 | 0.1226 | 0.1167 | 0.0853 | yes |
| in_construction_est_share | 0.2303 | 0.1799 | 0.2197 | 0.1719 | yes |
| in_utilities_est_share | -0.0074 | -0.0574 | -0.1072 | -0.2039 | yes |
| in_ag_support_est_share | -0.0748 | -0.0121 | 0.004 | -0.0375 | no |
| in_local_govts | 0.2645 | 0.3087 | 0.3077 | 0.2587 | yes |

Promoted: none.
