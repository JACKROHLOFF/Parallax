---
title: Nothing in the colour, font, spelling and print panels works as on macOS
area: lead
status: new
certainty: measured
apps: 62
functions: 1635
counted: counted in macOS's explorer recordings; a lower bound, since every app has these panels
needs: windows, apps
duplicates:
---

## Expected
The panels hold macOS's controls, and choosing something in them reaches the app.

## Actual
0 of 130, 0 of 118 (ARM) and 0 of 217 (Intel) recorded functions inside these panels do the same; 6 of 255 in the newest run (`fun-5`).

## Evidence
- `farm/results/functions-un-1b-arm.txt`, `functions-un-2-arm.txt`, `functions-fun-2.txt`, second line of each
- `STRATEGY.md`, `fun-5`
- counts: branch `claude/compat-research`, `lab/research/`manifest.json`, `system-panels`

## Reproduce
`research/families/families.py only 'in the colour panel' 4 > only.json` (also font, spelling, print, substitutions), one app is enough for each. Needs windows.

## Affected
Every app with text or colours. 62 recorded apps go into the panels.

## Suggested repair
The print panel is new since 25 December, 16:00 UTC. The lane `panels` of branch `claude/darling-parallel` (`parallel/LANES.md`) has the colour, spelling and font panels: test, don't repair twice. Its six patches are on `claude/darling-parallel` (`parallel/MERGE.md`, 25 December evening); by that file only the About panel's own test passes so far, and none was tried in a real Darling.

## Test result
