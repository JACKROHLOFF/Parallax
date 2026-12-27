---
title: Memory in wrong units or 0: peak in KB for bytes, process size in pages, highest size 0
area: runtime
status: confirmed
certainty: measured
apps: 110
functions:
counted: upper bound, by imports of task_info, getrusage or proc_pidinfo among the 219 surveyed apps
duplicates:
---

## Expected
getrusage(2) on macOS: ru_maxrss in bytes; proc_pidinfo: sizes in bytes; task_info: resident_size_max is the peak.

## Actual
Memory in wrong units or 0: peak in KB for bytes, process size in pages, highest size 0. What a person meets: wrong numbers in monitors; caches that size themselves by it.

Measured: 77,772 after 64 MB; 10,327 for 41 MB; 0.

Where: `src/external/xnu/darling/src/libsystem_kernel/emulation/src/xnu_syscall/bsd/impl/misc/getrusage.c:11, proc_info.c:1617; src/external/darlingserver/duct-tape/src/task.c:964`.

## Evidence
Branch `claude/research-runtime`, folder `lab/runtime`: `kernel/contract.c`, number 18 of `FINDINGS.md`, results in `baseline/`.

## Reproduce
In that folder, with a Darling made by `lab.sh`: `python3 run.py kernel`, the lines with rusage, proc_info and task_info. No windows, Swift, ARM or app needed.

## Affected
Activity monitors; caches that size themselves by it.

## Suggested repair
One line each. Not tried. In Darling's newest source: getrusage repaired, the others open (read on 2026-12-25, not built).

## Test result
2026-12-25, **confirmed**. Build: Darling c84a55145e with the 162 patches of unfinished/rebase-c84a55145e and factory/source 01 to 12, built by runtime/lab.sh (x86_64, command line half: no windows, Swift or WebKit); cloud container, 4 processors.

Command: `python3 run.py kernel` in `runtime/` (branch `claude/research-runtime`). Runs: 5 on this build today, the same questions wrong each time. What it printed:

```
BAD  wait/ru_maxrss-in-bytes 71604 after 64 MB were used, right: 67108864 or more
BAD  limit/ru_maxrss-in-bytes 73132 with 64 MB in use, right: 67108864 or more
BAD  task/resident_max resident_size_max 0, resident_size 40984576
BAD  task/VM-addresses min 0x0 max 0x0
BAD  task/VM-region_count 0
BAD  proc/TASKINFO-resident 10252 bytes, 1 threads
```

## On the joined tree
2026-12-25, 23:30 to 23:59 UTC: **partly**. Build: joined + 07 to 10 (`combined-tree.sh` + `lanes.sh` of 0a504095; 07 to 10 are on `claude/repair-verdicts`), real Darling, x86_64, no windows. System questions wrong: 6 in the older build, 1 now: task/VM-region_count.
