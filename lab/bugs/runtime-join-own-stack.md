---
title: pthread_join returns while the thread still stands on the program's own stack
area: runtime
status: confirmed
certainty: measured
apps: 4
functions:
counted: upper bound, by imports of pthread_attr_setstack among the 219 surveyed apps
duplicates:
---

## Expected
pthread_join() returns when the thread no longer uses its stack: the caller may free one that it gave by pthread_attr_setstack().

## Actual
pthread_join returns while the thread still stands on the program's own stack. What a person meets: crash.

Measured: 5 of 5; repaired 0 of 7.

Where: `src/external/xnu/darling/src/libsystem_kernel/emulation/src/xnu_syscall/bsd/impl/bsdthread/bsdthread_terminate.c:38`.

## Evidence
Branch `claude/research-runtime`, folder `lab/runtime`: `stress/join_own_stack.c`, number 25 of `FINDINGS.md`, results in `baseline/`.

## Reproduce
In that folder, with a Darling made by `lab.sh`: `python3 run.py stress join_own_stack -n 5` (30 to 60 s a run). No windows, Swift, ARM or app needed.

## Affected
Runtimes with stacks of their own.

## Suggested repair
`runtime/stress/proposed.patch` on `claude/research-runtime`: built and tried here, its program passes; nobody has reviewed it. Still open in Darling's newest source (read on 2026-12-25, not built).

## Test result
2026-12-25, **confirmed**. Build: Darling c84a55145e with the 162 patches of unfinished/rebase-c84a55145e and factory/source 01 to 12, built by runtime/lab.sh (x86_64, command line half: no windows, Swift or WebKit); cloud container, 4 processors.

Command: `python3 run.py stress join_own_stack -n 5` in `runtime/` (branch `claude/research-runtime`). What it printed, failed runs of all runs:

```
join_own_stack         5 of 5 failed  no end, code 139:
```

A run without the line `END` counts as failed: it crashed ("no end", code 138 or 139 is a crash) or stood still for 20 seconds.

## On the joined tree
2026-12-25, 23:30 to 23:59 UTC: **gone**. Build: joined (`combined-tree.sh` + `lanes.sh` of 0a504095; 07 to 10 are on `claude/repair-verdicts`), real Darling, x86_64, no windows. Join_own_stack: 3 of 3 without the lanes, 0 of 3 joined, 0 of 3 with 07 and 08.
