---
title: A locked file can be written, renamed and deleted
area: runtime
status: confirmed
certainty: measured
apps: 76
functions:
counted: upper bound, by imports of chflags family among the 219 surveyed apps
duplicates:
---

## Expected
chflags(2): with UF_IMMUTABLE a file can't be changed, renamed or deleted (EPERM); with UF_APPEND only appended to.

## Actual
The flags are kept and shown, not obeyed: all three succeed.

Where: `src/external/xnu/darling/src/libsystem_kernel/emulation/include/xnu_syscall/bsd/helper/misc/bsdflags.h:6`.

## Evidence
Branch `claude/research-runtime`, folder `lab/runtime`: `kernel/contract.c`, answers in `kernel/contract-2026-12-25.txt` (the lines with `flags/`), more in `kernel/SURFACE.md`.

## Reproduce
In that folder, with a Darling made by `lab.sh`: `python3 run.py kernel`, the lines with `flags/`. No windows, Swift, ARM or app needed.

## Affected
"Locked" in Finder and in file dialogs protects nothing.

## Suggested repair
Check the kept flag in open for writing, rename and unlink. The header says that this is known. Not tried.

## Test result
2026-12-25, **confirmed**. Build: Darling c84a55145e with the 162 patches of unfinished/rebase-c84a55145e and factory/source 01 to 12, built by runtime/lab.sh (x86_64, command line half: no windows, Swift or WebKit); cloud container, 4 processors.

Command: `python3 run.py kernel` in `runtime/` (branch `claude/research-runtime`). Runs: 5 on this build today, the same questions wrong each time. What it printed:

```
BAD  flags/lchflags-kept is 0, right: 32768
BAD  flags/IMMUTABLE-no-writing returned 3, errno 0 (Undefined error: 0), right: -1, errno 1 (Operation not permitted)
BAD  flags/IMMUTABLE-no-renaming returned 0, errno 0 (Undefined error: 0), right: -1, errno 1 (Operation not permitted)
BAD  flags/IMMUTABLE-no-deleting returned 0, errno 0 (Undefined error: 0), right: -1, errno 1 (Operation not permitted)
BAD  flags/APPEND-no-overwriting returned 4, errno 0 (Undefined error: 0), right: -1, errno 1 (Operation not permitted)
```

## On the joined tree
2026-12-25, 23:30 to 23:59 UTC: **still there**. Build: joined + 07 to 10 (`combined-tree.sh` + `lanes.sh` of 0a504095; 07 to 10 are on `claude/repair-verdicts`), real Darling, x86_64, no windows. System questions wrong: 5 in the older build, 5 now: flags/lchflags-kept, flags/IMMUTABLE-no-writing, flags/IMMUTABLE-no-renaming, flags/IMMUTABLE-no-deleting, flags/APPEND-no-overwriting.
