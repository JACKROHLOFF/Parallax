---
title: Everything read from JSON stays in memory for ever
area: runtime
status: confirmed
certainty: measured
apps: 129
functions:
counted: upper bound, by imports of NSJSONSerialization among the 219 surveyed apps
duplicates:
---

## Expected
JSONObjectWithData: hands out an autoreleased object (Cocoa's naming rule): it goes with its pool.

## Actual
Everything read from JSON stays in memory for ever. What a person meets: memory grows with every answer from a server.

Measured: 1 block for [], 6 for [{"k":"v"}], each time; repaired 0.

Where: `src/external/foundation/src/NSJSONSerialization.m:166 (no autorelease), :401 (keys never released)`.

## Evidence
Branch `claude/research-runtime`, folder `lab/runtime`: `soak/soak.m json`, number 4 of `FINDINGS.md`, results in `baseline/`.

## Reproduce
In that folder, with a Darling made by `lab.sh`: `python3 soak/soak.py run OUT.json json`. No windows, Swift, ARM or app needed.

## Affected
Chat, mail and sync apps: memory grows with every answer from a server.

## Suggested repair
`runtime/soak/proposed.patch` on `claude/research-runtime`: built and tried here, its program passes; nobody has reviewed it. In Darling's newest source: written anew; its result is autoreleased (read on 2026-12-25, not built).

## Test result
2026-12-25, **confirmed**. Build: Darling c84a55145e with the 162 patches of unfinished/rebase-c84a55145e and factory/source 01 to 12, built by runtime/lab.sh (x86_64, command line half: no windows, Swift or WebKit); cloud container, 4 processors.

Command: `python3 soak/soak.py run OUT.json json` in `runtime/` (branch `claude/research-runtime`). Each operation runs in two or three lengths (from 1,000 or 2,000 rounds up); what stays must grow with them. What is left for each 1,000 rounds:

```
json                     8.1 us  resident-KB 269.3
```

## On the joined tree
2026-12-25, 23:30 to 23:59 UTC: **gone**. Build: joined + 07 to 10 (`combined-tree.sh` + `lanes.sh` of 0a504095; 07 to 10 are on `claude/repair-verdicts`), real Darling, x86_64, no windows. Json: nothing left.
