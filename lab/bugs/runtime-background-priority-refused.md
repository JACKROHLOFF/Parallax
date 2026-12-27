---
title: An app that asks to run in the background is refused
area: runtime
status: confirmed
certainty: measured
apps: 78
functions:
counted: upper bound, by imports of setpriority among the 219 surveyed apps
duplicates:
---

## Expected
setpriority(2) on macOS: PRIO_DARWIN_PROCESS and PRIO_DARWIN_THREAD with PRIO_DARWIN_BG succeed.

## Actual
Both answer EINVAL.

Where: `src/external/xnu/darling/src/libsystem_kernel/emulation/src/xnu_syscall/bsd/impl/process/setpriority.c:4`.

## Evidence
Branch `claude/research-runtime`, folder `lab/runtime`: `kernel/contract.c`, answers in `kernel/contract-2026-12-25.txt` (the lines with `nice/DARWIN_`), more in `kernel/SURFACE.md`.

## Reproduce
In that folder, with a Darling made by `lab.sh`: `python3 run.py kernel`, the lines with `nice/DARWIN_`. No windows, Swift, ARM or app needed.

## Affected
Backup, sync and indexing apps: their background work runs at full priority, or they report an error (hypothesis).

## Suggested repair
Accept both; lower the Linux priority, or at least answer 0. Not tried.

## Test result
2026-12-25, **confirmed**. Build: Darling c84a55145e with the 162 patches of unfinished/rebase-c84a55145e and factory/source 01 to 12, built by runtime/lab.sh (x86_64, command line half: no windows, Swift or WebKit); cloud container, 4 processors.

Command: `python3 run.py kernel` in `runtime/` (branch `claude/research-runtime`). Runs: 5 on this build today, the same questions wrong each time. What it printed:

```
BAD  nice/DARWIN_THREAD failed: errno 22 (Invalid argument)
BAD  nice/DARWIN_PROCESS failed: errno 22 (Invalid argument)
BAD  nice/DARWIN_BG-thread failed: errno 22 (Invalid argument)
```

## On the joined tree
2026-12-25, 23:30 to 23:59 UTC: **gone**. Build: joined + 07 to 10 (`combined-tree.sh` + `lanes.sh` of 0a504095; 07 to 10 are on `claude/repair-verdicts`), real Darling, x86_64, no windows. System questions wrong: 3 in the older build, 0 now.
