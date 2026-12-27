---
title: waitid() names the wrong signal that ended a program
area: runtime
status: confirmed
certainty: measured
apps: 54
functions:
counted: upper bound, by imports of waitid among the 219 surveyed apps
duplicates:
---

## Expected
si_status holds the signal in macOS's numbering: SIGUSR1 is 30, SIGSTOP 17.

## Actual
Linux's numbers: 10 and 19. 10 is SIGBUS on macOS.

Where: `src/external/xnu/darling/src/libsystem_kernel/emulation/src/xnu_syscall/bsd/impl/process/waitid.c:59`.

## Evidence
Branch `claude/research-runtime`, folder `lab/runtime`: `kernel/contract.c`, answers in `kernel/contract-2026-12-25.txt` (the lines with `wait/waitid`), more in `kernel/SURFACE.md`.

## Reproduce
In that folder, with a Darling made by `lab.sh`: `python3 run.py kernel`, the lines with `wait/waitid`. No windows, Swift, ARM or app needed.

## Affected
Crash reporters say "bus error" for a USR1.

## Suggested repair
Convert the number as wait4 does. Not tried.

## Test result
2026-12-25, **confirmed**. Build: Darling c84a55145e with the 162 patches of unfinished/rebase-c84a55145e and factory/source 01 to 12, built by runtime/lab.sh (x86_64, command line half: no windows, Swift or WebKit); cloud container, 4 processors.

Command: `python3 run.py kernel` in `runtime/` (branch `claude/research-runtime`). Runs: 5 on this build today, the same questions wrong each time. What it printed:

```
BAD  wait/waitid-killed code 2 status 10, right: 2, 30
BAD  wait/waitid-stopped code 5 status 19
```

## On the joined tree
2026-12-25, 23:30 to 23:59 UTC: **gone**. Build: joined + 07 to 10 (`combined-tree.sh` + `lanes.sh` of 0a504095; 07 to 10 are on `claude/repair-verdicts`), real Darling, x86_64, no windows. System questions wrong: 2 in the older build, 0 now.
