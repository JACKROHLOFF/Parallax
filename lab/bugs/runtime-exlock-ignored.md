---
title: O_EXLOCK and O_SHLOCK take no lock
area: runtime
status: confirmed
certainty: measured
apps: 209
functions:
counted: upper bound, by imports of open (upper bound) among the 219 surveyed apps
duplicates:
---

## Expected
open(2) on macOS: O_EXLOCK and O_SHLOCK take the lock of flock(); a second exclusive open waits, or fails with EWOULDBLOCK.

## Actual
O_EXLOCK and O_SHLOCK take no lock. What a person meets: 'is another copy running?' always says no; two writers of one file.

Measured: the second exclusive open succeeds.

Where: `src/external/xnu/darling/src/libsystem_kernel/emulation/src/conversion/fcntl/open.c:7`.

## Evidence
Branch `claude/research-runtime`, folder `lab/runtime`: `kernel/contract.c`, number 14 of `FINDINGS.md`, results in `baseline/`.

## Reproduce
In that folder, with a Darling made by `lab.sh`: `python3 run.py kernel`, the lines with O_EXLOCK and O_SHLOCK. No windows, Swift, ARM or app needed.

## Affected
Apps that allow one running copy; two writers of one file.

## Suggested repair
Flock() after the open. Not tried. Still open in Darling's newest source (read on 2026-12-25, not built).

## Test result
2026-12-25, **confirmed**. Build: Darling c84a55145e with the 162 patches of unfinished/rebase-c84a55145e and factory/source 01 to 12, built by runtime/lab.sh (x86_64, command line half: no windows, Swift or WebKit); cloud container, 4 processors.

Command: `python3 run.py kernel` in `runtime/` (branch `claude/research-runtime`). Runs: 5 on this build today, the same questions wrong each time. What it printed:

```
BAD  open/EXLOCK-is-a-lock returned 0, errno 0 (Undefined error: 0), right: -1, errno 35 (Resource temporarily unavailable)
BAD  open/EXLOCK-twice returned 4, errno 0 (Undefined error: 0), right: -1, errno 35 (Resource temporarily unavailable)
BAD  open/SHLOCK-after-EXLOCK returned 5, errno 0 (Undefined error: 0), right: -1, errno 35 (Resource temporarily unavailable)
```

## On the joined tree
2026-12-25, 23:30 to 23:59 UTC: **gone**. Build: joined + 07 to 10 (`combined-tree.sh` + `lanes.sh` of 0a504095; 07 to 10 are on `claude/repair-verdicts`), real Darling, x86_64, no windows. System questions wrong: 3 in the older build, 0 now.
