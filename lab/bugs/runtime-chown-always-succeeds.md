---
title: chown says yes and does nothing, for a missing file too
area: runtime
status: confirmed
certainty: measured
apps: 169
functions:
counted: upper bound, by imports of chown family among the 219 surveyed apps
duplicates:
---

## Expected
chown(2): ENOENT for a missing file, EBADF for a bad descriptor, EPERM without the right.

## Actual
chown says yes and does nothing, for a missing file too. What a person meets: installers and copies believe it.

Measured: fchown(-1) = 0.

Where: `src/external/xnu/darling/src/libsystem_kernel/emulation/src/xnu_syscall/bsd/impl/unistd/fchown.c:7, fchownat.c:15, lchown.c:10`.

## Evidence
Branch `claude/research-runtime`, folder `lab/runtime`: `kernel/contract.c`, number 15 of `FINDINGS.md`, results in `baseline/`.

## Reproduce
In that folder, with a Darling made by `lab.sh`: `python3 run.py kernel`, the lines with chown. No windows, Swift, ARM or app needed.

## Affected
Installers, archivers, copying tools.

## Suggested repair
Answer EBADF and ENOENT first; the rest needs a decision. Not tried. Still open in Darling's newest source (read on 2026-12-25, not built).

## Test result
2026-12-25, **confirmed**. Build: Darling c84a55145e with the 162 patches of unfinished/rebase-c84a55145e and factory/source 01 to 12, built by runtime/lab.sh (x86_64, command line half: no windows, Swift or WebKit); cloud container, 4 processors.

Command: `python3 run.py kernel` in `runtime/` (branch `claude/research-runtime`). Runs: 5 on this build today, the same questions wrong each time. What it printed:

```
BAD  owner/fchown-bad-fd returned 0, errno 0 (Undefined error: 0), right: -1, errno 9 (Bad file descriptor)
BAD  owner/chown-missing returned 0, errno 0 (Undefined error: 0), right: -1, errno 2 (No such file or directory)
BAD  owner/lchown-missing returned 0, errno 0 (Undefined error: 0), right: -1, errno 2 (No such file or directory)
BAD  owner/fchownat-missing returned 0, errno 0 (Undefined error: 0), right: -1, errno 2 (No such file or directory)
BAD  owner/chown-null returned 0, errno 0 (Undefined error: 0), right: -1, errno 14 (Bad address)
BAD  owner/chown-does-it-or-fails returned 0 (errno 0), and the owner is 0, right: 12345, or -1 and EPERM
```

## On the joined tree
2026-12-25, 23:30 to 23:59 UTC: **partly**. Build: joined + 07 to 10 (`combined-tree.sh` + `lanes.sh` of 0a504095; 07 to 10 are on `claude/repair-verdicts`), real Darling, x86_64, no windows. System questions wrong: 6 in the older build, 1 now: owner/chown-does-it-or-fails.
