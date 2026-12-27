---
title: An event that is triggered while it is switched off is lost
area: runtime
status: confirmed
certainty: measured
apps: 132
functions:
counted: upper bound, by imports of kevent (EVFILT_USER can't be told apart) among the 219 surveyed apps
duplicates:
---

## Expected
kqueue(2): NOTE_TRIGGER on a disabled EVFILT_USER event is delivered once it is enabled; trigger and EV_ENABLE in one call work.

## Actual
No event in either case.

Where: `src/external/libkqueue/src/linux/user.c:198, src/common/kevent.c:234`.

## Evidence
Branch `claude/research-runtime`, folder `lab/runtime`: `kernel/contract.c`, answers in `kernel/contract-2026-12-25.txt` (the lines with `kq/ENABLE`), more in `kernel/SURFACE.md`.

## Reproduce
In that folder, with a Darling made by `lab.sh`: `python3 run.py kernel`, the lines with `kq/ENABLE`. No windows, Swift, ARM or app needed.

## Affected
Programs with event loops of their own sleep on. libdispatch isn't touched.

## Suggested repair
Keep the trigger while disabled, and look at it in EV_ENABLE. Not tried.

## Test result
2026-12-25, **confirmed**. Build: Darling c84a55145e with the 162 patches of unfinished/rebase-c84a55145e and factory/source 01 to 12, built by runtime/lab.sh (x86_64, command line half: no windows, Swift or WebKit); cloud container, 4 processors.

Command: `python3 run.py kernel` in `runtime/` (branch `claude/research-runtime`). Runs: 5 on this build today, the same questions wrong each time. What it printed:

```
BAD  kq/ENABLE-after-a-trigger is 0, right: 1
BAD  kq/ENABLE-with-a-trigger is 0, right: 1
```

## On the joined tree
2026-12-25, 23:30 to 23:59 UTC: **gone**. Build: joined + 07 to 10 (`combined-tree.sh` + `lanes.sh` of 0a504095; 07 to 10 are on `claude/repair-verdicts`), real Darling, x86_64, no windows. System questions wrong: 2 in the older build, 0 now.
