# Daily verification routine

A scheduled Claude Code routine runs this procedure every morning. It reads
the documents behind records that are not yet verified: the ordinance,
resolution or minutes behind a restriction, and the article or court record
behind a contested project's outcome. It opens one pull request per run, and
merging it is the only human step. Every row it writes carries the source URL,
how the source was seen, and a note saying what the document says, so each
row can be checked from the pull request.

Adapted from `pricephillips/data-center-map` `docs/research_routine.md`. The
evidence rules are this repository's own (README, "Counting and
verification"), and `.claude/commands/verify-evidence.md` holds the full
reading procedure this routine follows. The agents named below are defined in
`.claude/agents/`; `docs/AGENTS.md` says what each may see and write, and
their packets go in `.packets/verify-<date>/`, which is not committed.

## 0. Setup

Start from `main` of `pricephillips/renewable-opposition` on a new branch
named `claude/verify-<date>`:

```
git fetch origin && git checkout -B claude/verify-<date> origin/main
pip install -q -c requirements/ci.txt -r requirements.txt
python scripts/review_merge.py origin/claude/verify-<earlier date> ...
python scripts/build_seed_outputs.py && python scripts/verification_worklist.py
```

The third line stacks this run on the earlier ones. List the open pull
requests titled `Verification: <date>` and name their branches, oldest first;
when none is open, skip the line. The new branch then holds the earlier
batches, so step 1 skips the items they already read, and the new pull request
merges whether or not the earlier ones are merged first. When the pull request
list cannot be read, `python scripts/review_merge.py --pending --list` names
the verification branches whose log lines are not on `main`; leave out any
whose pull request was closed without merging. If the script stops on a
conflict, do not edit a row to get past it: start from `main` alone and put
the conflict at the top of the pull request description.

## 1. Take the batch

```
python scripts/verification_batch.py
```

This prints 20 restriction instruments and 5 contested-project outcomes:
instruments whose source is already located come first, then worklist order.
It skips anything logged in `data/review/verification_log.csv` in the last
14 days, so a source that could not be read yesterday does not take today's
slot.

### State bill leads

When `data/review/state_bill_leads.csv` has rows whose `review_status` is
`lead`, take up to 10 of them, oldest `first_seen` first, and run them
through `.claude/commands/review-state-bills.md` in the same run: a
`state-law-reader` drafts, a `blind-reviewer` reads the statute on its own,
and the `record-editor` writes what both agree on. Their rows go in the same
pull request. When the file is missing or has no leads, skip this.

## 2. Read each item (the drafting agent)

For each item, write its card
(`python scripts/review_packets.py card <restriction|outcome> <key>`) and start
an `instrument-reader` (restrictions) or `outcome-reader` (outcomes) with it.
The reader follows `.claude/commands/verify-evidence.md`, section 2:

- Find the instrument itself (or the adopting minutes) for a restriction, or
  a news article or court record that states the outcome for a project.
  Official government sites, the county's code publisher, the Internet
  Archive copy of either, and state agency mirrors are all acceptable.
- Read it. Compare it with the published record field by field.
- Write a draft packet: the document, `access` `opened` or `archived`, the
  operative text quoted, each field compared, and the verdict (`confirmed` or
  `contradicts`) or the outcome the source supports.
  `python scripts/review_packets.py check` refuses a packet that claims a
  reading it does not show.

A source that cannot be opened is not read. If a host refuses the request,
try the Internet Archive copy or an official mirror; if none can be opened,
record the item as `not_read` in the log with each URL tried and move on.
Never treat search-result text as a reading, and never mark `access`
`opened` for a page that was not opened in this session.

## 3. Second reading (a separate reviewing agent)

Give each draft that read its document to a `blind-reviewer`, with only
the blind card (`python scripts/review_packets.py blind <card> <draft>`): the
published record, the source URL and the names of the fields the drafter
compared, never the drafter's conclusion or what it found in them. Its lane
keeps it away from the draft packets and `data/review/`. The reviewer opens
the source itself and writes a review packet of the same shape.
`python scripts/review_packets.py reconcile <card> <draft> <review>` compares
the two:

