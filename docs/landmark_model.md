# Landmark model

`scripts/landmark_model.py` is an early warning for pending projects. It asks one question: given a project still undecided some number of days after it was announced, how often were projects like it blocked? It is the renewables counterpart of `landmark_model.py` in pricephillips/data-centers. Price asked on 2026-12-08 for the renewables model to be built out with the data center one as the template. The code is this repository's own. The design is carried over unchanged and fixed in `config/landmark_registration.json`, which was committed before any fit.

## How it works

Each project gets two dates. Neither is ever inferred.

- **Announcement date:** the earliest request date of the project's agreed interconnection requests. These are its strong matches in the LBNL Queued Up queue.
- **Decision date:** the published `resolution_date`, at day precision. It is the date of the event that the resolution's read document records.

For each window W (30, 60, 90, 120 and 180 days), the frame holds only decided projects that were still undecided W days after announcement. The model's inputs are what was known by then: the technology, the queue capacity, three county traits, and the dated group activity and organizing actions on record by the end of the window. Nothing that records the outcome is an input.

A window is fit only when its frame has at least 40 projects and 12 in each arm, the data center floors. Among the feasible windows, the registered rule picks one. The calibration gate then decides whether its result may be described. Nothing is promoted automatically, nothing reaches a page or a client, and nothing is multiplied into a cost.

## Where it stands (2026-12-08)

No window is feasible yet. Only 19 decided projects (12 blocked, 7 advanced) have both dates, while the floors need 40 projects and 12 in each arm. The build lists what is missing:

- `data/review/decision_date_worklist.csv`: 34 decided projects with an announcement date but no day-precision decision date (7 blocked, 27 advanced). Reading these decision dates from documents would bring the frame to 53 projects, 14 blocked and 34 advanced. That passes the floors.
- `data/review/announce_date_worklist.csv`: 77 decided projects with a decision date but no dated interconnection request.

The monthly model workflow (`model-inputs.yml`) recounts the frame. The model is fit the first time a window passes the floors.
