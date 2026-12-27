---
title: Apps are never told that the computer is hot or saves power
area: discovery
status: new
certainty: measured
apps: 47
functions: 
counted: apps that asked macOS for it while they were recorded; that they suffer from its absence is a hypothesis
needs: Foundation
duplicates:
---

## Expected
NSProcessInfo posts ThermalStateDidChange and PowerStateDidChange.

## Actual
`external/foundation/src/NSProcessInfo.m` says so itself (362, 369): never posted.

## Evidence
Branch `claude/discovery-audit`, folder `lab/discovery-audit`: `out/waits.json`, made by `waits.py`. Recordings: `farm/reference/seam-*` without the blind lists, 446 recordings.

## Reproduce
Read there. On macOS none of these came while the apps were recorded either, so this is rare.

## Affected
athas, battery, cadran, captain, caskhub, cmd, colamd, electron-fiddle, firezone, fluxdown, ghostex, gitfiend and 35 more

## Suggested repair
power-profiles-daemon tells both on Linux. Low in order.

## Test result
