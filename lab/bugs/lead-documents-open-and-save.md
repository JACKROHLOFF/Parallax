---
title: Documents rarely open and are almost never saved
area: lead
status: new
certainty: measured
apps: 132
functions: 667
counted: counted in macOS's explorer recordings; seen failing here in the runs below
needs: windows, apps
duplicates:
---

## Expected
A document opens, can be changed, saved, closed and opened again.

## Actual
0 of 9 apps open their document on ARM (`arm-1`), 3 of 12 on Intel (`c84a-4`), none of them saves one. A later run on Intel, whose results aren't in the repository, saved 2. Part of it may be the lab (a guess): an app whose picture can't be read counts as not opened.

## Evidence
- `farm.py report` on `farm/results/arm-1.tar.xz` and `c84a-4.tar.xz`
- `docs/DARLING-NOTES.md` (run `c87`)
- counts: branch `claude/compat-research`, `lab/research/`manifest.json`, `documents`

## Reproduce
`research/families/families.py only documents 20 > only.json`, then farm.py with it. Look at the pictures before believing 'not opened'. Needs windows and the apps.

## Affected
Every editor. Without it no work can be kept.

## Suggested repair
Unknown until one app has been followed from Open to the window. The files agent looks at file operations: compare first.

## Test result
