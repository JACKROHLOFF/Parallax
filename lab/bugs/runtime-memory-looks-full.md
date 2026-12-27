---
title: The count of free and inactive memory makes the computer look full
area: runtime
status: confirmed
certainty: measured
apps: 104
functions:
counted: upper bound, by imports of host_statistics or host_statistics64 among the 219 surveyed apps
duplicates:
---

## Expected
host_statistics64(): inactive, page-ins, faults and compressed pages are counted; the file cache is not active memory.

## Actual
Inactive, faults, page-ins and the compressor are 0, and the file cache counts as active: 495,035 active pages, 0 inactive.

Where: `src/external/darlingserver/duct-tape/src/host.c:368`.

## Evidence
Branch `claude/research-runtime`, folder `lab/runtime`: `kernel/contract.c`, answers in `kernel/contract-2026-12-25.txt` (the lines with `host/`), more in `kernel/SURFACE.md`.

## Reproduce
In that folder, with a Darling made by `lab.sh`: `python3 run.py kernel`, the lines with `host/`. No windows, Swift, ARM or app needed.

## Affected
Memory monitors; apps that size their caches by free memory hold back (hypothesis).

## Suggested repair
Fill the fields from /proc/meminfo and /proc/vmstat. Not tried.

## Test result
2026-12-25, **confirmed**. Build: Darling c84a55145e with the 162 patches of unfinished/rebase-c84a55145e and factory/source 01 to 12, built by runtime/lab.sh (x86_64, command line half: no windows, Swift or WebKit); cloud container, 4 processors.

Command: `python3 run.py kernel` in `runtime/` (branch `claude/research-runtime`). Runs: 5 on this build today, the same questions wrong each time. What it printed:

```
BAD  host/faults faults 0, zero-filled 0 since the start
BAD  host/inactive 0 inactive pages (238260 active, 3872445 free)
```

## On the joined tree
2026-12-25, 23:30 to 23:59 UTC: **gone**. Build: joined + 07 to 10 (`combined-tree.sh` + `lanes.sh` of 0a504095; 07 to 10 are on `claude/repair-verdicts`), real Darling, x86_64, no windows. System questions wrong: 2 in the older build, 0 now.
