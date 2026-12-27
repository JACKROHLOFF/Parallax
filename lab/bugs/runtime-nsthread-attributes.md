---
title: NSThread starts its threads without their attributes: each leaves its stack behind, and setStackSize: does nothing
area: runtime
status: confirmed
certainty: measured
apps: 179
functions:
counted: upper bound, by imports of NSThread among the 219 surveyed apps
duplicates:
---

## Expected
NSThread's stackSize sets the size of the thread's stack, and the stack goes with the thread.

## Actual
NSThread starts its threads without their attributes: each leaves its stack behind, and setStackSize: does nothing. What a person meets: memory grows 4 KB a thread; deep recursion crashes where a larger stack was asked for (hypothesis). Where it says hypothesis, no app was seen to do it.

Measured: 4.1 MB for 1,000 threads; repaired 0.1 MB.

Where: `src/external/foundation/src/NSThread.m:424 (NULL for &_attr)`.

## Evidence
Branch `claude/research-runtime`, folder `lab/runtime`: `soak/soak.m nsthread`, number 9 of `FINDINGS.md`, results in `baseline/`.

**The proposed repair was reviewed** (`claude/workflows-and-review`, `lab/workflows/review/REVIEW.md`): with it, `performSelector:onThread:` to a thread that has ended runs on a new thread (0 of 6 before, 6 of 6 after). `thread-ended-calls.patch` there mends that; take both together.

## Reproduce
In that folder, with a Darling made by `lab.sh`: `python3 soak/soak.py run OUT.json nsthread`. No windows, Swift, ARM or app needed.

## Affected
Apps that use NSThread; deep recursion on such a thread (hypothesis).

## Suggested repair
`runtime/soak/proposed.patch` on `claude/research-runtime`: built and tried here, its program passes; nobody has reviewed it. Repaired in Darling's newest source (read on 2026-12-25, not built).

## Test result
2026-12-25, **confirmed**. Build: Darling c84a55145e with the 162 patches of unfinished/rebase-c84a55145e and factory/source 01 to 12, built by runtime/lab.sh (x86_64, command line half: no windows, Swift or WebKit); cloud container, 4 processors.

Command: `python3 soak/soak.py run OUT.json nsthread` in `runtime/` (branch `claude/research-runtime`). Each operation runs in two or three lengths (from 1,000 or 2,000 rounds up); what stays must grow with them. What is left for each 1,000 rounds:

```
nsthread               268.3 us  mappings 2888, resident-KB 4098.7, port-names 1000
```

1,000 stacks and port names stay, 4 KB each. That `setStackSize:` does nothing was read in the source, not run; that apps crash by it is a hypothesis.

## On the joined tree
2026-12-25, 23:30 to 23:59 UTC: **gone; such threads are detached, as on macOS 27.3**. Build: joined + 07 to 10 (`combined-tree.sh` + `lanes.sh` of 0a504095; 07 to 10 are on `claude/repair-verdicts`), real Darling, x86_64, no windows. Nsthread: nothing left.
