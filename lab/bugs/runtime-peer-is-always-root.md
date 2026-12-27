---
title: A program asking who is at the other end of a local socket is always told: root
area: runtime
status: confirmed
certainty: measured
apps: 39
functions:
counted: upper bound, by imports of getpeereid or getsockopt with LOCAL_PEERCRED among the 219 surveyed apps
duplicates:
---

## Expected
getpeereid(3): the effective user and group of the peer.

## Actual
A peer with user 501 is reported as user 0; no groups. The source says "Simulate euid 0".

Where: `src/external/xnu/darling/src/libsystem_kernel/emulation/src/conversion/network/getsockopt.c:13`.

## Evidence
Branch `claude/research-runtime`, folder `lab/runtime`: `kernel/contract.c`, answers in `kernel/contract-2026-12-25.txt` (the lines with `socket/PEERCRED`), more in `kernel/SURFACE.md`.

## Reproduce
In that folder, with a Darling made by `lab.sh`: `python3 run.py kernel`, the lines with `socket/PEERCRED`. No windows, Swift, ARM or app needed.

## Affected
Security: a helper that trusts root trusts everyone, one that lets in only its own user refuses everyone.

## Suggested repair
Ask Linux with SO_PEERCRED and hand that on. Not tried.

## Test result
2026-12-25, **confirmed**. Build: Darling c84a55145e with the 162 patches of unfinished/rebase-c84a55145e and factory/source 01 to 12, built by runtime/lab.sh (x86_64, command line half: no windows, Swift or WebKit); cloud container, 4 processors.

Command: `python3 run.py kernel` in `runtime/` (branch `claude/research-runtime`). Runs: 5 on this build today, the same questions wrong each time. What it printed:

```
BAD  socket/PEERCRED-groups 0 groups, the first 0, right: one or more, 0
BAD  socket/PEERCRED-of-another-user a peer with uid 501 is reported as root (uid 0)
```

## On the joined tree
2026-12-25, 23:30 to 23:59 UTC: **gone**. Build: joined + 07 to 10 (`combined-tree.sh` + `lanes.sh` of 0a504095; 07 to 10 are on `claude/repair-verdicts`), real Darling, x86_64, no windows. System questions wrong: 2 in the older build, 0 now.
