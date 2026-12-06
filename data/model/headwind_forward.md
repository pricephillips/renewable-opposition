# Headwind forward backtests (model program, stage two)

Built by `scripts/headwind_forward.py`. Internal. Each challenger is fit only on years before the test year and scored on that year's first severe restrictions (severity 3 or 4). These are backtests: they choose the method, and only the frozen vintages (`data/model/model_scorecard.md`) open a stage.

Gate: Brier skill 0.05 or more on at least 3 of 4 test years, and a median AUC no more than 0.0 below window_annualized (0.74).

The ceiling column is the Brier skill a perfectly calibrated version of the same ranking would reach on that year (isotonic regression fit on the test year itself). It is a diagnostic of what the ranking allows, not a result.

| Challenger | Test year | Counties | Events | AUC | Brier skill | Ceiling | ECE | Mean chance |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| window_annualized | 2022 | 2763 | 64 | 0.7694 | 0.0081 | 0.0351 | 0.0138 | 0.0098 |
| window_annualized | 2023 | 2699 | 60 | 0.7249 | -0.0134 | 0.0221 | 0.0065 | 0.0189 |
| window_annualized | 2024 | 2639 | 52 | 0.7381 | -0.0269 | 0.0272 | 0.0087 | 0.0284 |
| window_annualized | 2025 | 2587 | 47 | 0.742 | -0.0828 | 0.0209 | 0.0185 | 0.0366 |
| yearly | 2022 | 2763 | 64 | 0.7723 | 0.0087 | 0.038 | 0.014 | 0.0097 |
| yearly | 2023 | 2699 | 60 | 0.7224 | -0.0212 | 0.0229 | 0.0047 | 0.0216 |
| yearly | 2024 | 2639 | 52 | 0.7263 | -0.0202 | 0.0247 | 0.0066 | 0.0263 |
| yearly | 2025 | 2587 | 47 | 0.741 | -0.0202 | 0.024 | 0.0074 | 0.0256 |
| yearly_recal | 2022 | 2763 | 64 | 0.7723 | 0.0178 | 0.038 | 0.0084 | 0.0152 |
| yearly_recal | 2023 | 2699 | 60 | 0.7224 | -0.082 | 0.0229 | 0.0223 | 0.0445 |
| yearly_recal | 2024 | 2639 | 52 | 0.7263 | 0.0119 | 0.0247 | 0.0058 | 0.0255 |
| yearly_recal | 2025 | 2587 | 47 | 0.741 | 0.0117 | 0.024 | 0.0012 | 0.0194 |
| yearly_level | 2022 | 2763 | 64 | 0.7723 | 0.0124 | 0.038 | 0.0116 | 0.0122 |
| yearly_level | 2023 | 2699 | 60 | 0.7224 | -0.0252 | 0.0229 | 0.0041 | 0.0232 |
| yearly_level | 2024 | 2639 | 52 | 0.7263 | -0.0081 | 0.0247 | 0.0025 | 0.0222 |
| yearly_level | 2025 | 2587 | 47 | 0.741 | -0.0037 | 0.024 | 0.0015 | 0.0197 |
| yearly_recent | 2022 | 2763 | 64 | 0.7737 | 0.0106 | 0.0402 | 0.0134 | 0.0102 |
| yearly_recent | 2023 | 2699 | 60 | 0.7205 | -0.0176 | 0.0222 | 0.0039 | 0.0261 |
| yearly_recent | 2024 | 2639 | 52 | 0.7275 | 0.0051 | 0.0288 | 0.0074 | 0.0271 |
| yearly_recent | 2025 | 2587 | 47 | 0.7394 | 0.0011 | 0.0197 | 0.005 | 0.0232 |
| yearly_sparse | 2022 | 2763 | 64 | 0.7775 | 0.0098 | 0.039 | 0.0135 | 0.01 |
| yearly_sparse | 2023 | 2699 | 60 | 0.7277 | -0.0113 | 0.0227 | 0.0053 | 0.0193 |
| yearly_sparse | 2024 | 2639 | 52 | 0.7291 | -0.0012 | 0.0273 | 0.0019 | 0.0216 |
| yearly_sparse | 2025 | 2587 | 47 | 0.7269 | -0.0001 | 0.0157 | 0.0015 | 0.0196 |

| Challenger | Years at target | Median AUC | Median Brier skill | Passes |
|---|---:|---:|---:|---|
| window_annualized | 0 | 0.74 | -0.0202 | no |
| yearly | 0 | 0.7336 | -0.0202 | no |
| yearly_recal | 0 | 0.7336 | 0.0118 | no |
| yearly_level | 0 | 0.7336 | -0.0059 | no |
| yearly_recent | 0 | 0.7334 | 0.0031 | no |
| yearly_sparse | 0 | 0.7284 | -0.0006 | no |

Variables yearly_sparse keeps, by test year:

- 2022 (14): log_population, log_density, log_income, log1p_solar_mw, log1p_wind_mw, neighbor_severe_share, log1p_queue_mw, state_severe_share, in_pop_growth_5y, in_poverty_pct, in_employment, in_construction_est_share, in_ag_support_est_share, in_local_govts
- 2023 (14): log_density, pct_bachelors_plus, margin, log1p_wind_mw, neighbor_severe_share, log1p_queue_mw, state_severe_share, in_income_pc, in_pop_growth_5y, in_hpi_growth_5y, in_poverty_pct, in_employment, in_construction_est_share, in_local_govts
- 2024 (6): neighbor_severe_share, log1p_queue_mw, state_severe_share, in_hpi_growth_5y, in_median_hh_income_yr, in_local_govts
- 2025 (2): log1p_queue_mw, state_severe_share

Chosen: none; the current forward score stays.
