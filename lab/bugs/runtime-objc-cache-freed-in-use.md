---
title: The Objective-C runtime frees a method cache while another thread reads it
area: runtime
status: confirmed
certainty: measured
apps: 219
functions:
counted: upper bound, by imports of Objective-C among the 219 surveyed apps
duplicates:
---

## Expected
objc4's own source frees an old method cache only when no thread is inside objc_msgSend.

## Actual
The Objective-C runtime frees a method cache while another thread reads it. What a person meets: rare crash in objc_msgSend in any busy app.

Measured: objc_race crashes in 3 of 5 runs (8 of 8 on a quiet computer); repaired 0 of 5. thread_get_state says pc 0 in 200 of 200 questions.

Where: `src/external/objc4/runtime/objc-config.h:169; src/external/darlingserver/duct-tape/src/thread.c:1744`.

## Evidence
Branch `claude/research-runtime`, folder `lab/runtime`: `stress/objc_race.m, thread_state_running.c`, number 5 of `FINDINGS.md`, results in `baseline/`.

## Reproduce
In that folder, with a Darling made by `lab.sh`: `python3 run.py stress objc_race thread_state_running -n 5` (30 to 60 s a run). No windows, Swift, ARM or app needed.

## Affected
Any app with several busy threads: a crash in objc_msgSend with no cause of its own.

## Suggested repair
`runtime/stress/proposed.patch` on `claude/research-runtime`: built and tried here, its program passes; nobody has reviewed it. Still open in Darling's newest source (read on 2026-12-25, not built).

## Test result
2026-12-25, **confirmed**. Build: Darling c84a55145e with the 162 patches of unfinished/rebase-c84a55145e and factory/source 01 to 12, built by runtime/lab.sh (x86_64, command line half: no windows, Swift or WebKit); cloud container, 4 processors.

Command: `python3 run.py stress objc_race thread_state_running -n 5` in `runtime/` (branch `claude/research-runtime`). What it printed, failed runs of all runs:

```
objc_race              3 of 5 failed  no end, code 138:
thread_state_running   5 of 5 failed  BAD  where-a-running-thread-is 200 of 200 answers outside of its loop 0x100002000-0x100003000, the first: 0x0 (result 0x0)
```

A run without the line `END` counts as failed: it crashed ("no end", code 138 or 139 is a crash) or stood still for 20 seconds.

## On the joined tree
2026-12-25, 23:30 to 23:59 UTC: **partly**. Build: joined (`combined-tree.sh` + `lanes.sh` of 0a504095; 07 to 10 are on `claude/repair-verdicts`), real Darling, x86_64, no windows. Objc_race: 2 of 3 without the lanes, 0 of 3 joined, 0 of 3 with 07 and 08; thread_state_running: 3 of 3 without the lanes, 3 of 3 joined, 3 of 3 with 07 and 08.
