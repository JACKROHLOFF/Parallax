---
title: System V shared memory and message queues are missing
area: runtime
status: confirmed
certainty: measured
apps: 25
functions:
counted: upper bound, by imports of shmget, shmat, msgget and the like among the 219 surveyed apps
duplicates:
---

## Expected
shmget(2), shmat(2), msgget(2) work.

## Actual
ENOSYS (calls 265 and 259). Semaphores of the same family are there.

Where: `src/external/xnu/darling/src/libsystem_kernel/emulation/src/xnu_syscall/bsd/bsd_syscall_table.c:248`.

## Evidence
Branch `claude/research-runtime`, folder `lab/runtime`: `kernel/contract.c`, answers in `kernel/contract-2026-12-25.txt` (the lines with `sysv/`), more in `kernel/SURFACE.md`.

## Reproduce
In that folder, with a Darling made by `lab.sh`: `python3 run.py kernel`, the lines with `sysv/`. No windows, Swift, ARM or app needed.

## Affected
Python, Tk and X11 programs that share pictures this way; PostgreSQL.

## Suggested repair
Hand on to Linux's calls of the same name, with the structures converted. Not tried.

## Test result
2026-12-25, **confirmed**. Build: Darling c84a55145e with the 162 patches of unfinished/rebase-c84a55145e and factory/source 01 to 12, built by runtime/lab.sh (x86_64, command line half: no windows, Swift or WebKit); cloud container, 4 processors.

Command: `python3 run.py kernel` in `runtime/` (branch `claude/research-runtime`). Runs: 5 on this build today, the same questions wrong each time. What it printed:

```
BAD  sysv/shmget -1 errno 78 (Function not implemented)
BAD  sysv/msgget -1 errno 78 (Function not implemented)
```

## On the joined tree
2026-12-25, 23:30 to 23:59 UTC: **still there**. Build: joined + 07 to 10 (`combined-tree.sh` + `lanes.sh` of 0a504095; 07 to 10 are on `claude/repair-verdicts`), real Darling, x86_64, no windows. System questions wrong: 2 in the older build, 2 now: sysv/shmget, sysv/msgget.
