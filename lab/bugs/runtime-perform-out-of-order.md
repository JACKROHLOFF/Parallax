---
title: Calls handed to the main thread run in the wrong order
area: runtime
status: confirmed
certainty: measured
apps: 97
functions:
counted: upper bound, by imports of performSelectorOnMainThread among the 219 surveyed apps
duplicates:
---

## Expected
Apple's documentation: performSelectorOnMainThread: queues its calls, several from one thread are performed in their order.

## Actual
Calls handed to the main thread run in the wrong order. What a person meets: a window shows an older state last (hypothesis). Where it says hypothesis, no app was seen to do it.

Measured: queue_storm 5 of 5; repaired 0 of 7.

Where: `src/external/foundation/src/NSThread.m:501`.

## Evidence
Branch `claude/research-runtime`, folder `lab/runtime`: `stress/queue_storm.m`, number 13 of `FINDINGS.md`, results in `baseline/`.

## Reproduce
In that folder, with a Darling made by `lab.sh`: `python3 run.py stress queue_storm -n 5` (30 to 60 s a run). No windows, Swift, ARM or app needed.

## Affected
Apps that hand progress and results to their windows this way.

## Suggested repair
`runtime/stress/proposed.patch` on `claude/research-runtime`: built and tried here, its program passes; nobody has reviewed it. Still open in Darling's newest source (read on 2026-12-25, not built).

## Test result
2026-12-25, **confirmed**. Build: Darling c84a55145e with the 162 patches of unfinished/rebase-c84a55145e and factory/source 01 to 12, built by runtime/lab.sh (x86_64, command line half: no windows, Swift or WebKit); cloud container, 4 processors.

Command: `python3 run.py stress queue_storm -n 5` in `runtime/` (branch `claude/research-runtime`). What it printed, failed runs of all runs:

```
queue_storm            5 of 5 failed  BAD  perform-order 20 for 19; BAD  perform-order 21 for 20
```

A run without the line `END` counts as failed: it crashed ("no end", code 138 or 139 is a crash) or stood still for 20 seconds.

## On the joined tree
2026-12-25, 23:30 to 23:59 UTC: **gone**. Build: joined (`combined-tree.sh` + `lanes.sh` of 0a504095; 07 to 10 are on `claude/repair-verdicts`), real Darling, x86_64, no windows. Queue_storm: 3 of 3 without the lanes, 0 of 3 joined, 0 of 3 with 07 and 08.
