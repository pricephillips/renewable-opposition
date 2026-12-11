# renewable-opposition

Research-grade ingestion, normalization, and dashboard pipeline for local opposition to renewable energy projects in the United States.

Inspired by the Columbia Sabin Center's work:
- *Opposition to Renewable Energy Facilities in the United States* (the data is built on the September 2026 edition, the 6th, with data through December 31, 2025)
- *Local laws and lawsuits targeting renewables becoming more prevalent*

---

## Provenance-first philosophy

Every record is traceable to a specific source: an ordinance, court docket, meeting minutes, news article or curated dataset. No record exists without a `source_url`, and `build_seed_outputs.py` refuses to build if one is missing. Each distinct source document gets a `source_id` (a hash of its normalized URL) and one row in `data/processed/sources.csv`, however many records cite it.

---

## Core entities

The ontology explicitly separates three types of opposition:

| Entity | What it captures |
|---|---|
| **Restrictions** | Local/state laws that materially constrain renewable deployment (moratoria, bans, setbacks, zoning amendments) |
| **Contested projects** | Project-level opposition events (hearings, permit denials, campaigns, cancellations) |
| **Cases** | Litigation and formal administrative proceedings |
| **Siting standards** | Every feature of a local wind or solar siting ordinance in NREL's 2025 databases (setbacks, height, noise, shadow flicker, lot size, prohibitions and the rest), one row per jurisdiction, technology and feature |
| **State policies** | State siting law, one row per state and policy: who decides and above what size, state preemption, local opt-out powers, state setback standards, state moratoria |

### Severity scale (1–4)
- **1** – Mild procedural friction
- **2** – Material burden, not obviously project-blocking
- **3** – Likely de facto ban (e.g., extreme setbacks, height limits)
- **4** – Explicit moratorium or outright ban

For map layers and headline stats, default to severity ≥ 3.

### Restrictions: how severity is assigned

- **Moratorium Nation** rows: an active or extended moratorium scores 4, a pending one 2.
- **Sabin** rows: a ban scores 4, and so does an in-force moratorium or an entry the 2026 edition labels "Ban / Moratorium" without saying which (`restriction_type` `ban_or_moratorium`). These score 3: a wind setback of at least half a mile or 5× turbine height, any wind height limit, a wind noise limit of 35 dBA or less, and a solar or storage setback of at least 1,000 ft. A distance required between two facilities, such as two sites or two turbines, is spacing and does not count as a setback. Every other restricting mechanism scores 2, and a pending instrument is capped at 2. Each row's `severity_basis` column names the rule that set its score.

- **NREL** rows: the same rules (`restriction_severity`) run on the jurisdiction's combined ordinance features; see "NREL siting ordinance databases" below.

`scripts/build_sabin_seeds.py` documents every rule, and every row it holds back goes to `data/review/sabin_restrictions_review.csv` with the reason.

### Contested projects: outcome and severity

`contested_projects` rows carry an `outcome` from the outcome ladder shared with `data-center-map`: `blocked_confirmed` / `blocked_unverified`, `restricted_conditional`, `advanced_confirmed` / `advanced_unverified`, `pending`, plus `needs_review` when the source status can't be mapped. A status label from the source is never enough for `*_confirmed`; that takes independent evidence, which today means a seeded court case, linked to the same record, that was decided the same way. `finality_evidence` records which applies: `court_ruling: <case>`, `outcome_label_only` or `none`. Their `severity_score` measures how hard opposition hit the project:

- **4** – Project blocked (cancelled or permit denied)
- **3** – Litigation filed, project not (yet) blocked
- **2** – Resident or organized opposition, no litigation, not yet approved
- **1** – Project advanced despite opposition, no litigation

`scripts/build_sabin_seeds.py` documents the exact status → outcome mapping.

Each contested project is also matched to the federal plant inventories (see "Federal plant inventories" below). A strong match publishes what the inventory records for the plant (`facility_status`: operating, under construction, planned, cancelled or retired) beside the outcome, and flags a contradiction in `facility_conflict`. It never changes the outcome.

### Cases: status and verification

Each case row links to the project (or restriction) it concerns through `source_record_id`. One case can therefore appear twice if it concerns two records. `case_status` uses one of:

- `pending`
- `dismissed`
- `ruled_for_developer`
- `ruled_for_opposition`, meaning the ruling favored the project's opponents
- `settled`
- `withdrawn`

`severity_score` defaults to 3, the contested-projects score for "litigation filed".

A case goes into `cases_seed.csv` only once a court record names the case and its court: an opinion, a docket, or a court's own page, found on CourtListener, Justia, govinfo, a court website or an equivalent case-law host. Promotion is automatic as soon as the candidate row has `case_name`, `court`, `court_level` and that record's URL in `case_source_url` (see Reviewing candidates). The row's `reviewer_notes` say how it was found. Partial finds stay in `data/review/cases_candidates.csv` as `review_status=lead`, with what is known so far.

## Counting and verification

