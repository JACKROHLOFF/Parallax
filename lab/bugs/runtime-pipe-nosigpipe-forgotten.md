---
title: F_SETNOSIGPIPE on a pipe doesn't hold: the program is ended by SIGPIPE
area: runtime
status: confirmed
certainty: measured
apps: 209
functions:
counted: upper bound, by imports of fcntl (upper bound; the command can't be seen) among the 219 surveyed apps
duplicates:
---

## Expected
fcntl(2): with F_SETNOSIGPIPE a write to a closed pipe answers EPIPE and no signal comes; F_GETNOSIGPIPE says 1.

## Actual
The signal comes, and the question says 0.

Where: `src/external/xnu/darling/src/libsystem_kernel/emulation/src/xnu_syscall/bsd/impl/unistd/write.c:51`.

## Evidence
Branch `claude/research-runtime`, folder `lab/runtime`: `kernel/contract.c`, answers in `kernel/contract-2026-12-25.txt` (the lines with `pipe/`), more in `kernel/SURFACE.md`.

## Reproduce
In that folder, with a Darling made by `lab.sh`: `python3 run.py kernel`, the lines with `pipe/`. No windows, Swift, ARM or app needed.

## Affected
Apps that talk to helpers over pipes can die when a helper ends first.

## Suggested repair
Keep it for each descriptor and block the signal around the write. Not tried.

## Test result
2026-12-25, **confirmed**. Build: Darling c84a55145e with the 162 patches of unfinished/rebase-c84a55145e and factory/source 01 to 12, built by runtime/lab.sh (x86_64, command line half: no windows, Swift or WebKit); cloud container, 4 processors.

Command: `python3 run.py kernel` in `runtime/` (branch `claude/research-runtime`). Runs: 5 on this build today, the same questions wrong each time. What it printed:

```
BAD  pipe/NOSIGPIPE-no-signal is 1, right: 0
BAD  pipe/GETNOSIGPIPE is 0, right: 1
```

## On the joined tree
2026-12-25, 23:30 to 23:59 UTC: **gone**. Build: joined + 07 to 10 (`combined-tree.sh` + `lanes.sh` of 0a504095; 07 to 10 are on `claude/repair-verdicts`), real Darling, x86_64, no windows. System questions wrong: 2 in the older build, 0 now.
