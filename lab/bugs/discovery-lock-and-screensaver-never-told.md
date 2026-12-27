---
title: Apps are never told that the screen is locked, unlocked or that the user is away
area: discovery
status: new
certainty: measured
apps: 49
functions: 
counted: apps that asked macOS for it while they were recorded; that they suffer from its absence is a hypothesis
needs: a D-Bus
duplicates:
---

## Expected
macOS sends `com.apple.screenIsLocked`, `screenIsUnlocked`, `screensaver.didstart`, `didstop` to all apps, and NSWorkspace posts SessionDidResignActive and DidBecomeActive.

## Actual
The four names stand nowhere in the source, the two of NSWorkspace are only defined: Darling's newest saved source (get_tree.sh of `claude/compat-research`, laid from base commit 7515f45f), read and not run.

## Evidence
Branch `claude/discovery-audit`, folder `lab/discovery-audit`: `out/waits.json`, made by `waits.py`. Recordings: `farm/reference/seam-*` without the blind lists, 446 recordings.

## Reproduce
`waits.py`, or grep for the names. To see it: a program that watches NSDistributedNotificationCenter while `loginctl lock-session` runs.

## Affected
abyssoft-teleport, atoll, battery, bettermouse, bleunlock, captain, claudebar, colamd, electron-fiddle, fluor, fsnotes, gitfiend and 37 more. Password managers and time trackers among them would stay open or go on counting (hypothesis).

## Suggested repair
logind's `Lock`, `Unlock` and the session's `LockedHint`, with the listener of the bug before.

## Test result
