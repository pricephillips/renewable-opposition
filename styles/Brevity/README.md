# Brevity (Vale style)

Plain, short wording for client-facing text. It runs after the humanizer pass:
the humanizer makes text sound human, and this style makes it shorter. Generic,
with no client details (hard rule 1 of hawthorn-portal).

| Rule | Level | What it flags |
|---|---|---|
| `Wordiness` | warning | a wordy phrase with a shorter one that means the same ("in order to" to "to") |
| `Redundancy` | warning | a pair that says one thing twice ("past history") |
| `Filler` | warning | words that add nothing ("it is important to note that", "actually") |
| `SentenceLength` | suggestion | a sentence over 35 words; reported, never failed |

Brevity never drops a caveat, a source, a date or a number. Swaps that could
change a quantity or a hedge ("an estimated", "almost all", "a number of", "in
most cases") are left out on purpose, and no rule touches "about", "may",
"likely", "estimated" or "very" (a rating scale can need "very clear" beside
"clear").

Used by hawthorn-portal's copy gate (`ingest/copy_gate.py`), which runs it with
the Hawthorn style on every portal string: warnings fail, suggestions print as
notes.

## Sources and licenses

The rule lists were chosen and trimmed by hand from three open Vale packages.
Each keeps its license; the notices are in this folder.

- Microsoft style, `Wordiness.yml` and `SentenceLength.yml`: https://github.com/errata-ai/Microsoft, MIT (`LICENSE-Microsoft`).
- proselint, `Redundancy.yml` and `Needless.yml`: https://github.com/errata-ai/proselint, BSD-3-Clause (`LICENSE-proselint`), from proselint (https://github.com/amperser/proselint).
- write-good, `Weasel.yml` and `TooWordy.yml`: https://github.com/errata-ai/write-good, MIT (`LICENSE-write-good`).
