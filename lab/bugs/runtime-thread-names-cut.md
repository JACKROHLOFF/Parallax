---
title: Names of threads end after 15 letters for everyone but the thread itself
area: runtime
status: confirmed
certainty: measured
apps: 140
functions:
counted: upper bound, by imports of pthread_setname_np or pthread_getname_np among the 219 surveyed apps
duplicates:
---

## Expected
pthread_getname_np() gives up to 63 letters.

## Actual
"a name that has".

Where: `src/external/xnu/darling/src/libsystem_kernel/emulation/src/xnu_syscall/bsd/impl/misc/proc_info.c:101`.

## Evidence
Branch `claude/research-runtime`, folder `lab/runtime`: `kernel/contract.c`, answers in `kernel/contract-2026-12-25.txt` (the lines with `thread/long-name`), more in `kernel/SURFACE.md`.

## Reproduce
In that folder, with a Darling made by `lab.sh`: `python3 run.py kernel`, the lines with `thread/long-name`. No windows, Swift, ARM or app needed.

## Affected
Crash reports and samplers.

## Suggested repair
Keep the whole name in the server. Not tried.

## Test result
2026-12-25, **confirmed**. Build: Darling c84a55145e with the 162 patches of unfinished/rebase-c84a55145e and factory/source 01 to 12, built by runtime/lab.sh (x86_64, command line half: no windows, Swift or WebKit); cloud container, 4 processors.

Command: `python3 run.py kernel` in `runtime/` (branch `claude/research-runtime`). Runs: 5 on this build today, the same questions wrong each time. What it printed:

```
BAD  thread/long-name 'a name that has'
```

## On the joined tree
2026-12-25, 23:30 to 23:59 UTC: **still there**. Build: joined + 07 to 10 (`combined-tree.sh` + `lanes.sh` of 0a504095; 07 to 10 are on `claude/repair-verdicts`), real Darling, x86_64, no windows. System questions wrong: 1 in the older build, 1 now: thread/long-name.
