---
title: A signal costs five questions to the server
area: runtime
status: confirmed
certainty: measured
apps: 191
functions:
counted: upper bound, by imports of signal or sigaction among the 219 surveyed apps
duplicates:
---

## Expected
A signal to oneself costs about what the kernel takes: Linux 1.2 us on the same computer.

## Actual
A signal costs five questions to the server. What a person meets: slow in programs that live by signals (Go, Java, Mono: hypothesis).

Measured: 131 us against 1.2 us.

Where: `src/external/xnu/darling/src/libsystem_kernel/emulation/src/linux_premigration/signal/sigexc.c`.

## Evidence
Branch `claude/research-runtime`, folder `lab/runtime`: `speed/boundary.c 'signal to itself'`, number 21 of `FINDINGS.md`, results in `baseline/`.

## Reproduce
In that folder, with a Darling made by `lab.sh`: `python3 speed/speed.py run OUT.json`, the line 'signal to itself'. No windows, Swift, ARM or app needed.

## Affected
Go, Java, Mono (hypothesis).

## Suggested repair
None yet. Not looked up in Darling's newest source.

## Test result
2026-12-25, **confirmed**. Build: Darling c84a55145e with the 162 patches of unfinished/rebase-c84a55145e and factory/source 01 to 12, built by runtime/lab.sh (x86_64, command line half: no windows, Swift or WebKit); cloud container, 4 processors.

Command: `python3 speed/speed.py run OUT.json`, then `show` (5 rounds, the same program on Linux beside it). Microseconds: median, lowest, highest, Linux, times as long:

```
signal to itself                     157.42    130.67    207.82      1.26  124.7
```

## On the joined tree
2026-12-25, 23:30 to 23:59 UTC: **still there**. Build: joined + 07 to 10 (`combined-tree.sh` + `lanes.sh` of 0a504095; 07 to 10 are on `claude/repair-verdicts`), real Darling, x86_64, no windows. A signal to itself: 154 us, Linux 1.3 (older build 157).
