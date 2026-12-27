---
title: An app that starts a helper while its event queue works can freeze for good
area: runtime
status: confirmed
certainty: measured
apps: 152
functions:
counted: upper bound, by imports of dispatch_source_create among the 219 surveyed apps
duplicates:
---

## Expected
posix_spawn() and fork() return while other threads register, get and drop events (POSIX sets no such limit; macOS documents none).

## Actual
An app that starts a helper while its event queue works can freeze for good. What a person meets: freeze.

Measured: spawn_storm hangs in 7 of 8 runs, kevent_beside_fork in 5 of 5; repaired 0 of 5 each.

Where: `src/external/libkqueue/src/linux/proc.c:58, machport.c:466, write.c:91, fs.c:39`.

## Evidence
Branch `claude/research-runtime`, folder `lab/runtime`: `stress/kevent_beside_fork.c`, number 1 of `FINDINGS.md`, results in `baseline/`.

## Reproduce
In that folder, with a Darling made by `lab.sh`: `python3 run.py stress kevent_beside_fork spawn_storm -n 5` (30 to 60 s a run). No windows, Swift, ARM or app needed.

## Affected
Apps that start helpers while their queues work: editors, build tools, everything with NSTask.

## Suggested repair
`runtime/stress/proposed.patch` on `claude/research-runtime`: built and tried here, its program passes; nobody has reviewed it. Still open in Darling's newest source (read on 2026-12-25, not built).

## Test result
2026-12-25, **confirmed**. Build: Darling c84a55145e with the 162 patches of unfinished/rebase-c84a55145e and factory/source 01 to 12, built by runtime/lab.sh (x86_64, command line half: no windows, Swift or WebKit); cloud container, 4 processors.

Command: `python3 run.py stress kevent_beside_fork spawn_storm -n 5` in `runtime/` (branch `claude/research-runtime`). What it printed, failed runs of all runs:

```
kevent_beside_fork     5 of 5 failed  BAD  hang in "fork", no progress for the time limit; BAD  hang in "kevent", no progress for the time limit
spawn_storm            4 of 5 failed  BAD  hang in "churn", no progress for the time limit; BAD  hang in "churn", no progress for the time limit
```

A run without the line `END` counts as failed: it crashed ("no end", code 138 or 139 is a crash) or stood still for 20 seconds.

## On the joined tree
2026-12-25, 23:30 to 23:59 UTC: **gone**. Build: joined (`combined-tree.sh` + `lanes.sh` of 0a504095; 07 to 10 are on `claude/repair-verdicts`), real Darling, x86_64, no windows. Kevent_beside_fork: 3 of 3 without the lanes, 0 of 3 joined, 0 of 3 with 07 and 08; spawn_storm: 2 of 3 without the lanes, 0 of 3 joined, 0 of 3 with 07 and 08.
