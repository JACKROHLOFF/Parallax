---
title: Every pipe and every file opened through NSFileHandle stays open until the app ends, and so does each pipe given to an NSTask
area: runtime
status: confirmed
certainty: measured
apps: 135
functions:
counted: upper bound, by imports of NSPipe or NSFileHandle among the 219 surveyed apps
duplicates:
---

## Expected
Apple's documentation of NSFileHandle: a handle from fileHandleForReadingAtPath: and the like owns its descriptor and closes it when it is released.

## Actual
Every pipe and every file opened through NSFileHandle stays open until the app ends, and so does each pipe given to an NSTask. What a person meets: files stay open, a reader of a pipe may never see its end; after about 20,000 no file opens.

Measured: 1,000 descriptors left of 1,000 rounds, each of file-handle, pipe, nstask; repaired 0.

Where: `src/external/foundation/src/NSFileHandle.m:679 (owns-flag never set), :1876 (no autorelease); NSTask.m launch (copy never released)`.

## Evidence
Branch `claude/research-runtime`, folder `lab/runtime`: `soak/soak.m file-handle, pipe, nstask`, number 3 of `FINDINGS.md`, results in `baseline/`.

## Reproduce
In that folder, with a Darling made by `lab.sh`: `python3 soak/soak.py run OUT.json file-handle pipe nstask`. No windows, Swift, ARM or app needed.

## Affected
Long sessions of apps that read many files or start many helpers.

## Suggested repair
`runtime/soak/proposed.patch` on `claude/research-runtime`: built and tried here, its program passes; nobody has reviewed it. Still open in Darling's newest source (read on 2026-12-25, not built).

## Test result
2026-12-25, **confirmed**. Build: Darling c84a55145e with the 162 patches of unfinished/rebase-c84a55145e and factory/source 01 to 12, built by runtime/lab.sh (x86_64, command line half: no windows, Swift or WebKit); cloud container, 4 processors.

Command: `python3 soak/soak.py run OUT.json file-handle pipe nstask` in `runtime/` (branch `claude/research-runtime`). Each operation runs in two or three lengths (from 1,000 or 2,000 rounds up); what stays must grow with them. What is left for each 1,000 rounds:

```
file-handle             14.8 us  descriptors 1000
pipe                     6.4 us  resident-KB 510.7, descriptors 1000
nstask               42189.2 us  mappings 10, resident-KB 1066.7, descriptors 1003.3, threads 3.3
```

## On the joined tree
2026-12-25, 23:30 to 23:59 UTC: **not settled**. Build: joined + 07 to 10 (`combined-tree.sh` + `lanes.sh` of 0a504095; 07 to 10 are on `claude/repair-verdicts`), real Darling, x86_64, no windows. File-handle: nothing left; pipe: nothing left; nstask: not settled (nstask leaves less than can be told: too slow in the time given).
