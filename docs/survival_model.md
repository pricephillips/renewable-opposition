# Time to decision: the survival model

This page explains `scripts/survival_model.py`. The script measures how long contested solar, wind and storage projects take to go from announcement to a confirmed final decision. It serves Build-Out goal R3 (decision dates and a project universe). The design comes from data-centers' `survival_model.py`. It was fixed in `config/survival_registration.json` on December 9, 2026, before the first fit. The results are internal (`data/model/survival_report.md`).

## How it works

The announcement is the earliest request date of the project's agreed interconnection requests. This is the same anchor that the landmark model uses. The decision is the published resolution date. A month date is floored to the 1st of the month. A year-only date is too coarse, so that project is left out of the time axis. Neither date is ever inferred.

An event is a confirmed decision (`blocked_confirmed` or `advanced_confirmed`). Every other project with an announcement date is censored: it counts as "no decision for at least this long", from the announcement to its last known activity. So a project still waiting adds information instead of being dropped.

The script reports three things. The first is the Kaplan-Meier curve of time to a confirmed decision, with its median and a 90% interval. The second compares blocked and advanced projects among confirmed decisions, with a log-rank test. The third is a Cox model with a strong ridge penalty on four inputs (wind, storage, requested capacity and population density). The Cox model is fit only when the frame holds at least 25 events.

## First fit (December 9, 2026)

The frame held 55 projects: 50 confirmed decisions (19 blocked, 31 advanced) and 5 censored. The median time from the first interconnection request to a confirmed decision was 2,450 days (about 80 months). Blocked and advanced projects took about as long (log-rank p = 0.76). No Cox input had a 90% interval that excluded 1, and the cross-validated concordance was 0.527, close to chance.

The anchor is the first interconnection request, which can come years before the local fight. So the time measured is the whole span from the grid request to the local decision, not the length of the dispute. Of the 579 projects, 459 have no agreed interconnection request, so they have no announcement date. Another 62 have no dated activity after their announcement. The frame grows as the daily routine reads decision dates (`data/review/decision_date_worklist.csv`) and as the queue matcher agrees more matches.

## What the numbers do not say

A hazard ratio above 1 means that projects with that input reached a confirmed decision sooner, in either direction. It describes an association in this record. It never describes a cause, and it says nothing about whether a project was blocked. Nothing here reaches a page or a client, and nothing is multiplied into a cost.
