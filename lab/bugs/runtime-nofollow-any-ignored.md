---
title: O_NOFOLLOW_ANY follows links all the same
area: runtime
status: confirmed
certainty: measured
apps: 209
functions:
counted: upper bound, by imports of open (upper bound; the flag can't be seen) among the 219 surveyed apps
duplicates:
---

## Expected
open(2): ELOOP if any part of the path is a link.

## Actual
The file behind the link is opened.

Where: `src/external/xnu/darling/src/libsystem_kernel/emulation/src/conversion/fcntl/open.c:7`.

## Evidence
Branch `claude/research-runtime`, folder `lab/runtime`: `kernel/contract.c`, answers in `kernel/contract-2026-12-25.txt` (the lines with `open/NOFOLLOW_ANY`), more in `kernel/SURFACE.md`.

## Reproduce
In that folder, with a Darling made by `lab.sh`: `python3 run.py kernel`, the lines with `open/NOFOLLOW_ANY`. No windows, Swift, ARM or app needed.

## Affected
Security: programs that use it to stay inside a folder can be led out of it.

## Suggested repair
openat2() with RESOLVE_NO_SYMLINKS. Not tried.

## Test result
2026-12-25, **confirmed**. Build: Darling c84a55145e with the 162 patches of unfinished/rebase-c84a55145e and factory/source 01 to 12, built by runtime/lab.sh (x86_64, command line half: no windows, Swift or WebKit); cloud container, 4 processors.

Command: `python3 run.py kernel` in `runtime/` (branch `claude/research-runtime`). Runs: 5 on this build today, the same questions wrong each time. What it printed:

```
BAD  open/NOFOLLOW_ANY returned 9, errno 0 (Undefined error: 0), right: -1, errno 62 (Too many levels of symbolic links)
```

## On the joined tree
2026-12-25, 23:30 to 23:59 UTC: **gone**. Build: joined + 07 to 10 (`combined-tree.sh` + `lanes.sh` of 0a504095; 07 to 10 are on `claude/repair-verdicts`), real Darling, x86_64, no windows. System questions wrong: 1 in the older build, 0 now.
