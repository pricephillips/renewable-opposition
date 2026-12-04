# Queued Up matches

Written by `scripts/queue_matches.py`. Do not edit by hand.

- Contested projects: 579, of which 562 are solar, wind or storage.
- Queue requests: 31008, of which 9941 carry a project name and can be matched.
- Strong matches: 117 projects (151 requests).
- Possible matches only: 25 projects.
- No match: 420 solar, wind or storage projects.
- Conflicts with the published outcome (strong matches only): 6.
- Agreed readings in data/review/queue_match_resolutions.csv: 3 (2 the same project); waiting for a reading: 29.

| Outcome | Strong matches | With a request date | With a withdrawal date | With an operation date |
|---|---:|---:|---:|---:|
| advanced_confirmed | 34 | 34 | 6 | 12 |
| advanced_unverified | 8 | 8 | 2 | 3 |
| blocked_confirmed | 19 | 19 | 15 | 0 |
| blocked_unverified | 23 | 23 | 10 | 0 |
| pending | 33 | 33 | 2 | 1 |

A match never changes an outcome; a conflict is a prompt to review the project, not a correction.
