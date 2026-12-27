---
title: 43 apps recorded function by function on macOS are compared with nothing
area: discovery
status: confirmed
certainty: measured
apps: 43
functions: 1747
counted: recorded functions that no comparison used
needs: nothing
duplicates:
---

## Expected
The recording that knows most about an app is used.

## Actual
`farm/against.py` `genuine()` let the last file name win. `macos-27.3.1.tar.xz` hides `explore-1.tar.xz`: 1,747 recorded functions.

## Evidence
- Branch `claude/discovery-audit`, folder `lab/discovery-audit`: `health.py`, the line `packs`
- repair: commit 78afaf8a, proven there on the saved recordings; also in `claude/compat-research`'s report

## Reproduce
`python3 -B health.py` on `claude/discovery-audit` says ok; with the base branch's `farm/against.py` in its place it says BROKEN, 43 apps. No Darling needed.

## Affected
`farm/functions.py`, `against.py` and `unlock.py` for the usual sample of 90 apps.

## Suggested repair
Take commit 78afaf8a. Scores of those 90 apps from before and after can't be held against each other.

## Test result
2026-12-25, **confirmed**. Build: none needed: only the tools of the repository, base branch files of `claude/darling-bug-report` against `claude/discovery-audit` 89400f17.

Command: `python3 -B health.py` on `claude/discovery-audit`: `packs` ok, 0 apps lose functions. With the base branch's `farm/against.py` in its place: `BROKEN packs`. **The repair works.**
