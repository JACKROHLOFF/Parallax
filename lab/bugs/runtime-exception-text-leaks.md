---
title: Every exception raised with a format leaves its text behind
area: runtime
status: confirmed
certainty: measured
apps: 130
functions:
counted: upper bound, by imports of NSException among the 219 surveyed apps
duplicates:
---

## Expected
+[NSException raise:format:] hands its text to the exception, which goes with its pool.

## Actual
Every exception raised with a format leaves its text behind. What a person meets: small.

Measured: 1 block an exception; repaired 0.

Where: `src/external/corefoundation/NSException.m:115, :127`.

## Evidence
Branch `claude/research-runtime`, folder `lab/runtime`: `soak/soak.m exception`, number 23 of `FINDINGS.md`, results in `baseline/`.

## Reproduce
In that folder, with a Darling made by `lab.sh`: `python3 soak/soak.py run OUT.json exception`. No windows, Swift, ARM or app needed.

## Affected
Small.

## Suggested repair
`runtime/soak/proposed.patch` on `claude/research-runtime`: built and tried here, its program passes; nobody has reviewed it. Still open in Darling's newest source (read on 2026-12-25, not built).

## Test result
2026-12-25, **confirmed**. Build: Darling c84a55145e with the 162 patches of unfinished/rebase-c84a55145e and factory/source 01 to 12, built by runtime/lab.sh (x86_64, command line half: no windows, Swift or WebKit); cloud container, 4 processors.

Command: `python3 soak/soak.py run OUT.json exception` in `runtime/` (branch `claude/research-runtime`). Each operation runs in two or three lengths (from 1,000 or 2,000 rounds up); what stays must grow with them. What is left for each 1,000 rounds:

```
exception               46.0 us  resident-KB 117.3
```

## On the joined tree
2026-12-25, 23:30 to 23:59 UTC: **gone**. Build: joined + 07 to 10 (`combined-tree.sh` + `lanes.sh` of 0a504095; 07 to 10 are on `claude/repair-verdicts`), real Darling, x86_64, no windows. Exception: nothing left.
