---
title: Clocks, timers and counters jump about, because the font for digits is the ordinary one
area: ui
status: new
certainty: measured
apps: 118
functions:
counted: by selectors: of 219 surveyed apps, those that send monospacedDigitSystemFontOfSize:weight:
needs: nothing
duplicates:
---

## Expected
All digits of this font have one width, so 11:11 is as wide as 00:00 and nothing moves (NSFont documentation).

## Actual
`NSFont.m` line 372 returns the ordinary system font; its comment says that no other is available. How much it shows depends on the font that Linux gives: one whose digits have one width anyway hides the fault. Read in source.

## Evidence
The scan `ui-research/constants_nobody_reads.py` found the feature keys unread. Source: the merged tree of `claude/clever-clarke-vs4j2n` at 66300ecc (`research/forecast/get_tree.sh` of `claude/compat-research` makes it), paths below `src/external/cocotron/AppKit/`. Counted in `compat/demand/needs-2026-12-24.tar.xz`. Nothing was run in Darling by this agent.

## Reproduce
Look at any running timer in a menu bar app. Test: branch `claude/ui-research-vs4j2n`, `lab/ui-research/tests/appkit-font-digits-and-features.m`, no windows needed; its NOTE line says whether the host's font hides the fault.

## Affected
Timers, players, clocks, meters and counts in menu bar items; there each change of width moves all neighbours.

## Suggested repair
Without a shaping engine: take each digit's `tnum` form from the font's GSUB table (single substitution) when the font has one; else give all ten digits the widest one's advance and centre them. Both can live in the font object, so that AppKit and Core Text agree. See `ui-font-features-ignored`.

## Test result
