# Landmark model (internal)

An early warning for pending projects: given a project still undecided W days after it was announced, how often were projects like it blocked. Registration: `config/landmark_registration.json` (registered 2026-12-08), carried over from data-centers' landmark model.

## Frame counts by window

| Window (days) | Projects | Blocked | Not blocked | Feasible |
|---|---|---|---|---|
| 30 | 19 | 12 | 7 | no |
| 60 | 19 | 12 | 7 | no |
| 90 | 19 | 12 | 7 | no |
| 120 | 19 | 12 | 7 | no |
| 180 | 19 | 12 | 7 | no |

A window is feasible with at least 40 projects and 12 in each arm.

No window is feasible, so no model is fit. The frame grows as decision dates are read:

- `data/review/decision_date_worklist.csv`: 34 decided project(s) with an announcement date but no day-precision decision date (7 blocked).
- `data/review/announce_date_worklist.csv`: 77 decided project(s) with a decision date but no dated interconnection request.

Nothing here is a forecast for a named project, says anything about cause, reaches a page or a client, or is multiplied into a cost.
