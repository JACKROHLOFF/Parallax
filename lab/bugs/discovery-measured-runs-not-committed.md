---
title: None of the numbers 20.3 to 43.8 % can be computed again from the repository
area: discovery
status: confirmed
certainty: measured
apps: 
functions: 
counted: 
needs: nothing
duplicates:
---

## Expected
A run behind a quoted number is in `farm/results`.

## Actual
The runs fun-0 to fun-5 and un-1, un-2 aren't there, only text reports of some. So no later run can be held against them function by function.

## Evidence
Branch `claude/discovery-audit`, folder `lab/discovery-audit`: `health.py`, the line `explored_runs`

## Reproduce
`python3 -B health.py`. No Darling needed.

## Affected
Losses between two runs go unseen: `ratchet.py` on that branch finds them once two runs are there.

## Suggested repair
Pack each measured run (`farm/results/TAG.tar.xz`), at best with SEAM=2.

## Test result
2026-12-25, **confirmed**. Build: none needed: only the tools of the repository, base branch files of `claude/darling-bug-report` against `claude/discovery-audit` 89400f17.

Command: `python3 -B health.py`, once: `BROKEN explored_runs ... none: 20.3 % and 21.0 % can't be computed again from the repository`.
