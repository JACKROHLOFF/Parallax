---
title: A test that begins to fail on a Retina screen stays `ok`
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
A pass at the second try is told apart from a pass.

## Actual
What fails at scale 2 is run again at scale 1 and written down as `ok`; `compare` sees no change. docs/DARLING-NOTES.md:325 tells of 23 of 27 such tests.

## Evidence
- `mac-suite/tools/alltests.py`, `run()`
- Branch `claude/discovery-audit`, folder `lab/discovery-audit`: `findings_tests.py`, tests-second-screen, runs the real code with made-up results

## Reproduce
`python3 -B findings_tests.py` on that branch. No Darling needed.

## Affected
The owner's screen is Retina: a fault there is the one that counts.

## Suggested repair
Write `ok@1` and let `compare` and `cycle.py` take ok -> ok@1 for a loss.

## Test result
2026-12-25, **confirmed**. Build: none needed: only the tools of the repository, base branch files of `claude/darling-bug-report` against `claude/discovery-audit` 89400f17.

Command: `python3 -B findings_tests.py`, once, on made-up results: "fails on Retina, passes at scale 1" is written down as `ok`. With real screens it wasn't tried.
