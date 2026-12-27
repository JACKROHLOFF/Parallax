---
title: The check for lost tests can't read the table that is committed for it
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
`compat/regressions.py x86_64 compat/results-x86_64.tsv NEW.tsv` compares.

## Actual
It stops at line 1: the table has four columns as `cycle.py` writes them, the reader wants five and a name with the processor.

## Evidence
- `compat/triage.py`, `read()`
- repair: `claude/discovery-audit`, commit 78afaf8a

## Reproduce
`cd compat && python3 regressions.py x86_64 results-x86_64.tsv results-x86_64.tsv` ends with ValueError on the base branch, with `needs_review: false` after the repair. No Darling needed.

## Affected
Every claim that no test was lost.

## Suggested repair
Commit 78afaf8a; compat's own 14 tests pass with it.

## Test result
2026-12-25, **confirmed**. Build: none needed: only the tools of the repository, base branch files of `claude/darling-bug-report` against `claude/discovery-audit` 89400f17.

Command: the one above, once on each branch. Base branch: `ValueError: results-x86_64.tsv:1 invalid or duplicate record`. With commit 78afaf8a: `needs_review: false`. **The repair works.**
