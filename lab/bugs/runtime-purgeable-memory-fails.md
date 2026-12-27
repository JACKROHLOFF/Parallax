---
title: Purgeable memory, used for picture caches, can't be asked for
area: runtime
status: confirmed
certainty: measured
apps: 46
functions:
counted: upper bound, by imports of mach_vm_purgable_control or vm_purgable_control among the 219 surveyed apps
duplicates:
---

## Expected
mach_vm_purgable_control() on memory made with VM_FLAGS_PURGABLE succeeds and tells the old state.

## Actual
KERN_FAILURE, and "Unimplemented mach trap (11)" on the program's error output.

Where: `src/external/xnu/darling/src/libsystem_kernel/emulation/src/xnu_syscall/mach/mach_syscall_table.c:7 (no entry 11)`.

## Evidence
Branch `claude/research-runtime`, folder `lab/runtime`: `kernel/contract.c`, answers in `kernel/contract-2026-12-25.txt` (the lines with `purgeable/`), more in `kernel/SURFACE.md`.

## Reproduce
In that folder, with a Darling made by `lab.sh`: `python3 run.py kernel`, the lines with `purgeable/`. No windows, Swift, ARM or app needed.

## Affected
Image caches and media apps.

## Suggested repair
One table entry; an answer that is always "not volatile" would do. Not tried.

## Test result
2026-12-25, **confirmed**. Build: Darling c84a55145e with the 162 patches of unfinished/rebase-c84a55145e and factory/source 01 to 12, built by runtime/lab.sh (x86_64, command line half: no windows, Swift or WebKit); cloud container, 4 processors.

Command: `python3 run.py kernel` in `runtime/` (branch `claude/research-runtime`). Runs: 5 on this build today, the same questions wrong each time. What it printed:

```
BAD  purgeable/set-volatile returned 0x5 ((os/kern) failure), right: 0x0 ((os/kern) successful)
BAD  purgeable/old-state is 1, right: 0
BAD  purgeable/get-state state 99, right: volatile (1) or empty (2)
BAD  purgeable/not-purgeable-memory returned 0x5 ((os/kern) failure), right: 0x4 ((os/kern) invalid argument)
```

## On the joined tree
2026-12-25, 23:30 to 23:59 UTC: **still there**. Build: joined + 07 to 10 (`combined-tree.sh` + `lanes.sh` of 0a504095; 07 to 10 are on `claude/repair-verdicts`), real Darling, x86_64, no windows. System questions wrong: 4 in the older build, 4 now: purgeable/set-volatile, purgeable/old-state, purgeable/get-state, purgeable/not-purgeable-memory.
