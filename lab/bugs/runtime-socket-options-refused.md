---
title: Connection limits and other socket options of macOS are refused
area: runtime
status: confirmed
certainty: measured
apps: 158
functions:
counted: upper bound, by imports of setsockopt among the 219 surveyed apps
duplicates:
---

## Expected
TCP_CONNECTIONTIMEOUT, TCP_NOTSENT_LOWAT, TCP_NOPUSH, SO_NREAD, LOCAL_PEERPID work; SO_RCVBUF reads back what was set.

## Actual
EOPNOTSUPP for these; the buffer sizes read back doubled; an unknown option is EINVAL, not ENOPROTOOPT.

Where: `src/external/xnu/darling/src/libsystem_kernel/emulation/src/conversion/network/getsockopt.c:7-187`.

## Evidence
Branch `claude/research-runtime`, folder `lab/runtime`: `kernel/contract.c`, answers in `kernel/contract-2026-12-25.txt` (the lines with `socket/`), more in `kernel/SURFACE.md`.

## Reproduce
In that folder, with a Darling made by `lab.sh`: `python3 run.py kernel`, the lines with `socket/`. No windows, Swift, ARM or app needed.

## Affected
Apps' own time limits for connections are not kept (hypothesis).

## Suggested repair
Most have a Linux option of the same meaning (TCP_USER_TIMEOUT, TCP_NOTSENT_LOWAT, TCP_CORK, FIONREAD, SO_PEERCRED). Not tried.

## Test result
2026-12-25, **confirmed**. Build: Darling c84a55145e with the 162 patches of unfinished/rebase-c84a55145e and factory/source 01 to 12, built by runtime/lab.sh (x86_64, command line half: no windows, Swift or WebKit); cloud container, 4 processors.

Command: `python3 run.py kernel` in `runtime/` (branch `claude/research-runtime`). Runs: 5 on this build today, the same questions wrong each time. What it printed:

```
BAD  socket/SO_NREAD is -1022, right: 3
BAD  socket/PEERPID is -1102, right: 77
BAD  socket/RCVBUF-reads-back is 131072, right: 65536
BAD  socket/SNDBUF-reads-back is 131072, right: 65536
BAD  socket/TCP_NOPUSH failed: errno 45 (Operation not supported)
BAD  socket/TCP_NOTSENT_LOWAT failed: errno 45 (Operation not supported)
BAD  socket/TCP_CONNECTIONTIMEOUT failed: errno 45 (Operation not supported)
BAD  socket/TCP_CONNECTION_INFO failed: errno 45 (Operation not supported)
BAD  socket/unknown-option returned -1, errno 22 (Invalid argument), right: -1, errno 42 (Protocol not available)
```

## On the joined tree
2026-12-25, 23:30 to 23:59 UTC: **gone**. Build: joined + 07 to 10 (`combined-tree.sh` + `lanes.sh` of 0a504095; 07 to 10 are on `claude/repair-verdicts`), real Darling, x86_64, no windows. System questions wrong: 9 in the older build, 0 now.
