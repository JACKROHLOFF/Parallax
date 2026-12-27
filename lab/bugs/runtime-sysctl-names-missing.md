---
title: 63 often asked system values are missing, and setting a value can crash the program
area: runtime
status: confirmed
certainty: measured
apps: 195
functions:
counted: upper bound, by imports of sysctl or sysctlbyname among the 219 surveyed apps
duplicates:
---

## Expected
hw.byteorder, hw.tbfrequency, kern.ngroups, kern.ipc.somaxconn and others exist; setting a read-only one answers EPERM.

## Actual
ENOENT for these; setting a value without asking for the old one ends the program with signal 11.

Where: `src/external/xnu/darling/src/libsystem_kernel/emulation/src/xnu_syscall/bsd/impl/misc/sysctl.c; the crash: include/xnu_syscall/bsd/impl/misc/sysctl.h:9 (writes through an empty oldlen)`.

## Evidence
Branch `claude/research-runtime`, folder `lab/runtime`: `kernel/contract.c`, answers in `kernel/contract-2026-12-25.txt` (the lines with `sysctl/`), more in `kernel/SURFACE.md`.

## Reproduce
In that folder, with a Darling made by `lab.sh`: `python3 run.py kernel`, the lines with `sysctl/`. No windows, Swift, ARM or app needed.

## Affected
Feature checks take the slow or the old way; a tool that sets a value dies.

## Suggested repair
The crash is one condition. The names: a table. Not tried.

## Test result
2026-12-25, **confirmed**. Build: Darling c84a55145e with the 162 patches of unfinished/rebase-c84a55145e and factory/source 01 to 12, built by runtime/lab.sh (x86_64, command line half: no windows, Swift or WebKit); cloud container, 4 processors.

Command: `python3 run.py kernel` in `runtime/` (branch `claude/research-runtime`). Runs: 5 on this build today, the same questions wrong each time. What it printed:

```
BAD  sysctl/hw.byteorder is -2, right: 1234
BAD  sysctl/HW_BYTEORDER is 0, right: 1234
BAD  sysctl/hw.tbfrequency -2
BAD  sysctl/hw.usermem -2
BAD  sysctl/KERN_CLOCKRATE-hz is 0, right: 100
BAD  sysctl/kern.ngroups is -2, right: 16
BAD  sysctl/kern.posix1version -2
BAD  sysctl/kern.ipc.somaxconn -2
BAD  sysctl/kern.ipc.maxsockbuf -2
BAD  sysctl/read-only setting hw.ncpu: the program dies of signal 11, right: errno 1 (EPERM)
```

## On the joined tree
2026-12-25, 23:30 to 23:59 UTC: **partly**. Build: joined + 07 to 10 (`combined-tree.sh` + `lanes.sh` of 0a504095; 07 to 10 are on `claude/repair-verdicts`), real Darling, x86_64, no windows. System questions wrong: 10 in the older build, 0 now. Only the ten names that the program asks; the bug counts 63.
