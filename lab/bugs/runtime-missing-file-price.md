---
title: Asking for a file that isn't there costs nine system calls
area: runtime
status: confirmed
certainty: measured
apps: 193
functions:
counted: upper bound, by imports of stat or access among the 219 surveyed apps
duplicates:
---

## Expected
stat() of a missing file costs about what the kernel takes: Linux 0.3 us on the same computer.

## Actual
Asking for a file that isn't there costs nine system calls. What a person meets: slow starts of apps that look in many places (Python, Node: hypothesis).

Measured: 9.4 us against 0.3 us; a file that is there 4.3 against 0.4.

Where: `src/external/xnu/darling/src/libsystem_kernel/emulation/src/the path lookup (vchroot)`.

## Evidence
Branch `claude/research-runtime`, folder `lab/runtime`: `speed/boundary.c 'stat, no such file'`, number 22 of `FINDINGS.md`, results in `baseline/`.

## Reproduce
In that folder, with a Darling made by `lab.sh`: `python3 speed/speed.py run OUT.json`, the lines with stat. No windows, Swift, ARM or app needed.

## Affected
Python, Node and other programs that look in many places at their start (hypothesis).

## Suggested repair
None yet. Not looked up in Darling's newest source.

## Test result
2026-12-25, **confirmed**. Build: Darling c84a55145e with the 162 patches of unfinished/rebase-c84a55145e and factory/source 01 to 12, built by runtime/lab.sh (x86_64, command line half: no windows, Swift or WebKit); cloud container, 4 processors.

Command: `python3 speed/speed.py run OUT.json`, then `show` (5 rounds, the same program on Linux beside it). Microseconds: median, lowest, highest, Linux, times as long:

```
stat, no such file                     9.25      8.96     13.53      0.23   40.9
stat                                   4.22      4.14      4.52      0.31   13.4
```

The number of system calls (nine) is from `strace` earlier the same day.

## On the joined tree
2026-12-25, 23:30 to 23:59 UTC: **still there**. Build: joined + 07 to 10 (`combined-tree.sh` + `lanes.sh` of 0a504095; 07 to 10 are on `claude/repair-verdicts`), real Darling, x86_64, no windows. Asking for a file that isn't there: 11.4 us, Linux 0.26 (44 times; older build 41 times).
