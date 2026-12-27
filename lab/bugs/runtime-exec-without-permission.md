---
title: A script runs even if it isn't allowed to be run
area: runtime
status: confirmed
certainty: measured
apps: 153
functions:
counted: upper bound, by imports of execve or posix_spawn among the 219 surveyed apps
duplicates:
---

## Expected
execve(2): EACCES without the x permission; ENOEXEC for text without #!.

## Actual
Both run with /bin/sh. A program file without x answers ENOEXEC instead of EACCES.

Where: `src/external/xnu/darling/src/libsystem_kernel/emulation/src/xnu_syscall/bsd/impl/process/execve.c:310`.

## Evidence
Branch `claude/research-runtime`, folder `lab/runtime`: `kernel/contract.c`, answers in `kernel/contract-2026-12-25.txt` (the lines with `errno/exec`), more in `kernel/SURFACE.md`.

## Reproduce
In that folder, with a Darling made by `lab.sh`: `python3 run.py kernel`, the lines with `errno/exec`. No windows, Swift, ARM or app needed.

## Affected
Security and correctness: "permission denied" never comes for a script.

## Suggested repair
Check the x permission first; leave the sh fallback to libc's execvp(). Not tried.

## Test result
2026-12-25, **confirmed**. Build: Darling c84a55145e with the 162 patches of unfinished/rebase-c84a55145e and factory/source 01 to 12, built by runtime/lab.sh (x86_64, command line half: no windows, Swift or WebKit); cloud container, 4 processors.

Command: `python3 run.py kernel` in `runtime/` (branch `claude/research-runtime`). Runs: 5 on this build today, the same questions wrong each time. What it printed:

```
BAD  errno/exec-without-x returned -1, errno 8 (Exec format error), right: -1, errno 13 (Permission denied)
BAD  errno/exec-script-without-x it ran: 100, right: errno 13 (EACCES)
BAD  errno/exec-text-without-#! the kernel ran it with /bin/sh: 100, right: errno 8 (ENOEXEC)
```

## On the joined tree
2026-12-25, 23:30 to 23:59 UTC: **gone**. Build: joined + 07 to 10 (`combined-tree.sh` + `lanes.sh` of 0a504095; 07 to 10 are on `claude/repair-verdicts`), real Darling, x86_64, no windows. System questions wrong: 3 in the older build, 0 now.
