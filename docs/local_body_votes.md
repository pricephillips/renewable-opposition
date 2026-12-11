# Local body votes: how county boards, councils and planning commissions voted

This page explains `data/processed/local_body_votes.csv`, which `scripts/local_body_votes.py` writes on every build. Each row is one vote by a local body on solar, wind or battery storage: a county board, a city, town or township council, or a planning or zoning commission. Price asked on December 8, 2026 for more forms of opposition that can be counted. The design comes from the body vote half of data-centers' `local_official_positions.py` (registered there on December 10, 2026). The codes for direction, body class and date basis keep its names, so either repository can read the other's file.

## What is recorded

The published records already say how local bodies voted ("the Board of Supervisors voted 4-1 to deny the conditional use permit"). The script reads the description and long description of every contested project and local restriction. It writes one row per vote, with the sentence quoted word for word and the record's source URL. A vote repeated in the long description is kept once.

| Column | What it holds |
|---|---|
| `body`, `body_class` | the body named in the sentence, and its class: `county_government`, `municipal`, `advisory` (planning or zoning commission, board of zoning appeals) or `other` (no local body could be named) |
| `votes_for`, `votes_against`, `unanimous`, `split` | the tally; a unanimous vote with no tally has `votes_for` empty and `votes_against` 0 |
| `direction` | `restrict` (moved to stop or pause the facility), `regulate` (set rules without stopping it), `advance` (moved it forward), `procedural` (tabled, postponed, hearing set) or `unclear` |
| `recommendation` | 1 when the vote was a recommendation to another body |
| `act_date`, `date_basis` | the day of the vote: from the sentence (`sentence_day`), the last day of a month the sentence names (`sentence_month_end`), or the record's own date (`record_date`) |

The direction is read from the vote's own clause. A date that names an end or a later step ("until", "effective", "expires", "as of") is not taken as the day of the vote. Votes by state bodies (siting boards, utility commissions, courts, legislatures) are left out.

On December 11, 2026 the file held 214 votes in 117 counties and 38 states. Of these, 127 were `restrict`, 30 `advance`, 23 `regulate`, 12 `procedural` and 22 `unclear`, and 57 were split votes.

## How good the coding is

A hand check of 30 directional rows (seed 7) found 6 with a wrong direction or date. Three patterns were then fixed: a motion to approve that failed, a vote that granted more time, and an approval that disregarded a recommendation to deny. That leaves 3 known errors in the sample (two dates and one direction), about 10 percent. Filter on `body_class` other than `other` and on `direction` other than `unclear` when a count needs the surest rows.

## What the file does not say

Left out on purpose:

- Named officials' own acts (a dissent, a motion, a quote). data-centers keeps those internal, and this repository is public.
- State legislators' roll calls by county. This repository holds no roll calls yet.

A vote is recorded only where a record's text reports it, so a county with no row may still have voted. A vote does not by itself make a county restrict or a project fail. Nothing here enters a score.