**Count instruments, not rows.** A seed row is one technology of one
instrument, so a moratorium on solar, wind and battery storage is three rows.
Every processed row carries an `instrument_id` (`scripts/classify.py`; a promoted
queue row's technology rows share `queue:<queue_id>`), and the
numbers to quote are in `data/processed/headline_metrics.md` / `.json`, counted
by instrument.

**Scope.** Restrictions carry a `scope`: `renewables_only`, or
`multi_sector_data_centers` when the instrument also covers data centers
(Moratorium Nation's `sectors`, or the record's text). Multi-sector instruments
are published and reported beside the renewables figure, never folded into it.
A record whose text names data centers and no renewable technology
(`data_center_only`) is quarantined by the QC gate for review.

**Evidence level.** Every row carries an `evidence_level`, best first:
`primary_source`, `confirmed`, `court_record`, `compiled_record`,
`compiled_flagged`, `report_citation`. The headline metrics break every count
down by it. `primary_source` and an outcome's `confirmed` both need a source
someone read; see "How the evidence was seen" below.

**The evidence standard.** Anything on the books (an ordinance, resolution, moratorium, zoning amendment or state law) counts as verified only against the instrument itself, or the minutes or official record that adopted it. A news article or a compiled tracker locates it but does not verify it. Opposition activity (groups, petitions, hearings, campaigns, project fights) may rest on a news article. Every published row carries a derived `verification` field (`scripts/classify.py`) that applies it:

- Restrictions: `verified` when `evidence_level` is `primary_source` (the instrument or its minutes were opened or read in an archived copy), `located` when a primary source URL is attached but was seen only as search-index text, and `unverified` otherwise.
- Contested projects: `verified` when the outcome or event is backed by a news article or other document that was opened or archived (a resolution row, or a promoted queue row whose `source_kind` is news or an official record), or by a court ruling; `unverified` when only a compiled report or tracker is behind it.
- Cases: `verified` when a court record is attached.

`headline_metrics` counts `verification` by instrument for each entity, and for restrictions within each scope. It also breaks every count down by source (Sabin 2026, Sabin 2025 records not in the 2026 edition, NREL, Moratorium Nation, review queue), and reports county coverage: how many counties have any published record, how many have a documented negative check, and how many have neither.

**Closing the gaps.** Each build ranks what to check next in
`data/review/outcome_worklist.csv` (unconfirmed project outcomes, blocked and
advanced claims first) and `data/review/restriction_worklist.csv` (instruments
without a primary source, weakest evidence first). Each row names the evidence
that would settle it and a search query to start from. Record what you find in:

- `data/review/outcome_resolutions.csv`: `source_record_id`, the `outcome` the
  evidence supports, and a required `evidence_url` (plus `evidence_date`,
  `evidence_note`, `reviewer`, `access`, `archived_url`). With `access` of
  `opened` or `archived`, the build sets the outcome, marks
  `finality_evidence` as `resolution: <url>` and rescores severity.
- `data/review/restriction_sources.csv`: `instrument_id`, the
  `primary_source_url` (ordinance, resolution, minutes), a `verdict` of
  `confirmed` or `contradicts`, and `access`. A confirmed instrument whose
  source was opened or archived becomes `primary_source`; a contradicted one
  is quarantined.

**How the evidence was seen.** Every row of `restriction_sources.csv`,
`outcome_resolutions.csv`, `place_overrides.csv` and `queue.csv` has an
`access` column:

- `opened`: the page or document itself was read.
- `archived`: an Internet Archive copy was read. Its URL goes in
  `archived_url`.
- `snippet`: only search-index text was seen, for example because the
  session's network blocked the page.

Only `opened` and `archived` evidence upgrades a record. A `snippet` row is
kept and its URL attached, but nothing moves:

- A restriction keeps its evidence level. Its `primary_source_url` is
  published with `primary_source_access` = `snippet`, which pages show as
  "source located, not yet read". A snippet `contradicts` verdict is a QC
  finding, not a quarantine.
- An outcome keeps its `*_unverified` (or other) value and severity, and
  `finality_evidence` reads `lead: <url>`. Each contested project with a
  resolution row also carries `resolution_url` and `resolution_access`.
- A place override still places the record, since placement is low-stakes,
  and carries `placement_access` so a profile can say how the county was
  found.

**Reading sources that block plain fetches.** Many county sites and newspapers answer a script with HTTP 403. Two open-source tools, installed outside the repository and with no usage cap, read most of them: Crawl4AI (a local headless Chromium that returns the page as Markdown; pin `playwright==1.56.0` in a cloud session so it uses the pre-installed browser at `/opt/pw-browsers`) and, for scanned PDFs, `pdftoppm` plus RapidOCR (`rapidocr_onnxruntime`). Neither is a reader service or proxy: the page is fetched directly, and a row read this way is `opened`.

A snippet row stays on the worklists below, with its URL in `located_url`,
until someone opens or archives the source and changes `access`.
A scheduled routine works these lists every morning (`docs/VERIFICATION_ROUTINE.md`): `scripts/verification_batch.py` picks 20 instruments and 5 outcomes not attempted in the last 14 days, one agent reads each source and a second reopens it, and only rows both agree on are written, in one pull request per run. Every attempt is logged in `data/review/verification_log.csv`.
In Claude Code, `/verify-evidence` (`.claude/commands/verify-evidence.md`)
runs this process: it tries to read each snippet row's source, corrects the
row against it, and then works the worklists.

Pushing any of these files rebuilds the published data. A resolution that
names a record that does not exist, has no evidence URL, or has a blank or
unknown `access` (or `archived` with no `archived_url`) stops the build.

**Column coverage.** `scripts/coverage_delta.py` fails the build when a
well-filled column loses more than 20 percent of its values against the
previous commit, which is what an upstream format change looks like. A
deliberate drop is declared in `config/coverage_exceptions.json`.

**Currency: a record goes wrong by sitting still.** A status is a snapshot of
the day the source wrote it; an end date is a fact about the instrument. Every
restriction therefore carries a derived `currency` (`scripts/classify.py`):
`in_force` (status active or extended, no end date passed), `lapsed_unconfirmed`
(the instrument's own `current_end_date_iso` is before the build date and no
reviewer has confirmed it against its primary source since), `pending` or
`unknown` (no status, as for NREL ordinance rows). A lapsed instrument keeps
the status and severity its source gave it; the headline metrics count it
apart (`by_currency`) so a reader can subtract it, the QC gate reports it
(`END_DATE_PASSED`, never a quarantine) and the restriction worklist lists it
first, even if its source was checked before the end date, because the
question is new: was it extended? `status_as_of` records the latest date the
status is known to have held (an "as of" date in the text, the enactment date,
or a reviewer's check), and a pending instrument more than 120 days past it is
flagged stale on the worklist. The outcome worklist does the same for
projects: `age_days` from the latest date in `event_date_text`, `recheck`
`overdue` for a pending project older than a year, and `decision_language`,
the words in the row's own text that state a completed decision (approved,
denied, withdrawn) when nothing in the text says the step was not final
(proposed, hearing, appeal, lawsuit). Such a row sorts first within its tier:
it is cheap to settle. All of these are leads for a reviewer; none changes a
record. The thresholds and patterns come from data-center-map's staleness and
status-resolution modules (`docs/pipeline_comparison.md`, round three).

**Status readings settle `unknown`.** NREL does not say whether an ordinance
it compiled is still in force, so every NREL restriction is `unknown` until
someone reads the body's current code or the minutes that acted on it.
`data/review/status_resolutions.csv` holds those readings: one row per
instrument, written only when two readings of the same document agree
(`/check-status`: a `status-checker` drafts, a `blind-reviewer` reads the
document again without seeing the draft, the `record-editor` writes the row).
The build lays each row over every technology row of the instrument
(`resolutions.apply_status_resolutions`), setting `status`,
`status_checked_on` and `status_evidence_url`, and `current_end_date_iso` when
an `active` or `extended` reading gives an end date (always a full
YYYY-MM-DD). `active` or `extended` makes the instrument
`in_force` unless its end date has passed since the reading and no later check
confirms it (`classify.currency`); `pending` makes it `pending`. `lifted` or
`expired` takes the instrument out of the published data: its row in
`status_resolutions.csv` and its log line keep the reading. Only an `opened` or
`archived` source can settle a status, and `lifted` or `expired` needs the date
the instrument stopped applying, no later than the reading.
`python scripts/verification_batch.py --restrictions 0 --outcomes 0 --statuses 20`
lists the next unsettled instruments (`currency` `unknown` or
`lapsed_unconfirmed`, no status row yet): those whose source is already
located first, then a county's only severe restriction, then a county's only
restriction, then by severity, highest first.

**Date readings place undated rules in time.** On November 30, 2026, 1,051
instruments (1,062 rows) carried no year in `date_enacted_iso` or
`date_text`, most of them NREL ordinances.
`data/review/date_resolutions.csv` holds the adoption dates two readings of
the instrument, or of the minutes that adopted it, agree on. The build lays
each one on the instrument's undated rows
(`resolutions.apply_date_resolutions`), setting `date_enacted_iso`,
`date_checked_on` and `date_evidence_url`. It never replaces a date the source
gave, and a reading that contradicts one is an error. The Daily Check dates
five a day (`docs/VERIFICATION_ROUTINE.md`, section 5d), severe rules first.

**Re-verifying some instruments moves a county.** The restriction worklist
also carries `county_impact`: `sole_severe` when the instrument is the only
severe renewables-only restriction in one of its counties, so settling it
moves that county between severe and not on the map, `sole_record` when it is
the only restriction there at all. Within a tier those come first. The idea is
data-center-map's `label_moving` rank: check first what would change what a
reader sees.

**Every quarantined row says what releases it.** Each QC check in
`qc_gate.CHECKS` names the action that lets a held row publish (correct the
coordinates, add an outcome resolution with a read document, say which
renewable technology the instrument covers), and `data/processed/qc_report.md`
lists every quarantined row with that action, so the list reads as triage
rather than investigation.

**What the state's law says about a local instrument's reach.** Every
restriction below state level carries `state_limits_local`, read off the
state's verified `state_policies` rows for its technology and never inferred:
`yes` when a local-preemption row or a size threshold (above which a state body
decides) covers the technology, or the state board decides outright; `no` when
local government decides with no such rule; `unknown` when no verified row
covers the technology. The row also carries `state_siting_authority`,
`state_threshold_mw` and `state_preemption_ids` so a reader can see which law.
The headline reports how many severe instruments sit in a state that limits
local reach, beside the count and never subtracted from it: whether a given
ordinance survives that law is a reading of the statute, not a derived field.

**A stale negative check goes back on the list.** "Checked, nothing found"
ages like any other claim, so `data/review/negative_check_worklist.csv` lists a
profiled county again once its newest covering check is more than a year old,
with `reason` saying so, beside the counties never checked.

**A verified sibling lends its source.** When another instrument for the same
jurisdiction and technology (from any source) has been verified against a
primary source, the restriction worklist puts that document's URL in
`located_url` for the unverified one and says which instrument holds it. The
row stays unverified until someone reads the document against it.

**One file says what the pipeline did.** `data/processed/operations_summary.json`
and `.md` (`scripts/operations_summary.py`, after data-center-map's
`operations_summary.py`) count the rows the other trails wrote: the headline,
the quarantine by blocking code, each worklist's size and flags, the promotion
trail by action, the review queue by status, the snapshot and headline-history
rows, and the share of sources with an Internet Archive copy. Every number can
be checked against the file it counts.

**A decided-outcome rate, with a guard against fresh records.** The headline
reports the blocked share of decided projects (an outcome of `blocked_*`,
`advanced_*` or `restricted_conditional`), leaving out any project whose event
is younger than 90 days, since the freshest decisions are the least likely to
be final or fully reported, and reports the confirmed-only figure beside it.
Quote the confirmed-only figure when the claim is about what happened. Every
such rate is conditional on opposition being tracked: this dataset holds
projects because they drew opposition, so it says nothing about projects that
proceeded without a recorded fight. The design, including the 90-day guard,
is data-center-map's decided-case rate.

**Concerns are read from the record, by a fixed table.** Each contested
project carries `concerns`: the grievances its own text names (farmland,
wildlife, property values, viewshed, water, noise, tribal and cultural
resources, traffic, health, fire safety, decommissioning, ratepayer cost,
wetlands, military and aviation, shadow flicker, glare), matched by the
patterns `docs/codebook.md` prints. A concern is what the text says was
raised, never why the project ended as it did, and the headline counts
projects by concern. After data-center-map's concerns codebook.

**Projects that share a county with a severe restriction.** Each project also
carries `county_severe_restriction_ids`, the severe renewables-only instruments
for its technology in any county it touches. It is a fact about the county,
not a link between the two records, and the headline counts how many projects
have one.

**Every output is read by a page, a download, or internal with a reason.**
`config/surfaces.json` declares which page reads which published file (by
path or by prefix), which files are downloads for people and other programs,
and which are internal to reviewers and the Actions summary, each with a
reason. `scripts/surface_audit.py` checks it both ways against the page code
and the tracked files under `data/processed/`, `data/db/` and
`data/snapshots/`, writes `docs/surfaces.md`, and fails CI on an output nobody
reads and nothing explains, or on a declared read the page no longer makes.
After data-center-map's visibility audit.

**A case must hang off a published record.** After the row checks, the QC gate
runs across entities: a case whose `source_record_id` names no published
project or restriction is reported (`LINK_MISSING`, never quarantined) with
what would fix it. `data/processed/datapackage.json` describes every published
column, and a test fails when a new column has no entry.

**What checking found.** The operations summary also reports reviewers'
verdicts on primary sources by the source family of the instrument checked
(how many Moratorium Nation, Sabin or NREL instruments were read, confirmed or
contradicted, and how the document was seen), and the outcome resolutions by
outcome and access. A reliability measured on what was checked, never
extrapolated to the rows nobody has read.

**Negative checks are graded by independence, not by count.** A "checked,
nothing found" row (`data/review/negative_checks.csv`) earns a grade from how
many independence classes its `sources_checked` span: the instrument itself
(a code library, ordinance page or statute), the proceeding that would adopt
one (minutes, agendas, dockets) and secondary sources (news searches,
trackers, compiled databases). Three news searches are one class, because
they can all be wrong together. A is two or more classes and not stale, B one
class or a stale pair, C one stale class (`scripts/negative_checks.py`). Each entry of
`sources_checked` starts with its kind (`code:`, `minutes:`, `docket:`,
`web search:` and so on), and the kind decides the class: a web search is
secondary whatever words it searched for. The
grade describes the check, not the county, and travels as
`negative_check_grade` in `county_summary.csv` and in county reports.

**Examining a county.** `docs/COUNTY_CHECK.md` is the procedure: which
governments a check must cover, what it must search, what counts as a
restriction, and how results are recorded. A check drafted from 2026-10-13 on
names its `drafted_by` and its `governments_checked`, and is held (not
counted) until someone else signs `reviewer`. The national database writes
`data/review/examination_worklist.csv`: every county not yet examined, plus
checks held for review or graded below A, states nearest to finished first.
Each pass gets a note in `docs/county_checks/`.

**The codebook is generated.** `docs/codebook.md` is rendered by
`scripts/codebook.py` from the constants the code runs on: vocabularies, the
severity rules as truth tables produced by calling the scoring functions, the
QC check table, counting rules, worklist thresholds and the negative-check
grades. A test fails when the committed copy is out of date, so a rule change
is committed together with its description. This README explains the rules;
the codebook is what the code does.

---

## Sources and editions

### Sabin Center, September 2026 edition

The Sabin rows come from the September 2026 edition of *Opposition to Renewable Energy Facilities in the United States* (published September 2, 2026; at least 888 state and local restrictions and 567 contested projects). `scripts/fetch_sabin_edition.py` stores the Sabin Center's own export of the edition's entries and its web edition (oppositionreport.org) in `data/raw/`, with the URL, date and SHA-256 of each file in `data/raw/manifest.csv`. The report PDF itself could not be downloaded from a script (a Cloudflare challenge on Columbia's Scholarship Archive, and no reachable archive copy); its URL is in the manifest so it can be added by hand. `scripts/extract_sabin_edition.py` writes `data/renewable_opposition_records_2026-09.csv` in exactly the columns of the June 2025 extraction, and `docs/sabin_2026_reconciliation.md` compares the extracted counts, per state, with the totals the Sabin Center publishes.

The edition renumbers its entries. `scripts/sabin_crosswalk.py` maps every 2025 `REC-` id onto its 2026 entry in `data/review/sabin_edition_crosswalk.csv`, by state, jurisdiction or project name, technology and mechanism. Anything short of one clear candidate is `ambiguous` and waits for a reviewer (`review_decision`); nothing is guessed. A matched record keeps its id, its `instrument_id`, its published `id` (`pinned_id`) and every review row attached to it. A new entry gets a new id (`S26R-` for restrictions, `S26P-` for projects). A 2025 record missing from the 2026 edition is never deleted: it keeps its 2025 row, marked `edition_status` `not_in_latest_edition`, and goes on `data/review/sabin_edition_worklist.csv`, since it may have been lifted or merged. Where the 2026 edition changes a status, the new one is published and `diff_summary.md` lists the old and new values.

### NREL siting ordinance databases

Siting standards and the restrictions marked NREL come from NREL's *U.S. Wind Siting Regulation and Zoning Ordinances (2025)* (doi.org/10.25984/3363758) and *U.S. Solar Siting Regulation and Zoning Ordinances (2025)* (doi.org/10.25984/3363739), both licensed CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/). The repository reshapes NREL's rows into `siting_standards` and derives restrictions from them; that is the only change. NREL compiled the data with large language models and asks that it be validated, so every NREL row is `compiled_flagged` and `unverified` until its ordinance is read.

`scripts/fetch_nrel_ordinances.py` stores both spreadsheets in `data/raw/` and refuses a file whose sheets, headers or feature names differ from what the code reads. `scripts/nrel_ordinances.py` makes a jurisdiction and technology a restriction only by the shared rules: an outright prohibition or moratorium, or `restriction_severity` scoring its combined restricting features (setbacks from non-participating structures and property lines, height, noise, project and lot size caps, coverage, shadow flicker, prohibited districts, prohibitions) at 2 or more. Every other feature stays in `siting_standards` only. An NREL restriction that agrees with a Sabin, Moratorium Nation or review-queue restriction for the same jurisdiction and technology is not published twice; one that disagrees is kept beside it and listed in `data/review/nrel_restriction_conflicts.csv`.

Before relying on NREL, `scripts/nrel_sample.py` draws a random sample of 60 NREL restrictions with a fixed, recorded seed, a reviewing agent checks each sampled feature against its ordinance (`data/review/nrel_sample_review.csv`, under `docs/AGENT_REVIEW.md`), and `docs/nrel_sample_report.md` reports the error rate by feature. A sampled restriction whose every feature passed becomes `verified`; the rest stay on the restriction worklist.

### Federal plant inventories

What became of a contested project after the fight is often on record in three public-domain federal datasets:

- **EIA-860M**, the Preliminary Monthly Electric Generator Inventory (https://www.eia.gov/electricity/data/eia860m/): every generator of 1 MW or more that is operating, planned, under construction, retired, or cancelled or indefinitely postponed.
- **USWTDB**, the U.S. Wind Turbine Database (USGS, LBNL and ACP; https://energy.usgs.gov/uswtdb/): every built turbine, located from imagery.
- **USPVDB**, the U.S. Large-Scale Solar Photovoltaic Database (USGS and LBNL; https://energy.usgs.gov/uspvdb/): every ground-mounted PV facility of 1 MW or more.

`scripts/fetch_facilities.py` keeps their solar, wind, battery storage and geothermal plants in `data/reference/facilities.csv`, one row per plant and status, each placed in its county by its coordinates. The source files are not committed (the EIA workbook is about 14 MB a month); `data/reference/facilities_manifest.csv` records each file's URL, release and SHA-256. A file whose sheets or headers change is refused. The Build dashboard data workflow refreshes them on the 3rd of each month, after EIA's monthly release.

`scripts/facility_matches.py` matches each contested project to a plant on the distinctive words of its name ("Ripley Road Solar Project" and EIA's "Ripley" are both `ripley`), within the project's state and technology:

- **Strong:** the same distinctive words and a plant in one of the project's counties; or one name contained in the other, in the project's county, with capacities that agree. The strong candidates must all be one plant, and a plant more than three times larger or smaller than the record's capacity is never strong.
- **Possible:** the same words in another county, or a contained name in the project's county.

Checked against the 35 projects whose EIA plant a reviewer had already identified by hand, the matcher finds 28 and names no wrong plant; the 7 it misses have two plants of one name (phases) or a plant named differently from the project.

A strong match publishes `facility_match`, `facility_ids`, `facility_name`, `facility_status`, `facility_capacity_mw`, `facility_year`, `facility_latitude`, `facility_longitude`, `facility_note` (the inventory entry in words) and `facility_conflict` on the project row. The maps place a matched project at its plant. `data/review/facility_matches.csv` lists every strong and possible match, conflicts first (a project published as blocked whose plant is operating; a pending one whose plant is built or cancelled), with a drafted outcome, evidence URL, date and note. A reviewer who checks the inventory entry copies them into `outcome_resolutions.csv`; nothing changes an outcome until then. The inventories say what became of a plant, never whether opposition had anything to do with it.

### Model inputs

These files feed the Renewable Headwind Model and the project universe in `docs/predictive_foundation_design.md`. No page and no headline figure reads them.

- **County covariates.** `scripts/fetch_county_covariates.py` writes `data/reference/county_covariates.csv`, one row per 2024 county in the 50 states and DC (3,144). It holds population, median household income and the share of adults with a bachelor's degree from the Census Bureau's ACS 2020-2024 five-year files, land area and density from the 2024 Gazetteer, and the 2000 to 2024 presidential results from the MIT Election Data and Science Lab (doi:10.7910/DVN/VOQCHQ, CC0). Alaska and Connecticut report votes by units that are not 2024 counties, so they carry statewide results, marked `geo_basis_<year>` = `state`. `county_covariates_catalog.json` describes every column. The MEDSL file needs a guestbook response before Dataverse serves it, so `data/reference/medsl/` holds the copy that `pricephillips/data-center-map` keeps. Each run checks that copy against the md5 that Dataverse publishes and, after a new MEDSL release, fails with the steps to replace it.
- **Interconnection queues.** `scripts/fetch_queued_up.py` writes `data/reference/queue_projects.csv`: every request in LBNL's Queued Up (https://emp.lbl.gov/queues; Lawrence Berkeley National Laboratory and GridTracker, CC BY 4.0) with a solar, wind or storage part, whether active, withdrawn, suspended or operational, with its request, agreement, withdrawal and operation dates. Each request sits in the county whose 2024 code Queued Up gives. Otherwise the build's county-name lookup places it, and when neither works the row stays unplaced with the reason in `county_miss`. Queued Up lists only the first county of a request that spans several.
- **Queue matches.** `scripts/queue_matches.py` matches each contested project to its queue requests by name, under the same rules the plant matcher uses, and writes `data/reference/queue_matches.csv` with the requests' dates. Only about a third of requests carry a project name, so a project with no named request stays unmatched. A match never changes an outcome. A strong match that disagrees with the published outcome is flagged in `conflict` for review, for example a pending project whose every request was withdrawn. `queue_matches_report.md` gives the counts. Every data build (`build-data.yml`) reruns the matcher after writing the contested projects and commits the matches with them, so the matches follow each outcome a review changes. The monthly fetch also reruns it after a new Queued Up edition.
- **Renewable Headwind Model, county part.** `scripts/county_restriction_model.py` fits the model registered in `config/county_model_registration.json` before any fit, on labels from `scripts/county_labels.py`, and writes `data/model/county_restriction_report.md` with its scores and metrics. Its variable pool and its runs are read from that registration. Its score, the Renewable Headwind Score, measures how closely a county resembles counties that enacted a severe restriction. It is not a probability that a county will restrict, and nothing on the dashboard reads it.
- **Renewable Headwind Model, project part.** The Renewable Headwind Model is the renewables counterpart of the Data Center Headwind Model, and the name replaces "predictive model" and "county restriction model" in prose. It has the county part above and a project part. `scripts/headwind_history.py` builds the project part's dated outcome history (Queued Up requests that withdrew or reached operation, and contested projects with a confirmed outcome), each with its county as it stood before the request. `scripts/headwind_model.py` fits it under `config/headwind_model_registration.json` and writes `data/model/headwind_report.md`. `docs/headwind_model.md` explains both parts. The Renewables Record Score is a separate, rules-based score. Nothing on the dashboard reads either.
- **Bill outcome model.** `scripts/bill_outlook.py` describes what followed past state laws of the kind a tracked bill would make. For each precedent in `config/bill_outlook.json` (a law from `data/processed/state_policies.csv` with its effective date quoted from that row), it compares the state's record in the 12 months after the law with the 12 months before, against the same change in comparison states. The record counted is local restrictions adopted, the blocked share of decided contested projects, and the share of interconnection requests closed by withdrawal. A tracked bill gets two branches: if it passes, the pooled direction of its group's precedents; if it fails, the state's own recent record. Each direction runs from -2 to +2 and describes resemblance to past records only. A group with fewer than 3 usable precedents gets no direction, and a leave-one-out check reports whether the pooled direction matches each precedent more often than "no clear change". The industry-neutral part is `scripts/policy_outlook_core.py`, the same bytes as `policy_outlook_core.py` in data-centers, pinned by `config/policy_outlook_format.lock`. It writes `data/model/bill_outlook_report.md`. Nothing on the dashboard reads it.

Neither source file is committed; each manifest records the file's URL, release and SHA-256. The Fetch model inputs workflow (`model-inputs.yml`) runs all of these on the 6th of each month and commits only what changed.

### Registered variables

A county or state measure from an outside source (a census figure, a state
law's class) can be added as one manifest file, `config/variables/<id>.json`,
in the format `pricephillips/data-centers` uses (its spec 033 and
`docs/adding_a_variable.md`). `scripts/variable_core.py` and
`config/variable_manifest.schema.json` are byte-for-byte copies of that
repository's files, and `config/variable_format.lock` pins their hashes in
both. The weekly Shared formats workflow (`shared-formats.yml`) compares
the two locks.

`python scripts/variable_registry.py --check` validates every manifest: the
schema, unique column names, the data file and its keys, the quality bounds,
and for a public variable its licence, attribution, definition and an
outside-source file (`data/reference/county_covariates.csv` or
`data/reference/variables/`). Nothing here fetches a manifest's source;
the file comes from a fetcher this repository already runs, so `source.type`
is `none`. A public variable that passes adds one column to
`county_summary.csv` and its values to the database's `variable` and
`county_variable` tables. It never enters the Headwind Model's county part: that part's pool
is its pre-registration, read from `config/county_model_registration.json`.

### State siting law

`state_policies` rows are drafted in `data/review/state_policies_candidates.csv` from Lawrence Berkeley National Laboratory's *Laws in Order: An Inventory of State Renewable Energy Siting Policies* (June 2024, Regulatory Assistance Project; CC BY-NC 4.0) and from the Sabin Center's state-level entries, and each is checked against the statute itself, never the inventory, including amendments since 2024. A row publishes only with a recorded review by someone other than its drafter who read the statute; the rest are listed with the reason in `data/processed/state_policies_held.csv`. `data/review/sabin_state_level_dispositions.csv` says what became of each state-level Sabin row.

`data/review/ohio_sb52_worklist.csv` (`scripts/ohio_sb52_worklist.py`) lists every Ohio county with the records already held, for checking local opt-outs under Ohio SB 52 (Ohio Rev. Code 303.58 and 303.62). `docs/ohio_sb52_first_pass.md` records the first pass on 10 counties and the leads it left.

### Agent review

`docs/AGENT_REVIEW.md` sets out how a reviewing agent checks a record and how the review is recorded. Nothing drafted here publishes without a recorded review, and nobody reviews their own work: a review-queue row drafted by an agent carries `review_status` `awaiting_review`, which holds it back until a different reviewer confirms it.

`docs/AGENTS.md` describes the agents in `.claude/agents/` that do the work in Claude Code: six readers that extract what a document says (`instrument-reader`, `status-checker`, `outcome-reader`, `case-researcher`, `lead-triager`, `county-examiner`), a `blind-reviewer` that reads the same document without seeing the first reading, a `record-editor` that alone writes the review files, a `copy-editor` for prose, a `county-analyst` that writes pattern briefs from the published data, and a `qc-auditor` that audits a branch before it is pushed. A hook (`.claude/hooks/agent_lane.py`) holds each to its lane on every tool call: readers write only their packet, the blind reviewer cannot open `data/review/` or a draft, editors cannot browse, no agent commits, and none can reach reports from local contacts. `scripts/review_packets.py` builds the packets the agents pass, checks them, and reconciles the two readings into a row only when they agree; `scripts/review_lint.py` checks every review-file change a branch makes (a raised `access` with no note, a self-review, an unsigned confirmation, a file outside the lane). The commands `/verify-evidence`, `/check-status`, `/triage-leads`, `/review-state-bills`, `/examine-county`, `/sweep-counties`, `/research-cases`, `/analyze-counties` and `/qc-branch` run these pipelines. `/sweep-counties` runs the county check on a batch of unexamined counties one wave at a time, the counties of a wave in parallel (`scripts/examination_batch.py` picks them in worklist rank), and `data/review/examination_log.csv` records each county attempted so the next sweep skips it for 60 days.

---

## Outputs

Canonical data lives in `data/processed/` as both CSV and JSON:

```
data/processed/
  restrictions.csv / restrictions.json
  contested_projects.csv / contested_projects.json
  cases.csv / cases.json
  sources.csv / sources.json        ← one row per source document, with its Internet Archive snapshot (archived_url)
  quarantine.json                   ← rows the QC gate blocked, with their issues
  qc_report.md                      ← every QC finding by code and severity, and each quarantined row with what releases it
  diff_summary.md                   ← what the last build changed, keyed on id
  headline_metrics.md / .json       ← the numbers to quote, counted by instrument
  coverage_delta.md                 ← column fill rates against the previous commit
  group_registry.csv                ← opposition groups with their sources (scripts/group_registry.py)
  siting_standards.csv / .json      ← NREL ordinance features by jurisdiction, technology and feature (the JSON leaves out NREL's long summary text)
  state_policies.csv / .json        ← state siting law verified against the statute
  county_summary.csv / .json        ← one row per county: records counted by instrument, coverage (record, negative_check or none) and the newest negative check's grade
  county_typology.csv               ← one category per county, read off the published data (scripts/county_typology.py; see "County typology")
  datapackage.json                  ← every published table: rows, fields and types, what derived fields mean, sources and licenses
  operations_summary.json / .md     ← what the pipeline did and holds: quarantine, worklists, trail, history, archive (scripts/operations_summary.py)
docs/codebook.md                    ← the rules as the code applies them, regenerated by every build (scripts/codebook.py)
```

The entity JSON files hold one record per line: still one JSON document, and a changed record is one changed line in a diff. A consumer that needs only per-county figures reads `county_summary`, about 3,200 rows, instead of the entity files. It lists every 2024 county, including those with nothing published, and counts a record in every county it touches (`county_fips_all`).

Every record has a stable `id` that doesn't change between runs, plus the `source_id` of its source. In the JSON files, each record also has a `sources` array that the dashboard renders as links.

Both formats are required. JSON is used by downstream apps and dashboards; CSV is the human-readable source of truth.

### National database

`scripts/build_database.py` loads everything in `data/processed/`, with the county boundary file, the data center events and the Census local governments (`data/census_governments_2024.csv`), into one DuckDB file, `data/db/renewable_opposition.duckdb`, normalized around the instrument and the county (`db/schema.sql`, `db/load.sql`, `db/views.sql`). The database is derived, and the `.duckdb` file is never committed. `--publish` also writes one Parquet file per table and view in `data/db/parquet/`, `data/db/state_summary.json` and `data/db/county_summary.json` (each view as `columns` and `rows`), one detail file per state in `data/db/state/` (its records with their technology rows, placements and sources, siting standards and data center events), `data/db/record_index.json` (which state file holds each record), `data/db/worklists.json` (each review worklist's size, never its rows) and `data/db/manifest.json` (every Parquet file, its rows and size); the Build dashboard data workflow runs it and commits those files so GitHub Pages serves them. Their bytes depend only on the data, so a build that changes nothing commits nothing. Before it writes, the script recomputes the headline numbers from the database and compares them with `headline_metrics.json`; any difference stops it. It reads the negative checks from `data/processed/negative_checks.csv`, the copy of `data/review/negative_checks.csv` that the build writes in the same run as `headline_metrics.json`, so a branch that edits only the review file still passes the comparison. Its `v_county_summary` view gives every county a `coverage_status`: `has_records`, `checked_none` or `not_examined`. Design and roadmap: `docs/national_database_design.md`.

```bash
python scripts/build_database.py --publish
```

---

## Repository structure

```
renewable-opposition/
├── README.md
├── requirements.txt
├── config/
│   ├── cost_anchors.json                   ← cost layer anchors with sources and re-verify dates
│   ├── sources.yaml                        ← crawler source registry (fetch.py; the live intake sources)
│   ├── legistar_clients.json               ← Legistar clients live intake reads, each with its county
│   └── source_registry.csv                 ← dataset/tracker registry
├── data/
│   ├── renewable_opposition_records.csv    ← Sabin June 2025 extraction (read through the edition crosswalk)
│   ├── renewable_opposition_records_2026-09.csv ← Sabin September 2026 extraction (input to build_sabin_seeds.py)
│   ├── cost/                               ← internal cost layer outputs (cost_ledger.py, cost_cfo.py)
│   ├── reference/
│   │   ├── data_center_events.csv          ← local data center events from data-center-map (sync_data_center_map.py)
│   │   └── facilities.csv                  ← EIA-860M, USWTDB and USPVDB plants (fetch_facilities.py), with facilities_manifest.csv
│   ├── seed/
│   │   ├── restrictions_seed.csv           ← Moratorium Nation + Sabin local restrictions
│   │   ├── contested_projects_seed.csv     ← Sabin contested-projects section
│   │   └── cases_seed.csv                  ← cases with a court record (via promote_reviewed.py)
│   ├── review/
│   │   ├── cases_candidates.csv            ← litigated projects/restrictions awaiting docket research
│   │   ├── sabin_restrictions_review.csv   ← Sabin restriction rows held back, with reasons
│   │   ├── coverage_gaps.csv               ← moratoria found in only one source
│   │   ├── place_overrides.csv             ← reviewer counties with evidence (hand-edited)
│   │   ├── group_candidates.csv            ← groups named in seed or Sabin text, awaiting a read news URL (hand-edited)
│   │   ├── group_review.csv                ← groups held back for want of a source (written by the build)
│   │   ├── negative_checks.csv             ← "checked, nothing found" results per county (hand-edited)
│   │   ├── profile_requests.csv            ← county code and date of every profile run (site_profile.py)
│   │   ├── negative_check_worklist.csv     ← profiled counties still to check (written by the build)
│   │   ├── examination_worklist.csv        ← every county still to examine, nearest-to-finished states first (build_database.py)
│   │   ├── adjacency_worklist.csv          ← unchecked neighbors of a new restriction (adjacency_worklist.py)
│   │   ├── facility_matches.csv            ← projects matched to federal plant inventories, conflicts first (written by the build)
│   │   └── queue.csv                       ← review queue: hand-added rows and live-intake leads (parse.py)
│   ├── raw/                                ← fetched documents keyed by content hash (fetch.py)
│   ├── processed/                          ← canonical CSV + JSON outputs
│   └── db/                                 ← national database: Parquet + state/county summaries (committed), .duckdb (not)
├── db/                                     ← national database schema, load and views (build_database.py)
├── .claude/
│   ├── agents/                             ← research, editing and QC agents (docs/AGENTS.md)
│   ├── commands/                           ← /verify-evidence, /triage-leads, /examine-county, /research-cases, /qc-branch
│   └── hooks/agent_lane.py                 ← the lane each agent is held to
├── docs/
│   ├── AGENTS.md                           ← the agents: roster, lanes, packets, pipelines, QC layers
│   ├── coverage_audit.md                   ← Sabin vs Moratorium Nation recall
│   ├── national_database_design.md         ← design for the national database and dashboard
│   └── pipeline_comparison.md              ← practices adopted from data-center-map, and what's next
├── scripts/
│   ├── run_pipeline.py                     ← runs the stages in order (build; refresh re-fetches the inputs first)
│   ├── fetch_facilities.py                 ← EIA-860M, USWTDB, USPVDB -> data/reference/facilities.csv (schema guard)
│   ├── facility_matches.py                 ← contested projects -> plants (called by the build)
│   ├── county_summary.py / datapackage.py  ← county_summary and datapackage.json (called by the build)
│   ├── common.py                           ← shared helpers (state codes, technology vocabulary, source ids)
│   ├── fetch_moratorium_nation.py          ← refreshes the Moratorium Nation rows of restrictions_seed.csv
│   ├── fetch_sabin_edition.py              ← stores the Sabin 2026 edition files in data/raw/
│   ├── extract_sabin_edition.py            ← data/raw/ -> renewable_opposition_records_2026-09.csv + reconciliation
│   ├── sabin_crosswalk.py                  ← 2025 REC- ids -> 2026 entries (data/review/sabin_edition_crosswalk.csv)
│   ├── fetch_nrel_ordinances.py            ← stores NREL's wind and solar spreadsheets (schema guard)
│   ├── nrel_ordinances.py                  ← NREL restrictions in restrictions_seed.csv, conflicts worklist
│   ├── nrel_sample.py                      ← NREL accuracy sample: draw, apply, report
│   ├── siting_standards.py / state_policies.py ← the two new published entities (called by the build)
│   ├── ohio_sb52_worklist.py               ← one row per Ohio county for SB 52 checks
│   ├── build_sabin_seeds.py                ← Sabin rows of restrictions + contested projects, review files
│   ├── coverage_audit.py                   ← writes docs/coverage_audit.md + coverage_gaps.csv
│   ├── fetch.py                            ← crawler: sources.yaml -> data/raw/ (--intake: the live sources)
│   ├── parse.py                            ← runs scripts/extractors/<source_id>.py -> review/queue.csv leads
│   ├── extractors/                         ← one per live source: courtlistener_renewables, gdelt_renewable_news,
│   │                                         ny_ores_permit_applications, legistar_renewable_matters,
│   │                                         ny_dos_local_laws
│   ├── news_place.py                       ← places a headline in a county only when it names one (after data-center-map)
│   ├── promote_reviewed.py                 ← complete review rows -> seed CSVs (run by build-data.yml)
│   ├── review_packets.py                   ← agent packets: cards, blind cards, checks, reconciling two readings (writes nothing)
│   ├── review_lint.py                      ← QC of a branch's review-file changes and its lane (writes nothing)
│   ├── promotion_trail.py                  ← decision trail rule: record new or changed decisions only (after data-center-map)
│   ├── codebook.py                         ← docs/codebook.md from the rules' own constants
│   ├── operations_summary.py               ← data/processed/operations_summary.json/.md from the trails (after data-center-map)
│   ├── surface_audit.py                    ← every published output read by a page, a download or internal (config/surfaces.json -> docs/surfaces.md)
│   ├── qc_gate.py                          ← record-level QC gate + quarantine (run by the build)
│   ├── state_bounds.py                     ← state bounding boxes (copied from data-center-map)
│   ├── snapshot_manifest.py                ← dated, hashed record of each published output
│   ├── smoke_frontend.py                   ← loads every page headless; fails on page errors
│   ├── build_seed_outputs.py               ← validates seeds, runs QC, writes processed/
│   └── build_database.py                   ← processed/ -> national DuckDB database + Parquet, checked against headline_metrics
└── tests/                                  ← pytest suite (run in CI by .github/workflows/validate.yml)
```

---

## Quickstart

```bash
pip install -r requirements.txt
python scripts/run_pipeline.py              # build: promote, build, worklists, gates, diff (what CI runs)
python scripts/run_pipeline.py refresh      # re-fetch every input and rebuild the seeds first
python scripts/run_pipeline.py intake       # live intake: fetch the live sources, queue new leads (no build)
python scripts/run_pipeline.py --list       # the stages, in order
python -m pytest -q
```

The stages one by one, in the order `run_pipeline.py refresh` runs them:

```bash
python scripts/fetch_moratorium_nation.py   # refresh Moratorium Nation restrictions (run before the Sabin build: it dedups against them)
python scripts/fetch_sabin_edition.py       # store the Sabin 2026 edition files in data/raw/
python scripts/extract_sabin_edition.py     # extract them, and reconcile the counts
python scripts/sabin_crosswalk.py           # map 2025 ids onto 2026 entries
python scripts/build_sabin_seeds.py         # rebuild Sabin restrictions + contested projects
python scripts/fetch_nrel_ordinances.py     # store NREL's spreadsheets (refuses a changed layout)
python scripts/nrel_ordinances.py           # NREL restrictions (run after the Sabin build: it dedups against them)
python scripts/fetch_facilities.py          # EIA-860M, USWTDB, USPVDB plants (refuses a changed layout)
python scripts/promote_reviewed.py          # complete review rows into the seeds (the build stages start here)
python scripts/build_seed_outputs.py        # validate and write data/processed/
python scripts/verification_worklist.py     # rank what to verify next
python scripts/adjacency_worklist.py        # neighbor watch
python scripts/coverage_delta.py            # column coverage gate
python scripts/snapshot_manifest.py         # dated, hashed record of each output
python scripts/processed_diff.py            # what the build changed
```

`python scripts/coverage_audit.py` (the cross-source audit) is run by hand, outside the stages.

CI installs under the pinned constraints in `requirements/ci.txt`
(`uv pip install --system -c requirements/ci.txt -r requirements.txt`). For the
same checks locally (CSV line endings, em-dashes in pages, inline script
syntax, ruff, pytest, Vale), run `pipx install pre-commit && pre-commit install`
once.

Every cited source gets an Internet Archive snapshot once a week
(`.github/workflows/source-archive.yml`, `scripts/source_archive.py`; state in
`data/source_archive.csv`). The dashboard links the archived copy beside the
live one. `config/layers.json` declares which script writes each data file, and
`scripts/layer_audit.py` checks that declaration against the code.

### Reviewing candidates

Promotion is automatic. The Build dashboard data workflow runs `scripts/promote_reviewed.py` before every build and commits what it promotes, so nobody promotes anything by hand. A row goes into its seed as soon as it is complete; `review_status` only holds a row back (`rejected`, or `awaiting_review` for a row drafted by an agent or person and not yet reviewed by someone else), and a promoted row is marked `promoted`. A row promoted without `review_status=confirmed` says so in its seed notes ("promoted automatically ... not reviewed by hand"), and every promoted row still passes the QC gate. Nothing is filled in to make a row complete: an incomplete row stays where it is, and the workflow's summary lists what it lacks.

- **Cases.** `data/review/cases_candidates.csv` lists every project or restriction the source says was litigated. A candidate is complete once `case_name`, `court`, `court_level` and an http(s) `case_source_url` are filled from a court record (a docket, an opinion, or a court's own page). If one project has several cases, duplicate the row. Rebuilding with `build_sabin_seeds.py` keeps these edits.
- **Queue.** Extractors such as the CourtListener one, and anyone adding a candidate by hand, write to `data/review/queue.csv`. A row is complete once every field its seed requires is filled, including an http(s) `source_url`. Queue columns are mapped onto the seed's own columns (`adopted_date` becomes `date_enacted_iso`). A contested-project candidate with no typed `severity_score` is scored by the same rule as Sabin rows (`project_severity`), from the outcome its status maps to. A promoted row adds only these columns to its seed: `queue_id` (the link back to its queue row, assigned once and stored; rows from one article and place get distinct keys), `pinned_id` (its published id), and the evidence columns `source_kind`, `source_access` (contested projects and cases) or `primary_source_url`, `primary_source_access`, `primary_source_archived_url` and `primary_source_verdict` (restrictions). Set `review_status=rejected` to keep a row out.
- **Restriction status.** A restriction candidate needs a `status`: `active`, `extended`, `pending`, `lifted` or `expired`. A blank status stops its promotion and the workflow summary says so. A `lifted` or `expired` instrument is not in force and is not published; it stays in the queue. `end_date` (YYYY-MM or YYYY-MM-DD, from the source) is the date the instrument runs to, published as `current_end_date_iso`; any other format stops promotion. An `active` or `extended` instrument past its end date reads as `lapsed_unconfirmed` until a reviewer confirms it against its primary source or settles its status. On a `lifted` or `expired` row, `end_date` is the date the instrument stopped applying: the review lint reports a date after today as an error and warns when the field is blank.
- **What the source is.** `source_kind` says what `source_url` is: `instrument`, `minutes`, `official_copy` (an official copy of either), `court_record`, `news`, `tracker` or `other`. A restriction whose `access` is `opened` or `archived` and whose `source_kind` is `instrument`, `minutes` or `official_copy` publishes with that URL as its primary source, so it is `evidence_level` `primary_source` and `verification` `verified`. A restriction backed only by a news or tracker URL publishes as `unverified`.
- **Corrections after promotion.** Every run re-syncs each row whose `review_status` is `promoted`: it recomputes the seed rows from the current queue row (description, `mechanisms`, `mechanism_detail`, `severity_basis`, `restriction_type`, status, severity by `restriction_severity` and `driving_type`, source and evidence), and the workflow summary lists every field that changed. The seed rows keep their published id (`pinned_id`), a technology the queue row no longer lists loses its row, and a new one gains a row. A restriction whose status becomes `lifted` or `expired` loses all of its seed rows, since a first promotion would not have published it, and the promotion trail records it as `unpublished`. The reviewer verdict that found the instrument lifted or expired stays in `restriction_sources.csv`. To publish it again once it is back in force, set `review_status` to `pending`.
- **Decision trail.** Every run appends to `data/review/promotion_trail.csv` the decisions that are new or have changed since the last run (`scripts/promotion_trail.py`): a queue row promoted, held (with what it lacks), awaiting review, rejected, unpublished (lifted or expired after promotion) or stopped by an error, and a case candidate promoted or held once a reviewer has started on it. Re-deciding a row the same way is not recorded, so the trail is a history of events, not of runs; untouched case candidates leave no trail. Nothing in it is published.
- **How the queue source was seen.** Every queue row has `access` (`opened`, `archived` with its `archived_url`, or `snippet`). The CourtListener extractor writes `snippet`, because a search API result is index text. A `snippet` row is never promoted: it waits, and the workflow summary says its source has to be opened or archived first. A blank or unknown `access` is reported the same way.
- **Restriction candidates.** List every mechanism in `mechanisms`, separated by semicolons, in the vocabulary of `build_sabin_seeds.MECHANISM_TYPE` (for example `setback; height limit; noise limit`). Put their values (distances, dBA and hours, acreage, caps) in `mechanism_detail`; a promoted row carries it in the seed's `long_description`. On promotion, `severity_score`, `severity_basis` and `restriction_type` are computed per technology by the same rules as published Sabin rows (`restriction_severity`, `driving_type`), run on `mechanism_detail` plus `description`. A mechanism that applies to only some of the row's technologies names them in parentheses, joined with `+`, as Sabin rows do: `setback; cap on acreage (battery_storage)`. Each technology's row is scored on the unqualified mechanisms and those that name it. A qualifier that names a technology the row's `technology` does not list, or a technology left with no mechanism, holds the row; an unknown qualifier stops the run. A `status` of `pending` caps the score at 2, as for Sabin rows. A typed `severity_score` is optional: one that disagrees with the computed score is reported as a conflict and the row is not promoted. An unknown mechanism stops the run before anything is written.

Outputs will be written to `data/processed/`.

---

## Data center activity

The same county governments often act on both data centers and renewables. `scripts/sync_data_center_map.py` reads `pricephillips/data-center-map`'s `master_opposition.csv` from `--dc-map`, or the `RO_DATA_CENTER_MAP` environment variable, by default `../data-center-map/master_opposition.csv`, and writes `data/reference/data_center_events.csv`: `state`, `county`, `county_fips`, `jurisdiction`, `date`, `event_type`, `status`, `summary`, `source_urls`, `opposition_groups`, `dc_row_ref` (the source row and its headline).

```bash
python scripts/sync_data_center_map.py --dc-map ../data-center-map/master_opposition.csv
```

Each row is placed by this repository's own county logic (`classify.county_fips_all`: the county named, a multi-county name, coordinates, the Census place index); a row that places nowhere is left out. Also left out: `signal_harvest_auto` rows with no state, no type, or a generic or unrelated headline (fewer than four words, or text that names no data center), and any row with no type whose text names no data center.

County reports have a "Data center activity" section for the county and its neighbors: date, type, status, a one-line summary and source links, labelled "verified" only when a source is the instrument or official minutes (a government host and a document path, or a municipal records host such as Legistar) and "reported" otherwise. These events never enter the renewable counts.

Attribution: most data-center-map rows come from Data Center Tracker (https://datacentertracker.org), whose data is licensed under CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/). `data_center_events.csv` reuses those rows' summaries, sources and groups, shortened to one line and placed by this repository's county logic; that adaptation is the only change. Their opposition groups, with their source URLs, feed the group registry.

## Neighbor watch

A county that adopts a moratorium or siting rules is often followed by its neighbors. `scripts/adjacency_worklist.py`, run by the Build dashboard data workflow, takes every published restriction instrument enacted in the last 18 months (`date_enacted_iso`; an extension counts only through that date, since no separate extension date is recorded) and lists each adjacent county, across state lines (`geo.neighbors`), that has no published restriction and no `negative_checks.csv` row covering restrictions. It writes `data/review/adjacency_worklist.csv`: `county_fips`, `state`, `county`, the triggering instrument (`trigger_instrument_id`, `trigger_jurisdiction`, `trigger_state`, `trigger_type`, `trigger_status`, `trigger_date`, `trigger_technologies`) and a `suggested_query`, newest trigger first. It is a worklist only and never publishes anything.

## Opposition groups

Contested projects (the seed and `data/review/queue.csv`) carry `opposition_groups`, a semicolon list of the groups a record names, and `group_sources`, a semicolon list of one or more URLs (news articles) that name them. Every URL on a row applies to every group on the row. `scripts/group_registry.py`, run by every build, writes `data/processed/group_registry.csv`: `canonical_id`, `canonical_name`, `variants`, `n_projects`, `states`, `first_seen`, `last_seen`, `source_urls`. Case, punctuation, a leading "The", an "Inc." or "LLC" suffix and a leading "Citizens for" do not make a new group; "Stop", "Save" and "No" prefixes are kept. Generic labels such as "local residents" are not groups. The registry also takes the groups named in `data/reference/data_center_events.csv`, with their source URLs.

A group with no source URL is held for review, never published: the build blanks it from the published row and lists it in `data/review/group_review.csv`. No per-group outcome or success rate is computed or published.

`data/review/group_candidates.csv` (hand-edited) holds groups named in the seeds' and Sabin records' text, one per row: `source_record_id`, `entity`, `state`, `record_name`, `group_name`, `excerpt`, `group_source_url`, `access`, `archived_url`, `note`. A row publishes once `group_source_url` is a news article naming the group and `access` is `opened` or `archived`; until then it is held.

## County typology

`scripts/county_typology.py` puts every county in one category, read off what
the published data holds there, and writes `data/processed/county_typology.csv`
with the counts behind it. A county takes the first category it meets:

| Category | The county has |
|---|---|
| `moratorium_in_force` | a moratorium whose `currency` is `in_force` |
| `severe_rules_in_force` | an instrument in force with a severity of 3 or more |
| `rules_in_force` | an instrument in force, less severe |
| `restriction_pending` | an instrument proposed and not adopted |
| `restrictions_status_unknown` | instruments, none known to be in force (`unknown` or `lapsed_unconfirmed`) |
| `contested_projects_only` | no restriction, at least one contested project |
| `siting_standards_only` | only NREL siting standards |
| `checked_none_found` | nothing published and a documented negative check |
| `not_examined` | nothing published and no documented negative check, which is not evidence that nothing happened |

Every instrument placed in the county counts toward its category and the
counts below, including one that also covers data centers (`multi_sector`
gives how many); only `restrictions_renewables`, taken from
`county_summary.csv`, leaves those out. The other columns are counts and
context: instruments in force (with how many of those are severe and how many
are moratoria), pending and of unknown status; the technologies in force and
the latest enactment year; contested projects by outcome; how many bordering
counties are in an in-force category; the state's siting authority and
whether state law limits local rules; and population (ACS) and people per
square mile of land (2024 Gazetteer land area). It is descriptive only and
reads no model score. `/analyze-counties` turns it into short pattern briefs
for a state, a region or the nation (`county-analyst`, under
`deliverables/state_briefs/`), every figure traced to a file in
`data/processed/`.

```bash
python scripts/county_typology.py
```

## County reports

`scripts/site_profile.py` writes a county report: everything the data records
about one county, in the shape of `pricephillips/data-center-map`'s location
report. It is descriptive only: no scores and no predictions.

```bash
python scripts/site_profile.py --state KS --county Cherokee
python scripts/site_profile.py --fips 19113 --radius 40 --notes "two parcels, north of the river"
python scripts/site_profile.py --sites sites.csv --out deliverables/county_reports/sites.md   # columns: name,state,county,fips,lat,lon,notes
python scripts/site_profile.py --state KS --county Cherokee --no-local   # leaves out local reports and does not read the file
python scripts/site_profile.py --fips 19113 --verified-only               # only restrictions verified against the instrument
```

The report's contract is `config/county_report.json` (hand-edited, after data-center-map's `templates/manifest.json` and `configs/definitions.json`): the section order, the terms a report defines in parentheses on their first use and uses bare afterwards, and the notices it prints. A definition or notice may not carry a digit, so every digit in a report traces to a record read at run time. A report has a title block (county, FIPS, data as of, commit, generated on), then these sections, each with a lead sentence, a table whose rows carry their own source, and a plain sentence where it is empty:

- **Summary:** in sentences: how many restriction instruments are on record and how many are verified, located or not verified; contested projects and cases; adjacent counties and how many have a record; who decides siting in the state; what is held back; evidence still to read; any notes supplied with the request; and how many local reports are on file.
- **State siting law:** the state's rows from `state_policies`: who decides and above what size, preemption, local opt-out powers, state setbacks and other rules, each verified against the statute. Rows still held for review are shown as not verified, with the reason.
- **Restrictions on record:** one row per published instrument whose `county_fips_all` includes the county: date, jurisdiction (and how it was placed), instrument and scope, technologies, severity with the rule that set it, status, verification, what it does, and its source with how it was seen.
- **Contested projects on record:** one row per project: date, project, technology and size, outcome with litigation and finality, severity, verification, what happened (with the federal plant inventory's status where matched), groups with their sources, and the outcome source.
- **Cases linked to those records:** one row per case, with the record it concerns.
- **How this county compares:** data-center-map's "compared to what?" without its model. Reference groups from `county_summary.csv`, all counties and the county's own state (where siting law is set): how many have any instrument, a severe one, a verified one, a contested project, and how many are examined at all; then where this county sits. Counts of counties, never rates, and no peer set on population or politics.
- **Adjacent counties:** one row per county that shares a border, across state lines: counts of restriction instruments, contested projects and pending candidates, and the newest negative check where nothing is published. Then the records themselves, with a County column, and each pending review-queue candidate on one line.
- **Diffusion from adjacent counties:** data-center-map's adjacency ladder (`adjacency_scan.py`), fixed in advance so it cannot be tuned to the output: which adjacent counties have an instrument on record (one shared with this county is not counted), which enacted within the neighbor watch's 18-month window, the nearest, and the tier the county falls in: 1, a neighbor enacted within the window and this county holds an unresolved record (a pending candidate, or an instrument located or not verified), so one primary source resolves it; 2, three or more restricting neighbors, a cluster; 3, a fresh trigger with nothing unresolved here; 4, a restricting neighbor with nothing in the window; 0, none. It also says when the county is on `data/review/adjacency_worklist.csv`, with the suggested search. A pattern to check, never a prediction.
- **Comparable decided projects:** after the screener's comparables: contested projects within 100 miles of the site or in the state whose outcome is terminal (blocked, advanced or restricted), nearest first, the county's own left out, each paired with its mechanism, the concerns raised, and its verification. Below the table, the state's decided-case figure with `headline_metrics`' 90-day guard, the unit stated, and the note that it is conditional on opposition being recorded at all.
- **Activity nearby in the last two years:** records within 25 miles of the site (the screener's radius) by the age of their date (last 12 months, 12 to 24 months, older, undated), the count within 50 miles as context, and the newest dated records. A record with no coordinates sits at its county's centroid. Counts by window, not the screener's recency-weighted score.
- **Local siting standards:** the NREL `siting_standards` rows for the county and its neighbors, one row per jurisdiction and technology, with NREL's attribution. Rows not checked against the ordinance are labelled unverified.
- **Within the radius:** optional, with a distance column.
- **Data center activity:** data-center-map events for the county and its neighbors (see above), never counted.
- **Opposition groups active nearby:** every sourced group on a record the report shows, where it was active, and its sources.
- **Held back from publication:** rows the build held back that name the county (lifted or duplicate Sabin rows, QC quarantine, coverage gaps, case candidates), and every `data/review/queue.csv` candidate of any entity type with `review_status` = `pending` that concerns the county. A candidate concerns the county when its `county` is the county's name, its `municipality` is a town the place index puts in this county alone, or its text says "<Name> County". Each shows its entity type, technology, mechanisms and their values, adoption date and `access`, labelled "pending review, not published".
- **Named in records placed elsewhere:** optional: records placed elsewhere whose text names the county.
- **Flags:** moratoria past their end date, report-only evidence, same-name counties in other states, states with no contested-project coverage, stale checks, and one "Evidence still to read" flag that counts the items the report shows whose source was seen only as search-index text (a primary source, an outcome source, a county placement or a pending candidate with `access` = `snippet`).
- **Sources and method:** the descriptive notice (the report says what the records hold, not what caused any decision, and predicts nothing), the evidence standard, the commit the report was built at, every repository file it read with the first twelve characters of its hash, the standing limits (the records are what was visible enough to be compiled, so every count is a floor and nothing is a rate of opposition; severity is a rule, NREL's rows are unverified, a record without coordinates sits at its county's centroid; nothing is scored or modelled), and the state context: how many rows in the state are unplaced (nothing the build could match) and how many are ambiguous (a town name shared by several counties).

Each restriction row also says whether the state limits local rules for its technology (`state_limits_local`, from the verified state siting law), and each project row lists the concerns its text raised. Every restriction row says in plain words how it stands under the evidence standard: verified against the instrument or the minutes that adopted it, instrument located but not yet read, or not verified. Every contested-project row says whether a news article or court record that was read backs it. `--verified-only` leaves restrictions that are not verified out of the county and adjacent sections and states how many it left out, split into located and unverified. It also leaves out unverified siting standards and state law rows still held for review, and counts them.

A row's Source cell names its primary source with how it was seen ("located, not yet read" for `snippet`) and the compiled source it came from (the Sabin report or Moratorium Nation) as "Compiled from". A contested project with a resolution row prints its outcome source the same way. A record placed by a reviewer override says how that evidence was seen.

A report for one site prints alone; `--sites` prints an overview table and then one report per site. A report meant for a client goes under `deliverables/county_reports/` (see `deliverables/README.md`), which the em-dash and Vale gates cover.

An empty section means nothing is recorded. It does not mean nothing happened, unless someone checked: see below.

**Checked, nothing found.** `data/review/negative_checks.csv` is hand-edited, one row per check: `county_fips`, `state`, `county`, `scope` (`restrictions`, `projects` or `both`), `sources_checked` (a semicolon list of exactly what was searched, such as the county code library, the commission minutes archive for a date range, a named news search, or state PSC dockets), `checked_on` (YYYY-MM-DD), `result` (always `none_found`), `note`, `drafted_by`, `reviewer` and `governments_checked` (see `docs/COUNTY_CHECK.md`). The build validates it (a 2024 county whose state matches, a date, at least one source checked, a reviewer who is not the drafter, and from 2026-10-13 a drafter and the governments covered) and stops on a bad row; a drafted row with no reviewer is held and counts nowhere; it is never published as a record. When a county's restrictions or projects are empty and a matching check exists, the profile prints "Checked <sources> on <date>: none found" instead of "Nothing published", with a "stale" flag once the check is more than 12 months old. An adjacent county with nothing published prints its newest check the same way.

Every profile run records the county code and the date, and nothing else (not who asked or why), in `data/review/profile_requests.csv`. Each build writes `data/review/negative_check_worklist.csv` from it: the profiled counties with no published restriction and no check covering restrictions, most recent request first, with the sources a check should cover.

**Placement.** `county_fips` stays the one county a county-level record covers, and it is the only code the map paints. `county_fips_all` lists every county a record touches, and `county_fips_method` says how each was found:

- `name`: the county named in the record. This includes a jurisdiction typed as a municipality whose name ends in County or Parish ("Atlantic County", NJ), and a consolidated city-county such as Honolulu (`classify.CITY_COUNTIES`, or a record that says "City and County of"). Neither changes `county_fips`.
- `names`: a multi-county name split into its parts.
- `point`: the record's coordinates fall inside a 2024 county polygon.
- `place`: a town name that sits in exactly one county of its state, in the Census place index.
- `place_text`: a town name shared by several counties, where the record's own text names exactly one of them as "<Name> County".
- `override`: a reviewer's county from `data/review/place_overrides.csv`, applied last.

A town name shared by several counties, where the text does not settle it, is marked `place_ambiguous` and left unplaced. Neighbors are never used to infer a county.

**Reviewer overrides.** `data/review/place_overrides.csv` is hand-edited, one row per instrument: `instrument_id`, `county_fips`, `evidence_url`, `evidence_note`, `reviewer`, `checked_on`, `access`, `archived_url`. Any `access` value places the record; the profile prints it. Add a row only when the evidence (the ordinance, minutes or a news story) names the town together with its county. `county_fips` may be a semicolon list for an instrument that covers several counties (New York City's Zoning Resolution, in its five). The build stops if `evidence_url` or `access` is blank, if any `county_fips` is not a 2024 county, or if no record has the `instrument_id`. An override sets `county_fips_all` and never `county_fips`, so it changes where a profile finds a record, not what the map paints. Connecticut rows get no overrides: a Connecticut record is placed in its 2022 planning region only when its own text or source names the town.

**Local reports.** Reports from local contacts never go in this repository, which is public. `site_profile.py` reads them from the path in the `RO_LOCAL_KNOWLEDGE` environment variable, by default `~/.renewable-opposition/local_knowledge.csv`. The file records what people report about a county: `county_fips`, `state`, `county`, `topic` (`restriction`, `project`, `litigation`, `sentiment` or `other`), `claim`, `source_type` (`local_contact`, `meeting_attended` or `document_seen`), `source_note`, `date_reported` and `reporter`. It is hand-edited, never verified and never published: the build does not read it, and only `site_profile.py` prints it, matching rows on `county_fips` alone. A local report has no section of its own. It is incorporated as it comes in: printed inside the section its topic concerns (restrictions, contested projects or cases; sentiment and other in the Summary), labelled "reported, not verified", and a county with none says nothing about local reports. The report never names the file. Pass `--no-local` for a report that leaves THG; the file is not read. `.gitignore` lists `data/review/local_knowledge.csv` and `local_knowledge*`, and the precommit gate `python scripts/precommit_gates.py private` refuses any staged file whose name starts with `local_knowledge`.

The place index is built with `python scripts/build_place_index.py`. The script downloads the Census 2024 Gazetteer and writes `data/place_county_index.json`. Without the index, town-level rows with no coordinates stay unplaced, and each profile says so.

The national database also gives each record the Census GEOID of the government it names, from `data/census_governments_2024.csv`, which `python scripts/build_census_governments.py` builds from the same Gazetteer. A name gets a GEOID only when exactly one government fits; the rest are listed in `data/review/geoid_worklist.csv` (`docs/national_database_design.md`, section 9).

---

## Pipeline layers (roadmap)

1. **Source registry**: `config/sources.yaml` (crawl targets) and `config/source_registry.csv` (datasets).
2. **Crawler/fetcher**: `scripts/fetch.py` fetches each active source and stores an immutable raw copy keyed by content hash. The live sources run weekly (see "Live intake" below).
3. **Parser/extractor**: `scripts/parse.py` plus one module per source in `scripts/extractors/`: CourtListener, GDELT news, NY ORES siting decisions, Legistar county legislation and New York local law filings.
4. **Review queue**: `data/review/*.csv`. `scripts/promote_reviewed.py` promotes complete rows on every data build.
5. **Canonical outputs**: `scripts/build_seed_outputs.py` writes CSV + JSON + the Sources table to `data/processed/`.
6. **Pages**: `national-dashboard.html` is the dashboard: national, state and county views (`#/`, `#/state/IA`, `#/county/19113`), an explorer with CSV export (`#/explore/restrictions`), record pages (`#/restriction/<id>`), coverage (`#/coverage`), downloads and the data dictionary (`#/data`), and a SQL console on DuckDB-WASM (`#/sql`). The national view also shows when the restrictions date from (each year labelled by where it comes from) and how the headline figures have changed from build to build (`data/snapshots/headline_history.csv`); record pages give the Census GEOID of the government a record names. It reads the national database's published files in `data/db/` plus `headline_metrics.json`; see `docs/national_database_design.md`. `index.html`, `dashboard.html` and `renewable-opposition-map.html` redirect to it. `map-audit.html`, the internal geography audit, reads `data/processed/` through `processed-data.js`. Each counts instruments, not rows, and quotes its totals from `headline_metrics.json`; restrictions that also cover data centers are always a separate figure.

### Live intake

`python scripts/run_pipeline.py intake` (run every Tuesday by `.github/workflows/intake.yml`) pulls the live sources into the review queue. It never runs the build and never writes a seed or a published file.

1. `scripts/fetch.py --intake` fetches every active source in `config/sources.yaml` that something reads: one with an extractor in `scripts/extractors/<source_id>.py`, or one marked `watch: true`. Each response is stored gzipped in `data/raw/<source_id>/` under the SHA-256 of its content, with a row in `data/raw/manifest.csv`; a response identical to the last one for the same request stores nothing. Requests are paced per source (GDELT asks for one every 5 seconds), retried on throttling, and refused when the body is not what the source promises (GDELT answers a malformed query with HTTP 200 and a line of text). A failed request is recorded with its error and never stops the run. Sources are fetched in file order, and GDELT, the slowest and the most often throttled, comes last, so a throttled week costs only its own queries.
2. `scripts/parse.py` runs each new raw file through its extractor and appends what it finds to `data/review/queue.csv` as **leads**: `review_status` `lead`, `access` `snippet` (an API record or a headline is not a read document), each with its own `queue_id`. A raw file whose extractor raised is recorded with its error and tried again next week, up to three times; after that it is skipped and reported until the extractor is fixed and the source re-parsed (`parse.py --reparse <source_id>`). The fetch stops starting new requests after 10 minutes and records each one it skipped, so the job commits well inside its 15-minute cap, and the job checks the fresh queue (`tests/test_intake_registry.py`) before it commits.

| Source | What it reads | What becomes a lead |
|---|---|---|
| `gdelt_renewable_news` | GDELT DOC 2.0 news search, five queries (moratoria and bans, zoning and setbacks, denials, litigation, organizing), the last fifteen days (two weekly runs overlap, so one failed run loses nothing) | A headline that names a renewable technology and an opposition mechanism. It is placed in a county only when the headline names the county (and its state, unless the name is unique). A crawl date is never recorded as an event date. |
| `courtlistener_renewables` | CourtListener's opinion search for wind, solar and storage siting cases | An opinion that names a renewable technology (a case candidate). |
| `ny_ores_permit_applications` | New York ORES's permit application tables | A denied or withdrawn application, and any application whose project is already a contested project here (its ORES status may update the outcome). |
| `legistar_renewable_matters` | The Legistar records of the counties and cities in `config/legistar_clients.json`, each verified by its body names | A moratorium, ordinance, or zoning, text or code amendment on solar, wind or storage siting (a restriction lead); an appeal, denial, opposing resolution or public comment on a facility, or a permit, rezoning or EIR decision on a named one (a project lead). The county buying, leasing, funding or installing solar is dropped. A lead is placed in the client's county; its `source_kind` is `other`, since a matter page is the clerk's record and the instrument is its attachment. |
| `ny_dos_local_laws` | The New York Department of State's local laws database (every local law a New York county, city, town or village files under Municipal Home Rule Law section 27): the newest 100 filings whose title names solar, photovoltaic, wind, battery, energy storage, BESS or renewable | A local law on siting solar, wind or storage: a moratorium or its extension, a prohibition, or a siting or zoning law. Tax and payment-in-lieu laws, repeals that adopt nothing new, laws on small or residential systems only, and single-site rezonings are dropped. A lead's `source_url` is the filed copy of the law itself, so its `source_kind` is `official_copy`: a restriction promoted after a reviewer opens it is verified against its primary source. A lead takes the county the Department of State adds to a shared town name, else the one county the Census lists for a town, village or city of that name, else the county the law's title names. |

State bills come from LegiScan, through `scripts/fetch_legiscan.py`, the last intake stage. It runs only when the `LEGISCAN_API_KEY` repository secret is set. Each week it asks LegiScan for a hash of every current state session and reads only the sessions whose hash changed, so a quiet week costs one query. In each changed session it lists every bill and keeps those whose title, description or subjects name a technology term and a siting term from `config/legiscan.json` (setbacks, moratoria, preemption, zoning, siting boards and the like). The filter runs in plain code, with no model. Each kept bill is looked up once for its subjects, the state's own bill page and its latest text. It is looked up again only when LegiScan reports a change. Kept bills go to `data/review/state_bill_leads.csv` as leads (`review_status` `lead`). A lead never changes a `state_policies` row by itself: a reviewer reads the bill, and only an enacted bill, read in the statute or session law, can change `data/review/state_policies_candidates.csv`. The session hashes last seen are kept in `data/reference/legiscan_sessions.csv`. The LegiScan key's monthly allowance of 10,000 queries is shared with the data-centers bill sync. A run stops after `run_query_cap` queries (set in `config/legiscan.json`). It also stops at the first answer from LegiScan that the monthly limit is reached, because LegiScan counts refused calls too. In both cases the run keeps what it already read, exits without an error, and the next run carries on. To test the feed alone, start the Live intake workflow by hand with `legiscan_states` set (for example `VT,NH`). That run commits nothing. In Claude Code, `/review-state-bills` (`.claude/commands/review-state-bills.md`) reviews the leads. An agent reads each bill, and for an enacted one it drafts the state siting law row from the statute. A blind second reading must agree before the row can publish.

Whether a state bill is still alive comes from the state legislative session model (`scripts/legislative_sessions.py`, rules in the shared core `scripts/legislative_session_core.py`, pinned by `config/legislative_session_format.lock`). A bill with no final action does not die on its own. It dies with its session, by its state's rules: at sine die adjournment in most states, at the end of the two-year term where bills carry over, or at adjournment unless a committee continued it (Virginia). `config/legislative_sessions.json` holds each state's calendar: for each LegiScan session, the day it convened, the day it adjourned sine die, the rule that ends unpassed bills and the day they die, each with a quoted source. A `legislative-clerk` agent drafts a state's entry from the legislature's own records, a `blind-reviewer` reads the same sources without the draft, and `legislative_sessions.py apply` writes only the sessions where both readings reach the same dates and rule (`/check-sessions`). Every build writes one verdict per lead to `data/review/state_bill_status.csv`: passed into law, vetoed, failed, dead (session ended), carried over, pending, prefiled for the next session, or unconfirmed. A bill reads dead only when its session's entry was read twice, rests on a primary source (the legislature, the constitution, a statute or NCSL), and its death date has passed, and when LegiScan does not flag the session as still open. A bill that passed both chambers before adjournment reads "awaiting final action", never dead. Anything short of that reads "unconfirmed" with the reason. The weekly LegiScan feed records LegiScan's own `sine_die`, `prefile` and `prior` flags for each session it reads at no extra query. For a state whose calendar says bills have died while LegiScan has not yet flagged that session, it reads LegiScan's session list once (at most once a month per state, capped per run in the calendar).

Three watched upstreams (`moratorium_nation_upstream` and the Sabin web database's two exports) are fetched for change detection only: when one changes, the run summary says which refresh stage to run. The operations summary (`data/processed/operations_summary.md`, "Live intake and fetched sources") lists, per source, the requests made, when its content last changed, its last error, and what became of its leads.

**Triage.** A lead changes nothing anyone reads: `promote_reviewed.py` never promotes it however complete it is, and the county reports and the public dashboard count only `pending` candidates. A reviewer reads the lead and sets `review_status` to `pending` when it is on topic and placed (it then counts as a candidate awaiting review for its county), or to `rejected`. From there it is an ordinary queue row: it promotes once its fields are complete and its source has been opened or archived. A lead's `reviewer_notes` say how it was found, how it was placed and why, and what `parse.py` blanked: it forces `lead` and `snippet` and blanks any value outside the vocabulary the promotion and the build accept, whatever the extractor returned. In Claude Code, `/triage-leads` (`.claude/commands/triage-leads.md`) runs this triage.

**Dedupe** (data-center-map's harvester checked only its cleaned feed and re-promoted the same articles nightly: 4,099 duplicate rows in four days). `parse.py` checks every candidate against everything that could already hold it before queueing it: the same entity and source document in the queue (any `review_status`) or a seed is dropped; a document already cited anywhere as evidence (a seed's primary, ordinance, group or case source, an outcome resolution, restriction source, group candidate, place override or case candidate) is dropped; a news headline already queued (one story syndicated on many mastheads) is dropped; click-tracking parameters are ignored throughout. The same entity, state and name (a project's or case's own name; a restriction's place, with a technology in common) under another URL is queued with "possible duplicate of <that row's id>" in `reviewer_notes` for a reviewer to merge or reject.

**The rules every extractor keeps.** It writes nothing (`tests/test_news_intake.py` checks every module in `scripts/extractors/` and `parse.py` with the layer audit's AST walk, and that no seed lists either as a writer); it sets `access` to `snippet`; it fills `status`, `mechanisms` and `severity_score` only with exact vocabulary the source states outright, or leaves them blank; and every candidate then goes through the same gates as a hand-entered row: triage, `access` (a snippet never promotes), a required status, `source_kind` (a news URL locates an instrument but never verifies it), and the QC gate. Each extractor is tested offline on trimmed real responses in `tests/fixtures/intake/`, and the intake workflow runs those tests before it fetches anything.

---

## Cost layer (internal)

The cost layer prices the schedule of a solar, wind or battery storage project at published rates. It is ported from the cost ledger in `pricephillips/data-center-map` (spec 025) and follows its rules: every figure is a low-high range, every rate comes from `config/cost_anchors.json` with its source URL and a date by which it must be re-verified, and no figure is described as the effect of opposition. This data cannot identify how much of a delay is the effect of opposition, so the layer prices a project's observed span, whatever its reason, and makes no comparison with any other project. Every output is internal: no page, report or headline figure reads `data/cost/`.

```bash
python scripts/cost_ledger.py
python scripts/cost_cfo.py
```

`scripts/cost_ledger.py` writes `data/cost/cost_ledger.csv`, one row per contested project. A row either prices the project's observed span or gives the reason it is withheld (`withheld_reason`); `data/cost/cost_methodology.md` gives every formula and the ledger's counts.

- The span starts at the project's first interconnection request when its Queued Up match is `strong` (`data/reference/queue_matches.csv`), else at a day- or month-precision date in `event_date_text`. It ends at `resolution_date` for a project with a confirmed outcome (`request_to_decision`), or at the run date for a pending one (`accrued_to_date`, so the full span is at least that long). A month-precision date widens the range; a row with a year-only date is withheld.
- The capital basis is the technology's per-MW anchor times a stated MW: the record's `capacity_mw`, else the strongly matched federal plant inventory entry's, else the strongly matched queue request's. MW is never imputed.
- Components: for a project that is built, construction-cost escalation over the span and the economic cost of deferral (the present value given up when the project's net revenue, after fixed operation and maintenance costs, starts later); a `blocked_confirmed` project, which is never built and never earns, carries development capital at risk only. Gross revenue deferred is reported as exposure and never added to a total.
- Offshore wind, transmission, geothermal and hydro are withheld as `technology_not_priced`. A record that lists more than one technology is priced on the first and flagged `hybrid_priced_on_primary`. A strong queue match that conflicts with the published outcome is withheld as `queue_match_conflict`.

`scripts/cost_cfo.py` turns the same anchors into unit costs that can be applied to any site: `data/cost/cost_rate_card.csv` (per technology and per MW: the cost of one month of slip, meaning a delay to the schedule; capital at risk if the project is blocked; and the federal tax credit at stake at its placed-in-service deadline), `data/cost/cost_scenarios.csv` (a 100 MW project slipping 3 to 24 months), `data/cost/cost_sensitivity.csv` (which anchor moves the delay cost most) and `data/cost/cost_brief.md`. The module multiplies no probability into any figure.

Before any figure leaves the company, re-verify every anchor against the publisher's current edition, and get Price's decision on quoting, as Price made one for the `pricephillips/data-center-map` rate card on 2026-10-27.

`.github/workflows/cost-layer.yml` runs both modules every Wednesday and commits `data/cost/` on main. A pending project's span runs to the run date, so the ledger changes each week even when no input does. While any anchor or credit deadline is past its re-verify-by date, the workflow keeps one issue labelled `cost-anchors` open that lists them, and closes it once none is stale. To see a changed anchor or outcome sooner, run both modules by hand or start the workflow from Actions.

## Relation to pricephillips/data-center-map

This repo is fully independent. It reuses the same pipeline pattern (CSV-first, static dashboards) but the domains are separate: data centers vs. renewable energy facilities. No code sharing is assumed.


