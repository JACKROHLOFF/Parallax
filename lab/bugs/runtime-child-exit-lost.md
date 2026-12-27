---
title: The end of a helper that ended quickly is never told: waiting for it can last for ever
area: runtime
status: confirmed
certainty: measured
apps: 152
functions:
counted: upper bound, by imports of NSTask among the 219 surveyed apps
duplicates:
---

## Expected
kevent(2): EVFILT_PROC with NOTE_EXIT tells of a child that has ended but wasn't waited for, also when it ended before the registration.

## Actual
The end of a helper that ended quickly is never told: waiting for it can last for ever. What a person meets: freeze.

Measured: exit_source_late 5 of 5; repaired 0 of 5.

Where: `src/external/libkqueue/src/common/kevent.c:154`.

## Evidence
Branch `claude/research-runtime`, folder `lab/runtime`: `stress/exit_source_late.c`, number 2 of `FINDINGS.md`, results in `baseline/`.

**The proposed repair was reviewed** (`claude/workflows-and-review`, `lab/workflows/review/REVIEW.md`): the libkqueue hunks turn every failure into ESRCH; upstream's own change (92d42acb50) keeps the reason and makes them needless. The kqueue and fork repair is upstream now too (`62cf8b917`).

## Reproduce
In that folder, with a Darling made by `lab.sh`: `python3 run.py stress exit_source_late -n 5` (30 to 60 s a run). No windows, Swift, ARM or app needed.

## Affected
NSTask's end notices and dispatch sources of helpers that finish at once.

## Suggested repair
`runtime/stress/proposed.patch` on `claude/research-runtime`: built and tried here, its program passes; nobody has reviewed it. Repaired in Darling's newest source (read on 2026-12-25, not built).

## Test result
2026-12-25, **confirmed**. Build: Darling c84a55145e with the 162 patches of unfinished/rebase-c84a55145e and factory/source 01 to 12, built by runtime/lab.sh (x86_64, command line half: no windows, Swift or WebKit); cloud container, 4 processors.

Command: `python3 run.py stress exit_source_late -n 5` in `runtime/` (branch `claude/research-runtime`). What it printed, failed runs of all runs:

```
exit_source_late       5 of 5 failed  BAD  end-of-a-zombie round 1: no event within 5 s; BAD  end-of-a-zombie round 4: no event within 5 s
```

A run without the line `END` counts as failed: it crashed ("no end", code 138 or 139 is a crash) or stood still for 20 seconds.

## On the joined tree
2026-12-25, 23:30 to 23:59 UTC: **gone**. Build: joined (`combined-tree.sh` + `lanes.sh` of 0a504095; 07 to 10 are on `claude/repair-verdicts`), real Darling, x86_64, no windows. Exit_source_late: 0 of 3 without the lanes, 0 of 3 joined, 0 of 3 with 07 and 08.
