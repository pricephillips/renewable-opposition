# Trigger backtest

This page explains `scripts/trigger_backtest.py`. The script tests early signs (triggers) against a county's first severe local rule on solar, wind or storage. A severe rule is a moratorium, a ban or a severity 3 standard, and it is the event the Renewable Headwind Score forecasts. The design comes from data-centers' `trigger_backtest.py`. It was fixed in `config/trigger_backtest_registration.json` on December 9, 2026, before the first run. The results are internal (`data/model/trigger_backtest.md`). Nothing here reaches a page or a client.

## How it works

The unit is a county-year. Most renewables rules carry a year and not a day, so the unit is a year and not the month that data-centers uses. A county is at risk in a year when no severe rule is dated before that year and none is on record without a year. The outcome is a first severe rule in that year. Each trigger reads only records dated in earlier years.

For each trigger, the script reports how often the outcome followed when the trigger was on (the hit rate), and how often it followed when the trigger was off (the base rate). The rate ratio compares the two within each year and state, so a trigger gets no credit for the general level of its state or year. A state-level trigger is compared within each year only. The 90% interval of the ratio comes from resampling whole counties. The report also gives recall (the share of first severe rules that the trigger came before) and the ratio in the earlier and later halves of the years. It also gives the ratio among covered counties (those with any local record), because in a county with no record a zero can mean that no source looked.

Each trigger gets a grade. A means a strong record: at least 20 hits, a lower bound above 1, and a ratio above 1 in both halves and among covered counties. B means some record. C means a ratio above 1 whose interval reaches 1. D means no sign.

## First run (December 9, 2026)

The frame held 30,617 at-risk county-years from 2015 to 2025, with 349 first severe rules. Three triggers graded A: a severe rule elsewhere in the state in the last year, any interconnection request in the county in the last year, and a request of 300 MW or more. A bordering county's severe rule in the last year graded B. Its ratio was below 1 among covered counties. Contested projects and strong tactics had ratios near 2, but too few hits to rule out 1 (C). A local siting standard showed no difference (a ratio of 1.0). Named groups had 2 hits (D).

A state siting law and a pending county moratorium are not tested. The record has no effective dates for state laws yet, and it keeps a restriction's current status only.

## What the rates do not say

Every rate is a past association. It says what tended to follow, never what caused it. The record grew sharply in 2025 and 2026, so a recent trigger partly marks a county that the sources now reach. A record dated before a year may have been found later.

## Adding a trigger

A trigger is one entry in the registration, with an id that the script knows (`CONDITIONS` in the script). A new kind of trigger needs its condition added to the script and a dated amendment in the registration.
