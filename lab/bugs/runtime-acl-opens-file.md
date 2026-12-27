---
title: Setting an access list makes a private file writable by everyone
area: runtime
status: confirmed
certainty: measured
apps: 6
functions:
counted: upper bound, by imports of acl_set_file or acl_set_fd among the 219 surveyed apps
duplicates:
---

## Expected
acl_set_fd() changes the list only; the file's mode stays.

## Actual
Setting an access list makes a private file writable by everyone. What a person meets: a security hole.

Measured: 0600 becomes 01777.

Where: `src/external/xnu/darling/src/libsystem_kernel/emulation/src/xnu_syscall/bsd/impl/unistd/chmod_extended.c:27`.

## Evidence
Branch `claude/research-runtime`, folder `lab/runtime`: `kernel/contract.c`, number 20 of `FINDINGS.md`, results in `baseline/`.

## Reproduce
In that folder, with a Darling made by `lab.sh`: `python3 run.py kernel`, the lines with acl or chmod_extended. No windows, Swift, ARM or app needed.

## Affected
Files that an app wants to protect.

## Suggested repair
Two ifs. Not tried. Still open in Darling's newest source (read on 2026-12-25, not built).

## Test result
2026-12-25, **confirmed**. Build: Darling c84a55145e with the 162 patches of unfinished/rebase-c84a55145e and factory/source 01 to 12, built by runtime/lab.sh (x86_64, command line half: no windows, Swift or WebKit); cloud container, 4 processors.

Command: `python3 run.py kernel` in `runtime/` (branch `claude/research-runtime`). Runs: 5 on this build today, the same questions wrong each time. What it printed:

```
BAD  acl/set_file-leaves-the-mode is 1023, right: 384
BAD  acl/get_file-reads-it-back no entry, errno 2
BAD  acl/set_fd-does-it-or-fails returned 0, and there is no ACL
BAD  acl/fchmodx_np-mode is 416, right: 457
```

## On the joined tree
2026-12-25, 23:30 to 23:59 UTC: **partly**. Build: joined + 07 to 10 (`combined-tree.sh` + `lanes.sh` of 0a504095; 07 to 10 are on `claude/repair-verdicts`), real Darling, x86_64, no windows. System questions wrong: 4 in the older build, 2 now: acl/get_file-reads-it-back, acl/set_fd-does-it-or-fails.
