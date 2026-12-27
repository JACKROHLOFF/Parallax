---
title: The creation date of a file can't be set
area: runtime
status: confirmed
certainty: measured
apps: 47
functions:
counted: upper bound, by imports of setattrlist or fsetattrlist among the 219 surveyed apps
duplicates:
---

## Expected
setattrlist(2) with ATTR_CMN_CRTIME sets it.

## Actual
EINVAL; stat() goes on showing the old one.

Where: `src/external/xnu/darling/src/libsystem_kernel/emulation/include/xnu_syscall/bsd/helper/xattr/setattrlist_generic.c:38`.

## Evidence
Branch `claude/research-runtime`, folder `lab/runtime`: `kernel/contract.c`, answers in `kernel/contract-2026-12-25.txt` (the lines with `attr/`), more in `kernel/SURFACE.md`.

## Reproduce
In that folder, with a Darling made by `lab.sh`: `python3 run.py kernel`, the lines with `attr/`. No windows, Swift, ARM or app needed.

## Affected
Copies and unpacked archives lose their creation date.

## Suggested repair
Keep it in an extended attribute, as the flags are kept. Not tried.

## Test result
2026-12-25, **confirmed**. Build: Darling c84a55145e with the 162 patches of unfinished/rebase-c84a55145e and factory/source 01 to 12, built by runtime/lab.sh (x86_64, command line half: no windows, Swift or WebKit); cloud container, 4 processors.

Command: `python3 run.py kernel` in `runtime/` (branch `claude/research-runtime`). Runs: 5 on this build today, the same questions wrong each time. What it printed:

```
BAD  attr/set-birthtime failed: errno 22 (Invalid argument)
BAD  attr/birthtime-kept is 1798220565, right: 900000000
```

## On the joined tree
2026-12-25, 23:30 to 23:59 UTC: **partly**. Build: joined + 07 to 10 (`combined-tree.sh` + `lanes.sh` of 0a504095; 07 to 10 are on `claude/repair-verdicts`), real Darling, x86_64, no windows. System questions wrong: 2 in the older build, 1 now: attr/birthtime-kept.
