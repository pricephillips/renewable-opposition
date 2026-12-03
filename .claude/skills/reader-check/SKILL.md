---
name: reader-check
description: Reader check (plain logic). Use after the humanizer pass and before the brevity check on any text a client or the public reads (portal pages and section strings, county briefs, emails and alert wording, analyst notes, chart captions, client reports and briefs), and when Price asks whether a page "makes sense", "reads clearly" or "would a client get this". A fresh reviewer reads the text as a busy non-expert executive, flags every place the logic or meaning trips them, and proposes a rewrite for each; the session applies them under the humanizer's guards.
---

# Reader check (plain logic)

The humanizer makes text sound human. The brevity check makes it shorter.
Neither asks whether a reader with no context can follow it. This check does:
does each sentence follow, is each comparison true, does each number say which
way is worse and what it means, is each term defined, and does each section
answer "so what?". Price asked for it on 2026-12-03 ("where people can
understand the text on the page easier").

Order for every covered text: **humanizer, then reader check, then brevity.**
The reader check may add a few words (a definition, a direction); brevity runs
after it and trims what is left.

The same skill is in hawthorn-portal, data-centers and weekly-reports. Keep the
three copies the same.

## Covered

The same text the humanizer pass covers as client-facing or public copy and
reports (CLAUDE.md, Written text): page and section strings, county briefs,
email templates and subjects, alert wording, analyst notes, chart titles and
captions, client reports, case studies, briefs and scorecards, and written
reports for Price. New and changed text only, unless Price asks for a sweep.

Not covered: pull request bodies, commit messages, end-of-pass reports and
chat replies (Communicating clearly covers those), code, and data values.
Text a script fills at run time is checked at its template, branch by branch
(see step 2).

## Steps

1. **Collect the text as the reader sees it.** For a report, the humanized
   draft. For portal or email strings, the rendered wording, not the source:
   write each string out with its placeholders filled with realistic values
   from the pilot bundle or a fixture, one line per variant. Save it to the
   scratchpad as `reader_input.md`, each line tagged with its source
   (`file:line` or section heading).
2. **List the edge values for each template.** For every placeholder that is a
   number or a list, add the variants a reader can actually see: 0, 1 (singular
   wording), a tie or equal values, missing or "not reported", the largest
   value. A sentence that reads well at 7 and wrongly at 0 ("higher than the
   state" when both are 0) is a finding.
3. **Dispatch the `plain-reader` agent** (`.claude/agents/plain-reader.md`)
   with the path to `reader_input.md`, who the reader is (default: below), and
   any defined terms the page already explains (for the portal,
   `web/public/js/definitions.js`). Give it the text, not your opinion of the
   text, so its read is not anchored on yours. It returns a findings table.
4. **Apply the rewrites** that hold up, in the source (the template string, the
   brief JSON, the report). Apply them under the guards below. Where a finding
   needs a fact the text does not have (a "so what" that needs a new number or
   claim), do not invent it: fix the code so the fact is shown when the bundle
   has it, or list it for Price.
5. **Run the guards and the next checks.** The number, URL and outcome-code
   diff from CLAUDE.md (Written text) must print nothing. Then the brevity
   check and the repository's usual gates (the copy gate in hawthorn-portal,
   Vale and `leak_audit.py --tier blocking` in data-centers). A test that
   asserts the old wording is updated in the same change.
6. **Say what changed** in the pull request body or the report's cover note to
   Price: how many findings, how many applied, and any left for Price with the
   reason.

## The reader

Default persona: **a busy utility or developer executive** (a vice president
of site selection, government affairs or development). Smart, reads fast,
skims headings and the first sentence of each block, has no statistics
training, has never seen the code, the model or this project's words. Reads on
a phone between meetings. Wants to know: what is happening in this county,
how bad is it for a project, and what changed.

Price may name another reader (a county commissioner, Jared before a sales
call, a reporter). Use that one instead.

## What the reader trips on (the checklist)

| Kind | The reader stumbles when |
|---|---|
| `sequence` | A sentence uses an idea, name or number before the text has introduced it, or does not follow from the one before. |
| `comparison` | A comparison is false or empty at some value: "higher than" or "lower than" when either side is 0 or the two are equal; "more than" for a tie; a rank with no word on which end is worse ("ranks 12th": of how many, and is 1st the most or least risk?). |
| `number` | A number has no unit, no direction (is higher worse?), no comparison point, or no plain meaning. Percent, percentile, probability, points and a 0 to 100 score are mixed up or not named. |
| `term` | A term, abbreviation or code name is not defined on first use, or one thing has two names on the page (same word for the same thing every time). |
| `so_what` | A section or chart shows facts but never says, in one sentence from facts already on the page, what they mean for a project here. |
| `contradiction` | Two places disagree: a heading and its body, a label and its number, a summary and a section ("no restrictions" above a listed moratorium), singular wording with a plural count. |
| `jargon` | Insider or statistical words where a plain one exists ("calibrated", "covariate", "decile", "feature") without the parenthetical the copy rules require. |
| `empty_state` | The text for zero items, missing data or a county with no record reads as an error, blames the reader, or implies nothing happened when the data simply does not cover it. |

## Rewrite rules (these win over the reader's wishes)

- **Nothing new.** No new claim, number, opinion, recommendation or advice. A
  "so what" sentence restates what facts already on the page mean; it never
  adds a fact. If it cannot, the finding goes to Price.
- **Never causal.** "Counties with X also had Y", never "X drives Y" or "because
  of X" (portal hard rule 4, data-centers constitution). A forecast stays a
  prediction with its range.
- **Keep every hedge, caveat, source, date, number, URL, outcome code and
  defined label exactly.** The diff check proves it.
- **Keep the register.** Plain third person in client text; no first person,
  no flourish, no em dash.
- Prefer the smallest change that removes the stumble: add the direction ("higher
  means more local pushback"), name the comparison point, define the term in a
  short parenthetical, reorder two sentences, or branch the template so 0 and
  ties get their own wording.

## Output of the agent (what the session applies)

One Markdown table, most serious first, then a one-line count:

| # | Where | Reader sees | Kind | Why the reader stumbles | Rewrite |
|---|---|---|---|---|---|

Severity in the `#` column: **B** blocks understanding (a wrong comparison, a
contradiction, a number with no direction), **S** slows the reader, **N** a
nit. The session applies every B, applies S where the rewrite passes the
guards, and may skip N.
