# Time to decision: survival model (internal)

Registration: `config/survival_registration.json` (2026-12-09). Script: `scripts/survival_model.py`. The design is data-centers' `survival_model.py`.

Frame: 55 contested projects with an announcement date. 50 reached a confirmed decision (19 blocked, 31 advanced). 5 are censored: still pending or not confirmed, counted from the announcement to their last known activity.

Left out: 459 with no announcement date, 3 decided with no usable decision date, and 62 with no activity after the announcement.

## How long a decision takes

Median time from announcement to a confirmed decision (Kaplan-Meier): 2450 days (about 80 months). The 90% interval of the median runs from 2165 days (about 71 months) to 2830 days (about 93 months). Without the censored projects the median would be 2375 days (about 78 months), which leaves out every project still waiting.

Among confirmed decisions only: median 2175 days (about 71 months) for blocked projects and 2528 days (about 83 months) for advanced ones. Log-rank chi-square 0.09, p = 0.7645.

## Cox model

Hazard ratios per standard deviation of each input, with 90% intervals. Above 1 means a quicker confirmed decision, in either direction.

| Input | Hazard ratio | 90% interval |
|---|---:|---|
| tech_wind | 0.83 | 0.632 to 1.091 |
| tech_storage | 1.151 | 0.844 to 1.57 |
| log_queue_capacity_mw | 0.962 | 0.763 to 1.212 |
| log_pop_density | 0.892 | 0.67 to 1.187 |

Cross-validated concordance: 0.527 (0.5 is chance).

## Reading

A hazard ratio above 1 means projects with that input reached a confirmed decision sooner, in either direction. It describes an association in this record, never a cause, and says nothing about whether a project was blocked.

The frame is small, and the record of decisions grows as the daily routine reads documents. A month date carries up to 30 days of error.
