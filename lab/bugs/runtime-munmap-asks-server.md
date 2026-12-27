---
title: Every release of memory asks Darling's server, 170 of the 283 questions that starting a program costs
area: runtime
status: confirmed
certainty: measured
apps: 219
functions:
counted: upper bound, by imports of every program among the 219 surveyed apps
duplicates:
---

## Expected
munmap() costs about what the kernel takes: Linux 3 us on the same computer.

## Actual
Every release of memory asks Darling's server, 170 of the 283 questions that starting a program costs. What a person meets: slow starts of helpers (27 to 34 ms each, Linux 1.2 ms).

Measured: munmap 47 us against 3 us; counted with strace for /usr/bin/true.

Where: `src/external/xnu/darling/src/libsystem_kernel/emulation/src/xnu_syscall/bsd/impl/mman/mman.c:569`.

## Evidence
Branch `claude/research-runtime`, folder `lab/runtime`: `speed/boundary.c 'mmap touch munmap', 'spawn true and wait'`, number 7 of `FINDINGS.md`, results in `baseline/`.

## Reproduce
In that folder, with a Darling made by `lab.sh`: `python3 speed/speed.py run OUT.json`, the lines 'mmap touch munmap' and 'spawn true and wait'. No windows, Swift, ARM or app needed.

## Affected
Every start of a program: helpers, shells, build tools.

## Suggested repair
Take over upstream's forget_shared_memory() (mman.c:287 there). Not tried. Repaired in Darling's newest source (read on 2026-12-25, not built).

## Test result
2026-12-25, **confirmed**. Build: Darling c84a55145e with the 162 patches of unfinished/rebase-c84a55145e and factory/source 01 to 12, built by runtime/lab.sh (x86_64, command line half: no windows, Swift or WebKit); cloud container, 4 processors.

Command: `python3 speed/speed.py run OUT.json`, then `show` (5 rounds, the same program on Linux beside it). Microseconds: median, lowest, highest, Linux, times as long:

```
mmap touch munmap                     48.39     29.08     54.49      2.97   16.3
spawn true and wait                30916.00  27922.00  39888.00   1259.26   24.6
```

The count of questions to the server (170 of 283 at a start) is from `strace` earlier the same day and wasn't repeated.

## On the joined tree
2026-12-25, 23:30 to 23:59 UTC: **gone**. Build: joined + 07 to 10 (`combined-tree.sh` + `lanes.sh` of 0a504095; 07 to 10 are on `claude/repair-verdicts`), real Darling, x86_64, no windows. Map, touch, unmap: 2.9 us, Linux 2.8 (older build 48 us); starting `true`: 23.2 ms, was 30.9; a Foundation program 137 ms, was 171.