- `written`: the `record-editor` appends the row it prints (`--row`),
  signed `<drafter signature> + <reviewer signature>`.
- `disputed`: send the drafter the reviewer's packet once; if they still
  disagree, write nothing and log the item as `disputed` with both readings.

## 4. Log every attempt

The `record-editor` appends one line per item to
`data/review/verification_log.csv` (`date,queue,key,outcome,note`), as
`reconcile --log` prints it. `queue` is `restriction` or `outcome`, `key`
is the instrument id or source record id, and `outcome` is one of:

- `written`: a row was written after both readings agreed.
- `not_read`: no copy could be opened; the note lists the URLs tried.
- `disputed`: the two readings disagreed; the note gives both.
- `nothing_found`: no instrument or outcome source could be found at all.

## 5. Client-view review

Sections 1 to 4 read sources one record at a time. This section reads the
result the way a client does: one county's whole renewables profile, as the
staff-only renewables pilot in the client portal shows it. It asks the
questions a skeptical client analyst asked of the pilot in November 2026,
which are kept in `config/reader_questions.json`. A question that the
profile leaves open becomes a fix in this run or an issue.

1. Pick the counties:

   ```
   python scripts/client_view_audit.py --pick 5
   ```

   It lists the most restrictive counties first (closed and severe tiers, by
   national rank) and skips any county read in the last 30 days
   (`data/review/client_view_log.csv`).
2. Start one `client-view-reviewer` per county, in parallel, with the FIPS
   code and the signature `agent:client-view-reviewer-N`. Each runs
   `python scripts/client_view_audit.py --county <fips>`, reads the profile
   against every question in the bank, and writes one findings packet.
3. Route each finding by its `route`:
   - `status` or `restriction`: the record is missing a fact a source can
     settle (an end date, the number of extensions, whether an ordinance is
     being drafted, whether the instrument is a ban or a pause). Add the
     instrument to this run's batch and work it through sections 2 to 4 with
     a `status` or `restriction` card. Take at most 5 such items a day, so
     the review never crowds out the main batch.
   - `issue`: the page or the score is at fault, not the record. Open a
     GitHub issue labelled `client-view`, or comment on the open one with the
     same finding code and county. The issue gives the county, the question,
     what the profile shows and the exact change the reviewer proposed.
4. The `record-editor` appends one line per county to
   `data/review/client_view_log.csv`
   (`date,county_fips,findings,issues,note`): the number of findings, the
   issue numbers opened or updated, and a short note.

When a client or Price asks a question the bank does not cover, add it to
`config/reader_questions.json` in the same pull request, worded so it names
no client and no county, with the check that answers it if one exists.

## 5b. County briefs

A county brief is the short plain-English summary at the top of a county page
(3 to 5 bullets) and the one or two sentences that open each section, which a
reader folds open or closed. `scripts/county_briefs.py` builds each county's
fact sheet from the published tables, and `scripts/brief_core.py` (shared with
data-centers, pinned by `config/brief_format.lock`) holds the format and the
check. A brief is shown only while the records it describes are unchanged, so
this section redrafts the counties whose records changed.

1. List the counties: `python scripts/county_briefs.py worklist` (at most
   `worklist.per_run` in `config/county_brief.json`). Skip this section when it
   prints nothing.
2. For each county, write its card: `python scripts/county_briefs.py card
   --fips <fips> > .packets/<run>/brief/<fips>.card.json`. Start one
   `brief-drafter` per county, in parallel, with the card and the signature
   `agent:brief-drafter-N`. Each writes `.packets/<run>/brief/<fips>.draft.json`.
3. Run the humanizer pass (CLAUDE.md, Written text) on each draft's `text`
   fields, keeping every number, name and fact id, and save the draft.
