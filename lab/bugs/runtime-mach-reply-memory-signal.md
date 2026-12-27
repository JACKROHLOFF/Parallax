---
title: A question to the system fails if a signal comes while its answer is delivered (the noted 'task_threads failed 0x1000440c')
area: runtime
status: confirmed
certainty: measured
apps: 94
functions:
counted: upper bound, by imports of task_threads among the 219 surveyed apps
duplicates:
---

## Expected
XNU's mach_msg() is begun again by libsystem_kernel after a signal; the caller sees no error.

## Actual
A question to the system fails if a signal comes while its answer is delivered (the noted 'task_threads failed 0x1000440c'). What a person meets: rare end of a program.

Measured: 154 of 8,940 calls with a signal every 2 ms; repaired 0 of 11,749.

Where: `src/external/darlingserver/duct-tape/xnu/osfmk/ipc/mach_msg.c:862`.

## Evidence
Branch `claude/research-runtime`, folder `lab/runtime`: `stress/task_threads_signals.c`, number 6 of `FINDINGS.md`, results in `baseline/`.

## Reproduce
In that folder, with a Darling made by `lab.sh`: `python3 run.py stress task_threads_signals signal_storm -n 5` (30 to 60 s a run). No windows, Swift, ARM or app needed.

## Affected
Runtimes that stop their threads by signals and ask task_threads(): Mono, Go, Java (hypothesis).

## Suggested repair
`runtime/stress/proposed.patch` on `claude/research-runtime`: built and tried here, its program passes; nobody has reviewed it. Still open in Darling's newest source (read on 2026-12-25, not built).

## Test result
2026-12-25, **confirmed**. Build: Darling c84a55145e with the 162 patches of unfinished/rebase-c84a55145e and factory/source 01 to 12, built by runtime/lab.sh (x86_64, command line half: no windows, Swift or WebKit); cloud container, 4 processors.

Command: `python3 run.py stress task_threads_signals signal_storm -n 5` in `runtime/` (branch `claude/research-runtime`). What it printed, failed runs of all runs:

```
task_threads_signals   5 of 5 failed  BAD  task_threads 0x1000440c under a signal every 2000 us; BAD  task_threads 0x1000440c under a signal every 2000 us
signal_storm           5 of 5 failed  BAD  vm_read 0x1000440c; BAD  task_threads 0x1000440c
```

A run without the line `END` counts as failed: it crashed ("no end", code 138 or 139 is a crash) or stood still for 20 seconds.

## On the joined tree
2026-12-25, 23:30 to 23:59 UTC: **gone**. Build: joined (`combined-tree.sh` + `lanes.sh` of 0a504095; 07 to 10 are on `claude/repair-verdicts`), real Darling, x86_64, no windows. Task_threads_signals: 3 of 3 without the lanes, 0 of 3 joined, 0 of 3 with 07 and 08; signal_storm: 3 of 3 without the lanes, 0 of 3 joined, 0 of 3 with 07 and 08.
