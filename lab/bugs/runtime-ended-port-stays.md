---
title: A port of Foundation stays when it is ended: the call that should release it names no task (0), and the right to receive is never given back
area: runtime
status: confirmed
certainty: measured
apps: 16
functions:
counted: upper bound, by imports of NSMachPort among the 219 surveyed apps
duplicates:
---

## Expected
-[NSPort invalidate] of a port made by +[NSMachPort port] gives back its rights.

## Actual
A port of Foundation stays when it is ended: the call that should release it names no task (0), and the right to receive is never given back. What a person meets: port names pile up in programs that make a port for each job.

Measured: 200 of 200 ports left after invalidate.

Where: `foundation/src/NSPort.m:391`.

## Evidence
Branch `claude/research-runtime`, folder `lab/runtime`: `soak/nsport.m`, number 26 of `FINDINGS.md`, results in `baseline/`.

## Reproduce
In that folder, with a Darling made by `lab.sh`: `bash guest.sh build soak/nsport.m`, then `bash guest.sh run $LAB/probes/nsport`. No windows, Swift, ARM or app needed.

## Affected
Apps that make a port for each job.

## Suggested repair
None yet. Still open in Darling's newest source (read on 2026-12-25, not built).

## Test result
2026-12-25, **confirmed**. Build: Darling c84a55145e with the 162 patches of unfinished/rebase-c84a55145e and factory/source 01 to 12, built by runtime/lab.sh (x86_64, command line half: no windows, Swift or WebKit); cloud container, 4 processors.

Command: `bash guest.sh build soak/nsport.m` and `guest.sh run`, 3 runs, 200 rounds of each line. After `invalidate` 200 to 208 of 200 ports are left in every run (the few more belong to the program itself):

```
NSMachPort             ports +200 blocks +1401 bytes +135584
NSMachPort invalidated ports +203 blocks +0 bytes -80
```

## On the joined tree
2026-12-25, 23:30 to 23:59 UTC: **partly**. Build: joined + 07 to 10 (`combined-tree.sh` + `lanes.sh` of 0a504095; 07 to 10 are on `claude/repair-verdicts`), real Darling, x86_64, no windows. Nsport.m, 3 runs of 200 rounds: 200 to 205 ports stay after `invalidate`; a thread that ends no longer leaves one.
