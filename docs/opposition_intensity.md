# Opposition intensity: how many people take part

This page explains `data/processed/opposition_intensity.csv`, which `scripts/opposition_intensity.py` writes on every build. Each row is one count of people taking part in local opposition to solar, wind or storage. Price asked on December 8, 2026 for more forms of opposition that can be counted. The design comes from data-centers' `opposition_intensity.py`, and the kinds of count keep its names, so either repository can read the other's file.

## What is counted

The published records already report the size of opposition in their own text. The script reads the description and long description of every contested project and local restriction, and the petition signature column of the group activity file. It writes one row per count, with the phrase quoted word for word and the record's source URL.

| Kind | What it counts |
|---|---|
| `turnout` | people at a meeting, hearing or town hall |
| `rally` | people at a protest, march or rally |
| `speakers` | people who spoke or signed up to speak |
| `comments` | written or public comments, letters or emails |
| `petition_signatures` | signatures gathered, never the number a petition needed |
| `group_members` | members or followers of an opposition group |

The `bound` column says how exact a count is: `exact`, `at_least` ("over 150"), `at_most`, `about` ("approximately 50") or `vague`. A vague count ("dozens", "hundreds") gets a fixed stand-in value (24 or 200), so leave it out when you need exact counts. A count repeated in the long description is kept once. A count of a public body's own members, and the number of signatures a petition needed, are not counted.

On December 9, 2026 the file held 56 counts. Of these, 31 were petition signatures on contested projects.

## What the file does not say

A count is only what the record's text says, and that text comes from the record's source. A project with no count may still have drawn a crowd that no source reported. A large turnout does not make a body restrict or block anything. Nothing here enters a score.
