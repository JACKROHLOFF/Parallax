---
title: After mach_vm_remap a forked child writes into its parent's memory
area: runtime
status: confirmed
certainty: measured
apps: 76
functions:
counted: upper bound, by imports of vm_remap among the 219 surveyed apps
duplicates:
---

## Expected
After fork() a write in the child isn't seen by the parent (inheritance VM_INHERIT_COPY, the default of mach_vm_remap's caller).

## Actual
After mach_vm_remap a forked child writes into its parent's memory. What a person meets: rare corruption.

Measured: memory_storm 5 of 5.

Where: `src/external/darlingserver/duct-tape/src/memory.c:2314`.

## Evidence
Branch `claude/research-runtime`, folder `lab/runtime`: `stress/memory_storm.c`, number 24 of `FINDINGS.md`, results in `baseline/`.

## Reproduce
In that folder, with a Darling made by `lab.sh`: `python3 run.py stress memory_storm -n 5` (30 to 60 s a run). No windows, Swift, ARM or app needed.

## Affected
Programs that remap memory and fork.

## Suggested repair
None yet. Not looked up in Darling's newest source.

## Test result
2026-12-25, **confirmed**. Build: Darling c84a55145e with the 162 patches of unfinished/rebase-c84a55145e and factory/source 01 to 12, built by runtime/lab.sh (x86_64, command line half: no windows, Swift or WebKit); cloud container, 4 processors.

Command: `python3 run.py stress memory_storm -n 5` in `runtime/` (branch `claude/research-runtime`). What it printed, failed runs of all runs:

```
memory_storm           5 of 5 failed  BAD  child-wrote-into-the-parent byte 0; BAD  after-half-munmap byte 0
```

A run without the line `END` counts as failed: it crashed ("no end", code 138 or 139 is a crash) or stood still for 20 seconds.

## On the joined tree
2026-12-25, 23:30 to 23:59 UTC: **still there**. Build: joined (`combined-tree.sh` + `lanes.sh` of 0a504095; 07 to 10 are on `claude/repair-verdicts`), real Darling, x86_64, no windows. Memory_storm: 3 of 3 without the lanes, 3 of 3 joined, 3 of 3 with 07 and 08.