4. Write the blind card: `python scripts/county_briefs.py blind --draft
   .packets/<run>/brief/<fips>.draft.json`. Start a `blind-reviewer` on it with
   the signature `agent:blind-reviewer-N` (a different number from the
   drafter's). It writes `<fips>.review.json`.
5. A confirmed review: `python scripts/county_briefs.py accept --draft
   <draft> --review <review>`. It checks both packets and the brief against
   the county's current fact sheet (`brief_core.check`), then appends the
   brief to `data/review/county_briefs.jsonl`. A review that contradicts goes
   back to the drafter once with the reviewer's problems; a second
   contradiction leaves the county for the next run, noted in the pull
   request body.
6. `python scripts/county_briefs.py publish` writes
   `data/processed/county_briefs.json`, which the build also runs. The
   client builder reads it as the `county_briefs` layer.

## 5c. Development candidates

The development scout (`docs/development_scout.md`) lists candidate solar,
wind and battery storage projects, found in FAA filings and OpenStreetMap,
that no plant inventory holds. This section reads a few of them each day.

1. List the candidates: `python scripts/development_scout.py batch` (at most
   `per_run` in `config/development_scout.json`, skipping any candidate
   logged in the last `skip_days`). Skip this section when it prints
   nothing.
2. For each candidate, write its card: `python scripts/development_scout.py
   card <signal_id> > .packets/<run>/development/<slug>.card.json`. Start a
   `development-reader` with the card and the signature
   `agent:development-reader-N`. It writes `<slug>.draft.json`.
3. When the draft read a document, start a `blind-reviewer` on the same card
   with the signature `agent:blind-reviewer-N` (a different number from the
   drafter's). It writes `<slug>.review.json`.
4. The `record-editor` runs `python scripts/development_scout.py reconcile
   <draft> <review>`. It appends an agreed row to
   `data/review/development_resolutions.csv`, and a log line for every
   candidate (written, disputed, not_read or nothing_found) to
   `data/review/verification_log.csv`, as its instructions say.

## 5d. Undated rules

On November 30, 2026, 1,051 published instruments (1,062 rows) carried no
year: neither `date_enacted_iso` nor `date_text` names one, mostly NREL
ordinances. The Renewable Headwind
Model cannot place them in time, so a county with an undated severe rule
(severity 3 or 4) is left out of the model's at-risk counties
(`docs/model_program.md`, stage four). This section dates five a day, severe
rules first and those that touch more counties before others.

1. List them:

   ```
   python scripts/verification_batch.py --restrictions 0 --outcomes 0 --dates 5
   ```

   It skips any instrument logged in the last 14 days and any already in
   `data/review/date_resolutions.csv`.
2. For each one, write its card
   (`python scripts/review_packets.py card date <instrument_id>`) and start an
   `instrument-reader` with it. The reader looks for the instrument itself or
   the minutes that adopted it (`relation` `is` or `adopts`: an amendment,
   extension or repeal dates a later act, not the adoption) and returns
   `date_enacted`, the date the body adopted it, as precise as the document
   states it (YYYY, YYYY-MM or YYYY-MM-DD). The NREL row's `ordinance_url`
   is usually the county's current code, whose history note often gives the
   adoption date.
3. Give each draft that read its document to a `blind-reviewer`, as in
   section 3. `reconcile` writes the row when both dates agree as far as both
   go (2019-05 and 2019-05-02 agree, and the row keeps the more precise one);
   any other pair is disputed.
4. The `record-editor` appends the row to `data/review/date_resolutions.csv`
   and the log line (queue `date`) to `data/review/verification_log.csv`, as
   in section 4. The build lays each date on the instrument's undated rows
   (`resolutions.apply_date_resolutions`); it never replaces a date the
   source gave.

## 5e. Queue matches

`scripts/queue_matches.py` matches contested projects to their
interconnection requests in LBNL Queued Up. A match gives a project the dates
its requests entered the queue, were withdrawn or began operating, and those
dates bound when the project was proposed and decided (goal R3). The name,
county and capacity settle most matches. The rest go to
`data/review/queue_match_worklist.csv`: possible matches, and strong matches
whose requests contradict the published outcome. This section reads three a
day (`per_run` in `config/queue_matches.json`).

1. List them: `python scripts/queue_matches.py batch`. It skips any project
   logged in the last `skip_days`. Skip this section when it prints nothing.
2. For each one, write its card: `python scripts/queue_matches.py card <key>
   > .packets/<run>/queue_match/<slug>.card.json`. Start a
   `queue-match-reader` with the card and the signature
   `agent:queue-match-reader-N`. It writes `<slug>.draft.json`.
3. When the draft read a document, start a `blind-reviewer` on the same card
   with the signature `agent:blind-reviewer-N` (a different number from the
   drafter's). It writes `<slug>.review.json`.
4. The `record-editor` runs `python scripts/queue_matches.py reconcile
   <draft> <review>`. It appends an agreed row to
   `data/review/queue_match_resolutions.csv`, and a log line for every
   project (written, disputed, not_read or nothing_found) to
   `data/review/verification_log.csv`, as its instructions say.

The next build reruns the matcher. The requests both readings tied to the
project become a strong match, and the requests they ruled out are not
matched to that project again. A reading never changes an outcome. A strong
match that still contradicts the outcome puts the project near the top of
`data/review/outcome_worklist.csv` (`queue_conflict`), and the outcome half
of this routine reads it.

## 6. Validate and open the pull request

```
python scripts/review_lint.py --lane review
ruff check .
python -m pytest -q
python scripts/build_seed_outputs.py
python scripts/verification_worklist.py
python scripts/layer_audit.py
```

Commit only `data/review/restriction_sources.csv`,
`data/review/outcome_resolutions.csv`, `data/review/status_resolutions.csv`,
`data/review/date_resolutions.csv`, `data/review/verification_log.csv` and `data/review/client_view_log.csv`.
Restore every generated file
(`git checkout -- data/processed data/review/*_worklist.csv data/review/fips_misses.csv data/review/client_view_findings.csv`);
the Build dashboard data workflow regenerates them after the merge.

Then start the `qc-auditor` (run `verify-<date>`, lane `review`): it runs
these checks again on the committed branch, re-opens a sample of the sources
read, and reports. Fix every BLOCKER, commit, and audit again; push only on
PASS or PASS WITH WARNINGS.

No em dashes, LF line endings. Push the branch and open a pull request to
`main` titled `Verification: <date>`. Its description lists, at the top,
any source that contradicts the published record, then the earlier open
batches the branch carries (section 0), then each row written
(place, verdict or outcome, source URL), then the items not read with the
reason. If nothing was written, commit the log alone, so tomorrow's run
skips what failed today, and say so in the description.

Stop after the batch. Do not edit code, workflows or any other file.

## When batches wait unmerged

Every run appends to the end of the same three files, and git merges text by
line position, so two batches that were both cut from `main` conflict with
each other even when no row overlaps. From 2026-11-08 to 2026-11-10 three
batches waited this way. Each also re-read the items of the one before,
because its log was not on `main` yet. Section 0 now prevents both: each run
starts from `main` plus the open batches.

- Merging the newest `Verification: <date>` pull request merges every batch
  it carries, and GitHub marks the earlier pull requests merged. Merging them
  oldest first also works. Use a merge commit, not a squash, so the earlier
  branches stay ancestors of `main`.
- When `main` has moved under an open research branch and GitHub reports a
  conflict in a review file, run `python scripts/review_merge.py origin/main`
  on the branch and push. The next morning's run does the same for the open
  verification batches by stacking on them.
- `scripts/review_merge.py` merges the review files by key, not by line. A
  log keeps every line either side added. A keyed file keeps one row per key.
  When two batches each wrote a row for the same item and the rows reach the
  same verdict or outcome, the earlier row is kept and the later reading stays
  in the log. When they disagree, neither row is kept and a `disputed` line
  naming both readings goes into the log, as section 3 has it for two readings
  that disagree. Both sides changing the same existing row differently is a
  real conflict: the script stops and lists the rows.

## When the routine stops

The routine can fail without reading anything and still report success: from
2026-10-13 to 2026-10-19 its session could not push, so every run stopped
after a minute. The `Review pipeline freshness` workflow
(`.github/workflows/pipeline-freshness.yml`) checks daily at 13:37 UTC. When
more than 3 days pass with no new line in `data/review/verification_log.csv`
on `main` and no open `Verification: <date>` pull request, it opens the issue
"Review pipeline stale: no verification runs". The issue closes itself when a
run lands or opens its pull request.
