---
title: The processor use of every thread is reported as 0
area: runtime
status: confirmed
certainty: measured
apps: 90
functions:
counted: upper bound, by imports of thread_info among the 219 surveyed apps
duplicates:
---

## Expected
thread_info(THREAD_BASIC_INFO): cpu_usage is above 0 for a busy thread (1,000 is a whole processor).

## Actual
0 for a thread in an endless loop.

Where: `src/external/darlingserver/duct-tape/src/thread.c:2307`.

## Evidence
Branch `claude/research-runtime`, folder `lab/runtime`: `kernel/contract.c`, answers in `kernel/contract-2026-12-25.txt` (the lines with `thread/cpu_usage`), more in `kernel/SURFACE.md`.

## Reproduce
In that folder, with a Darling made by `lab.sh`: `python3 run.py kernel`, the lines with `thread/cpu_usage`. No windows, Swift, ARM or app needed.

## Affected
Activity displays inside browsers, editors and players show 0 %.

## Suggested repair
Compute it from the thread's run time between two questions. Not tried.

## Test result
2026-12-25, **confirmed**. Build: Darling c84a55145e with the 162 patches of unfinished/rebase-c84a55145e and factory/source 01 to 12, built by runtime/lab.sh (x86_64, command line half: no windows, Swift or WebKit); cloud container, 4 processors.

Command: `python3 run.py kernel` in `runtime/` (branch `claude/research-runtime`). Runs: 5 on this build today, the same questions wrong each time. What it printed:

```
BAD  thread/cpu_usage 0 for a busy thread, right: more than 0 (1000 is all of a processor)
```

## On the joined tree
2026-12-25, 23:30 to 23:59 UTC: **gone**. Build: joined + 07 to 10 (`combined-tree.sh` + `lanes.sh` of 0a504095; 07 to 10 are on `claude/repair-verdicts`), real Darling, x86_64, no windows. System questions wrong: 1 in the older build, 0 now.
