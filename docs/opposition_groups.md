# Opposition groups over time and by county

`scripts/opposition_groups.py` follows each local opposition group over time and lists the opposition groups on record in or next to each county (see Tiers). For a project, a county's rows show which groups are on record in or near that county, and since when. It is the renewables counterpart of the data center tracker in pricephillips/data-centers (`opposition_groups.py`, `docs/opposition_groups.md` there, added December 3, 2026). The code is this repository's own. Its output files (see Files) share the data center column format, so each repository can read the other's. The build (`build_seed_outputs.py`) writes them every time it runs. The script downloads nothing; it reads only files already in the repository.

## What a group is

A group is an entry in the group registry (`data/processed/group_registry.csv`, built by `scripts/group_registry.py`), with spelling variants of one group's name merged into one entry. Descriptions of people ("local residents") and government bodies (a town board, a county commission, a fiscal court) are left out: residents are not an organization, and government bodies decide rather than oppose.

A group counts only on a dated record with a source. The records come from three places:

- published contested projects that name the group and carry a `group_sources` URL;
- rows of `data/review/group_candidates.csv` whose source was opened or archived, with the county and date taken from the contested project they name;
- data center records from pricephillips/data-centers (`data/reference/data_center_events.csv`). A data center record about a whole state places no county.

A record with no date is not counted.

## Tiers

Each county row gives a group the tier that applies. Lower tier numbers are closer to the county. One tier is not available yet (see below).

| Tier | Name | Rule |
|---|---|---|
| 1 | Same county | A renewables group named on a record in the county. |
| 3 | Next door | A renewables group named on a record in a bordering county, including one across a state line. |
| 4 | Other development | A data center group named on a record in the county or a bordering county. Data centers are the only other kind of development recorded here. |

Tier 2 (a group that opposed the same developer elsewhere) is not available yet, because renewables records do not name the developer.

One group can have more than one row for a county. A row under a higher tier number stays beside a row under a lower one only when the higher-tier record came first. A later analysis can then see the farther tier until the closer one appears.

The `known_from` column in `data/processed/opposition_groups_county.csv` is the date of the first record that put the group in that tier, with its source. It is the first record that names the group, not the date the group was founded.

## Files

| File | One row per |
|---|---|
| `data/processed/opposition_group_activity.csv` | group and dated record, with its industry (`renewables` or `data_center`) |
| `data/processed/opposition_groups.csv` | group: first and last record, number of records, counties and states, industries |
| `data/processed/opposition_groups_county.csv` | county, group and tier |
| `data/processed/opposition_groups_state.csv` | state and group, for a renewables group in two or more counties of the state, or a group with a statewide record |
| `data/processed/opposition_groups_summary.json` | counts by tier |

The petition count and link columns are part of the shared format. They stay empty here because renewables records do not hold them yet.

## What the files do not say

No file holds an outcome, a count of decided projects or a success rate for a group. A listed group says nothing about how any project ended. The files say which groups are on record, where and when, with sources. They do not say that a group caused a decision.
