# Headwind promotion rule (model program, stage three)

Built by `scripts/headwind_promotion.py`. Internal. Each candidate is added to the registered pool and fit, like the pool alone, on county-years before each test year, then scored on that year's first severe restrictions (severity 3 or 4). A candidate is promoted only when all four checks hold:

- Gain: AUC at least 0.01 above the pool alone on at least 3 of 4 test years.
- Calibration: the 12-month chance meets the pilot stage's ECE target on at least as many test years as the pool alone.
- Controls: the median AUC gain beats the best of 10 controls, each with the candidate's values shuffled across counties within every year.
- Signs: the candidate's coefficient keeps one sign in every test year, and no pool variable that kept its sign loses it.

A pass changes nothing by itself: the monthly job opens an issue, and the registration amendment comes in a pull request.

| Candidate | Years with gain | Median AUC gain | Best control gain | Years calibrated (pool, with candidate) | Sign stable | Pool signs lost | Promote |
|---|---:|---:|---:|---|---|---|---|
| in_cropland_share | 1 | 0.007 | 0.0014 | 4, 4 | yes | in_ag_support_est_share | no |
| in_land_value_acre | 0 | 0.0003 | 0.0012 | 4, 4 | no | none | no |

## The pool's coefficients by test year

Standardized coefficients of the pool alone, one fit per test year. A variable whose sign changes between years is listed as unstable; the rule only asks that a candidate does not make a stable one unstable.

| Variable | 2022 | 2023 | 2024 | 2025 | Stable |
|---|---:|---:|---:|---:|---|
| log_population | 0.1225 | 0.1299 | 0.0831 | 0.0811 | yes |
| log_density | 0.106 | 0.1275 | 0.1399 | 0.1103 | yes |
| log_income | -0.1577 | -0.247 | -0.2726 | -0.1772 | yes |
| pct_bachelors_plus | 0.041 | -0.0894 | -0.0787 | -0.0546 | no |
| margin | -0.0385 | -0.1309 | -0.1006 | -0.0874 | yes |
| log1p_solar_mw | 0.0049 | -0.0431 | 0.0124 | -0.005 | no |
| log1p_wind_mw | -0.1466 | -0.1131 | -0.008 | -0.0096 | yes |
| neighbor_severe_share | 0.1775 | 0.1703 | 0.1544 | 0.1063 | yes |
| log1p_queue_mw | 0.4823 | 0.4929 | 0.4274 | 0.4261 | yes |
| state_severe_share | 0.1901 | 0.2201 | 0.2055 | 0.2344 | yes |
| in_income_pc | -0.0064 | 0.1591 | 0.0674 | -0.0097 | no |
| in_pop_growth_5y | -0.1885 | -0.092 | -0.1487 | -0.1906 | yes |
| in_hpi_growth_5y | 0.0322 | 0.1191 | 0.1558 | 0.1768 | yes |
| in_poverty_pct | -0.2616 | -0.2608 | -0.2876 | -0.3622 | yes |
| in_median_hh_income_yr | -0.0714 | 0.0612 | 0.1813 | 0.1878 | no |
| in_employment | 0.1531 | 0.1426 | 0.1341 | 0.1043 | yes |
| in_construction_est_share | 0.2322 | 0.1683 | 0.2094 | 0.1672 | yes |
| in_utilities_est_share | -0.0219 | -0.0702 | -0.1177 | -0.2031 | yes |
| in_ag_support_est_share | -0.0721 | -0.0222 | -0.0041 | -0.0405 | yes |
| in_local_govts | 0.2596 | 0.2941 | 0.2938 | 0.2726 | yes |

Promoted: none.
