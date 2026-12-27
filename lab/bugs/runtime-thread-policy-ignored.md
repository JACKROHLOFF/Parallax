---
title: Real-time priority for sound threads is accepted and forgotten
area: runtime
status: confirmed
certainty: measured
apps: 107
functions:
counted: upper bound, by imports of thread_policy_set among the 219 surveyed apps
duplicates:
---

## Expected
thread_policy_get() returns what thread_policy_set() set; an unknown flavour is KERN_INVALID_ARGUMENT (XNU, thread_policy.c).

## Actual
Real-time priority for sound threads is accepted and forgotten. What a person meets: crackling sound under load (hypothesis). Where it says hypothesis, no app was seen to do it.

Measured: set and read back: defaults; flavour 9999 accepted.

Where: `src/external/darlingserver/duct-tape/src/thread.c:2562`.

## Evidence
Branch `claude/research-runtime`, folder `lab/runtime`: `kernel/contract.c`, number 16 of `FINDINGS.md`, results in `baseline/`.

## Reproduce
In that folder, with a Darling made by `lab.sh`: `python3 run.py kernel`, the lines with thread_policy. No windows, Swift, ARM or app needed.

## Affected
Sound and video apps: a crackle under load (hypothesis).

## Suggested repair
Needs a decision. Not tried. In Darling's newest source: changed, not checked (read on 2026-12-25, not built).

## Test result
2026-12-25, **confirmed**. Build: Darling c84a55145e with the 162 patches of unfinished/rebase-c84a55145e and factory/source 01 to 12, built by runtime/lab.sh (x86_64, command line half: no windows, Swift or WebKit); cloud container, 4 processors.

Command: `python3 run.py kernel` in `runtime/` (branch `claude/research-runtime`). Runs: 5 on this build today, the same questions wrong each time. What it printed:

```
BAD  task/policy is 0, right: 1
BAD  thread/policy is 0, right: 1
BAD  policy/PRECEDENCE-reads-back is 0, right: 13
BAD  policy/REALTIME-reads-back default 1, period 0 computation 5000000 constraint 10000000, right: 10000000 2000000 5000000
BAD  policy/unknown returned 0x0 ((os/kern) successful), right: 0x4 ((os/kern) invalid argument)
BAD  policy/REALTIME-nonsense returned 0x0 ((os/kern) successful), right: 0x4 ((os/kern) invalid argument)
```

## On the joined tree
2026-12-25, 23:30 to 23:59 UTC: **gone**. Build: joined + 07 to 10 (`combined-tree.sh` + `lanes.sh` of 0a504095; 07 to 10 are on `claude/repair-verdicts`), real Darling, x86_64, no windows. System questions wrong: 6 in the older build, 0 now.
