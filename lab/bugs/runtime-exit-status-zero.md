---
title: kevent says 0 for a helper that failed with 7
area: runtime
status: confirmed
certainty: measured
apps: 132
functions:
counted: upper bound, by imports of kevent (upper bound) among the 219 surveyed apps
duplicates:
---

## Expected
kevent(2): with NOTE_EXITSTATUS the data field holds the status as wait() gives it.

## Actual
kevent says 0 for a helper that failed with 7. What a person meets: a failed helper counts as a success.

Measured: 7 read as 0.

Where: `src/external/darlingserver/src/process.cpp:1775`.

## Evidence
Branch `claude/research-runtime`, folder `lab/runtime`: `kernel/contract.c`, number 19 of `FINDINGS.md`, results in `baseline/`.

## Reproduce
In that folder, with a Darling made by `lab.sh`: `python3 run.py kernel`, the lines with exit status. No windows, Swift, ARM or app needed.

## Affected
Apps that watch helpers by kqueue: a failed one counts as a success.

## Suggested repair
None yet. Still open in Darling's newest source (read on 2026-12-25, not built).

## Test result
2026-12-25, **confirmed**. Build: Darling c84a55145e with the 162 patches of unfinished/rebase-c84a55145e and factory/source 01 to 12, built by runtime/lab.sh (x86_64, command line half: no windows, Swift or WebKit); cloud container, 4 processors.

Command: `python3 run.py kernel` in `runtime/` (branch `claude/research-runtime`). Runs: 5 on this build today, the same questions wrong each time. What it printed:

```
BAD  proc/EXITSTATUS-note is 0, right: 67108864
BAD  proc/EXITSTATUS is 0, right: 7
```

## On the joined tree
2026-12-25, 23:30 to 23:59 UTC: **gone**. Build: joined + 07 to 10 (`combined-tree.sh` + `lanes.sh` of 0a504095; 07 to 10 are on `claude/repair-verdicts`), real Darling, x86_64, no windows. System questions wrong: 2 in the older build, 0 now.
