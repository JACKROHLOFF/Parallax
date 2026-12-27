---
title: A hint about memory erases it
area: runtime
status: confirmed
certainty: measured
apps: 117
functions:
counted: upper bound, by imports of madvise or posix_madvise among the 219 surveyed apps
duplicates:
---

## Expected
macOS's madvise(2): MADV_DONTNEED is a hint, 'the memory will not be needed soon'; the contents stay.

## Actual
A hint about memory erases it. What a person meets: wrong data in caches, databases and allocators that give the hint.

Measured: 'D' written, 0 read back.

Where: `src/external/xnu/darling/src/libsystem_kernel/emulation/src/xnu_syscall/bsd/impl/mman/madvise.c:201`.

## Evidence
Branch `claude/research-runtime`, folder `lab/runtime`: `kernel/contract.c`, number 10 of `FINDINGS.md`, results in `baseline/`.

## Reproduce
In that folder, with a Darling made by `lab.sh`: `python3 run.py kernel`, the lines with madvise. No windows, Swift, ARM or app needed.

## Affected
Databases, caches and allocators that give the hint.

## Suggested repair
Upstream's MADV_COLD. Not tried. Repaired in Darling's newest source (read on 2026-12-25, not built).

## Test result
2026-12-25, **confirmed**. Build: Darling c84a55145e with the 162 patches of unfinished/rebase-c84a55145e and factory/source 01 to 12, built by runtime/lab.sh (x86_64, command line half: no windows, Swift or WebKit); cloud container, 4 processors.

Command: `python3 run.py kernel` in `runtime/` (branch `claude/research-runtime`). Runs: 5 on this build today, the same questions wrong each time. What it printed:

```
BAD  madvise/DONTNEED-keeps-what-is-there is 0, right: 68
BAD  madvise/posix-DONTNEED-keeps-it is 0, right: 69
BAD  madvise/DONTNEED-keeps-a-private-change is 0, right: 80
BAD  madvise/unknown returned 0, errno 0 (Undefined error: 0), right: -1, errno 22 (Invalid argument)
```

## On the joined tree
2026-12-25, 23:30 to 23:59 UTC: **gone**. Build: joined + 07 to 10 (`combined-tree.sh` + `lanes.sh` of 0a504095; 07 to 10 are on `claude/repair-verdicts`), real Darling, x86_64, no windows. System questions wrong: 4 in the older build, 0 now.
