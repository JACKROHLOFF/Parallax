---
title: fork() never returns if the child is ended by a signal at once; posix_spawn() waits for children that other threads forked
area: runtime
status: confirmed
certainty: measured
apps: 157
functions:
counted: upper bound, by imports of fork or posix_spawn among the 219 surveyed apps
duplicates:
---

## Expected
fork() returns in the parent whatever becomes of the child; posix_spawn() doesn't wait for other children.

## Actual
fork() never returns if the child is ended by a signal at once; posix_spawn() waits for children that other threads forked. What a person meets: freeze, or a helper starts seconds late.

Measured: fork_group_signal 6 of 6, spawn_beside_fork 5 of 5 (8.0 s); repaired 0 of 5 each.

Where: `src/external/xnu/darling/src/libsystem_kernel/emulation/src/xnu_syscall/bsd/impl/process/fork.c:93, posix_spawn.c:304`.

## Evidence
Branch `claude/research-runtime`, folder `lab/runtime`: `stress/fork_group_signal.c, spawn_beside_fork.c`, number 11 of `FINDINGS.md`, results in `baseline/`.

## Reproduce
In that folder, with a Darling made by `lab.sh`: `python3 run.py stress fork_group_signal spawn_beside_fork -n 5` (30 to 60 s a run). No windows, Swift, ARM or app needed.

## Affected
Shells, terminals, build tools: a job ended early.

## Suggested repair
`runtime/stress/proposed.patch` on `claude/research-runtime`: built and tried here, its program passes; nobody has reviewed it. Still open in Darling's newest source (read on 2026-12-25, not built).

## Test result
2026-12-25, **confirmed**. Build: Darling c84a55145e with the 162 patches of unfinished/rebase-c84a55145e and factory/source 01 to 12, built by runtime/lab.sh (x86_64, command line half: no windows, Swift or WebKit); cloud container, 4 processors.

Command: `python3 run.py stress fork_group_signal spawn_beside_fork -n 5` in `runtime/` (branch `claude/research-runtime`). What it printed, failed runs of all runs:

```
fork_group_signal      5 of 5 failed  BAD  hang in "fork", no progress for the time limit
spawn_beside_fork      5 of 5 failed  BAD  posix_spawn-held returned after 8.0 s, with children of another thread alive for 8 s; BAD  spawn-waits-for-its-own-child-only 1 wrong a
```

A run without the line `END` counts as failed: it crashed ("no end", code 138 or 139 is a crash) or stood still for 20 seconds.

## On the joined tree
2026-12-25, 23:30 to 23:59 UTC: **gone**. Build: joined (`combined-tree.sh` + `lanes.sh` of 0a504095; 07 to 10 are on `claude/repair-verdicts`), real Darling, x86_64, no windows. Fork_group_signal: 3 of 3 without the lanes, 0 of 3 joined, 0 of 3 with 07 and 08; spawn_beside_fork: 3 of 3 without the lanes, 0 of 3 joined, 0 of 3 with 07 and 08.
