---
title: minherit() is missing
area: runtime
status: confirmed
certainty: measured
apps: 1
functions:
counted: upper bound, by imports of minherit among the 219 surveyed apps
duplicates:
---

## Expected
minherit(2): VM_INHERIT_NONE and VM_INHERIT_SHARE for a range.

## Actual
ENOSYS; mach_vm_inherit(NONE) answers KERN_NOT_SUPPORTED.

Where: `src/external/xnu/darling/src/libsystem_kernel/emulation/src/xnu_syscall/bsd/bsd_syscall_table.c (no entry)`.

## Evidence
Branch `claude/research-runtime`, folder `lab/runtime`: `kernel/contract.c`, answers in `kernel/contract-2026-12-25.txt` (the lines with `minherit/`), more in `kernel/SURFACE.md`.

## Reproduce
In that folder, with a Darling made by `lab.sh`: `python3 run.py kernel`, the lines with `minherit/`. No windows, Swift, ARM or app needed.

## Affected
Crypto libraries that keep secrets out of a child process.

## Suggested repair
madvise(MADV_DONTFORK / MADV_WIPEONFORK) for NONE; SHARE needs shared memory. Not tried.

## Test result
2026-12-25, **confirmed**. Build: Darling c84a55145e with the 162 patches of unfinished/rebase-c84a55145e and factory/source 01 to 12, built by runtime/lab.sh (x86_64, command line half: no windows, Swift or WebKit); cloud container, 4 processors.

Command: `python3 run.py kernel` in `runtime/` (branch `claude/research-runtime`). Runs: 5 on this build today, the same questions wrong each time. What it printed:

```
BAD  minherit/NONE failed: errno 78 (Function not implemented)
BAD  minherit/NONE-not-in-the-child is 0, right: 256
BAD  minherit/SHARE failed: errno 78 (Function not implemented)
BAD  minherit/SHARE-shares is 0, right: 77
BAD  vm/inherit-NONE returned 0x2e ((os/kern) service not supported), right: 0x0 ((os/kern) successful)
```

## On the joined tree
2026-12-25, 23:30 to 23:59 UTC: **partly**. Build: joined + 07 to 10 (`combined-tree.sh` + `lanes.sh` of 0a504095; 07 to 10 are on `claude/repair-verdicts`), real Darling, x86_64, no windows. System questions wrong: 5 in the older build, 3 now: minherit/SHARE, minherit/SHARE-shares, vm/inherit-NONE.
