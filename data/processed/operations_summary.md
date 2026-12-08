# Operations summary

Generated 2026-12-08 by `scripts/operations_summary.py`. Every number counts rows another module wrote; check it against the file named in the key.

## Published

3213 renewables-only restriction instruments (1236 severe, 221 verified, 45 past their end date with no confirmed extension, 852 severe ones in states whose siting law limits local reach); 579 contested projects (197 confirmed); 39 cases.

Decided projects (events older than 90 days): 353, of which 230 blocked; confirmed outcomes only: 196, 99 blocked. Conditional on opposition being tracked; see headline_metrics.md.

## Held back

197 rows quarantined by the QC gate (`data/processed/qc_report.md` lists each with what releases it): 189 PRIMARY_SOURCE_CONTRADICTS, 8 SCOPE_DATA_CENTER_ONLY.

## Worklists

| Worklist | Rows | Notes |
|---|---:|---|
| outcome_worklist.csv | 362 | 121 overdue, 9 with decision language in their text, 0 with a located source |
| restriction_worklist.csv | 3073 | 51 lapsed, 275 sole severe in a county, 6 with a located source |
| negative_check_worklist.csv | 17 | 17 no check on record |
| adjacency_worklist.csv | 251 | neighbours of blocked projects not yet examined |
| fips_misses.csv | 62 | 50 several_counties, 9 not_a_2024_county, 3 not_in_lookup |

## Review and promotion

Queue: 63 promoted, 4 rejected, 6 confirmed, 2 pending, 4 awaiting_review, 240 lead. Case candidates: 230 (40 promoted, 8 started by a reviewer).

Promotion trail: 134 decisions from 2026-10-13 to 2026-12-04 (new or changed decisions only): 104 promoted, 16 held, 9 awaiting_review, 4 rejected, 1 unpublished.

| Date | File | Action | What | Reason |
|---|---|---|---|---|
| 2026-12-04 | queue.csv | promoted | NY Ellery |  |
| 2026-12-04 | queue.csv | promoted | NY Ellery |  |
| 2026-12-04 | queue.csv | promoted | NY Ellery |  |
| 2026-12-04 | queue.csv | promoted | NY Huntington |  |
| 2026-12-04 | queue.csv | promoted | NY Elba |  |
| 2026-12-03 | queue.csv | promoted | VA City of Chesapeake |  |
| 2026-12-03 | queue.csv | promoted | VA City of Chesapeake |  |
| 2026-12-03 | queue.csv | promoted | UT Emery County |  |

## What checking found

Reviewers' verdicts on primary sources, by the source family of the instrument checked (`data/review/restriction_sources.csv`). A reliability measured on what was checked, never extrapolated to the rows nobody has read.

| Source family | Instruments checked | Confirmed | Contradicted | Opened | Archived | Snippet |
|---|---:|---:|---:|---:|---:|---:|
| Moratorium Nation | 76 | 48 | 28 | 72 | 4 | 0 |
| NREL | 212 | 110 | 102 | 210 | 2 | 0 |
| Sabin | 60 | 23 | 37 | 60 | 0 | 0 |
| review queue | 1 | 0 | 1 | 1 | 0 | 0 |

Outcome resolutions: 206 (95 blocked_confirmed, 95 advanced_confirmed, 14 pending, 2 restricted_conditional; by access 7 archived, 199 opened).

## Live intake and fetched sources

Per source in `data/raw/manifest.csv`: requests made, new content stored, unchanged and failed; when the content last changed; leads parse.py queued (`data/raw/parse_state.csv`) and what review made of them in the queue. A lead is never published until a reviewer triages it.

| Source | Requests | Stored | Unchanged | Failed | Last fetch | Last changed | Leads queued | Queue now |
|---|---:|---:|---:|---:|---|---|---:|---|
| courtlistener_renewables | 8 | 8 | 0 | 0 | 2026-12-08 | 2026-12-08 | 11 | 11 lead |
| gdelt_renewable_news | 35 | 14 | 0 | 21 | 2026-12-08 | 2026-12-02 | 22 | 22 lead |
| legistar_renewable_matters | 88 | 14 | 61 | 13 | 2026-12-08 | 2026-12-02 | 50 | 50 lead |
| moratorium_nation_upstream | 8 | 3 | 4 | 1 | 2026-12-08 | 2026-11-17 |  |  |
| nrel_solar_ordinances_2025 | 1 | 1 | 0 | 0 | 2026-10-09 | 2026-10-09 |  |  |
| nrel_wind_ordinances_2025 | 1 | 1 | 0 | 0 | 2026-10-09 | 2026-10-09 |  |  |
| ny_dos_local_laws | 5 | 5 | 0 | 0 | 2026-12-08 | 2026-12-08 | 149 | 149 lead |
| ny_ores_permit_applications | 8 | 7 | 1 | 0 | 2026-12-08 | 2026-12-08 | 8 | 8 lead |
| sabin_2026_09_landing_html | 1 | 1 | 0 | 0 | 2026-10-09 | 2026-10-09 |  |  |
| sabin_2026_09_projects_csv | 2 | 1 | 1 | 0 | 2026-10-09 | 2026-10-09 |  |  |
| sabin_2026_09_report_html | 2 | 2 | 0 | 0 | 2026-10-09 | 2026-10-09 |  |  |
| sabin_2026_09_report_pdf | 2 | 0 | 0 | 2 | 2026-10-09 |  |  |  |
| sabin_2026_09_restrictions_csv | 2 | 1 | 1 | 0 | 2026-10-09 | 2026-10-09 |  |  |
| sabin_web_database_projects | 8 | 1 | 7 | 0 | 2026-12-08 | 2026-10-13 |  |  |
| sabin_web_database_restrictions | 8 | 2 | 6 | 0 | 2026-12-08 | 2026-11-03 |  |  |

Last error by source: gdelt_renewable_news (2026-12-08: 429 Client Error: Too Many Requests for url: https://api.gdeltproject.org/api/v2/doc/doc?query=%28%22solar+farm%22+OR+%22solar+project%22+OR+%22wind+farm%22+OR+); legistar_renewable_matters (2026-12-08: 403 Client Error: Forbidden for url: https://webapi.legistar.com/v1/dane/matters?%24filter=substringof%28%27solar%27%2CMatterTitle%29+or+substringof%28%27photov); moratorium_nation_upstream (2026-10-13: 403 Client Error: Forbidden for url: https://api.github.com/repos/mjbommar/moratorium-data-2026/commits?path=data/moratorium_inventory.csv&per_page=1); sabin_2026_09_report_pdf (2026-10-09: 403 Client Error: Forbidden for url: https://scholarship.law.columbia.edu/cgi/viewcontent.cgi?article=1281&context=sabin_climate_change).

## History and archive

237 snapshot rows over 5 published files; 30 headline changes recorded (2026-09-29 to 2026-12-04). Sources: 96, of which 58 have an Internet Archive snapshot.
