---
title: A lock for readers and writers freezes for good if signals arrive while threads wait for it
area: runtime
status: confirmed
certainty: measured
apps: 135
functions:
counted: upper bound, by imports of pthread_rwlock among the 219 surveyed apps
duplicates:
---

## Expected
POSIX, pthread_rwlock_rdlock: after a signal handler returns the thread resumes waiting; it gets the lock in its turn.

## Actual
A lock for readers and writers freezes for good if signals arrive while threads wait for it. What a person meets: freeze in programs that use signals all the time (Go, Java, Mono: hypothesis).

Measured: rwlock_signals hangs in 7 of 8 runs, also with our repairs in 3 of 3; 5,000,000 turns without signals ended.

Where: `not found yet; the waiting is E/xnu_syscall/bsd/impl/psynch/ksyn (kern_synch.c, ksyn_kern.c:600)`.

## Evidence
Branch `claude/research-runtime`, folder `lab/runtime`: `stress/rwlock_signals.c`, number 12 of `FINDINGS.md`, results in `baseline/`.

## Reproduce
In that folder, with a Darling made by `lab.sh`: `python3 run.py stress rwlock_signals -n 5` (30 to 60 s a run); Darling's own `libpthread/tests/rwlock-signal.c`. No windows, Swift, ARM or app needed.

## Affected
Programs that send signals to themselves all the time and use such locks.

## Suggested repair
None yet. Not looked up in Darling's newest source.

## Test result
2026-12-25, **confirmed**. Build: Darling c84a55145e with the 162 patches of unfinished/rebase-c84a55145e and factory/source 01 to 12, built by runtime/lab.sh (x86_64, command line half: no windows, Swift or WebKit); cloud container, 4 processors.

Command: `python3 run.py stress rwlock_signals -n 5` in `runtime/` (branch `claude/research-runtime`). What it printed, failed runs of all runs:

```
rwlock_signals         5 of 5 failed  BAD  hang in "rdlock", no progress for the time limit; BAD  hang in "rdlock", no progress for the time limit
```

A run without the line `END` counts as failed: it crashed ("no end", code 138 or 139 is a crash) or stood still for 20 seconds.

## On the joined tree
2026-12-25, 23:30 to 23:59 UTC: **gone**. Build: joined (`combined-tree.sh` + `lanes.sh` of 0a504095; 07 to 10 are on `claude/repair-verdicts`), real Darling, x86_64, no windows. Rwlock_signals: 3 of 3 without the lanes, 0 of 3 joined, 0 of 3 with 07 and 08.
