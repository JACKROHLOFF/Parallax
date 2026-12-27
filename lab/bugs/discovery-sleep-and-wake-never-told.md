---
title: Apps are never told that the computer goes to sleep or wakes up
area: discovery
status: new
certainty: measured
apps: 116
functions: 
counted: apps that asked macOS for it while they were recorded; that they suffer from its absence is a hypothesis
needs: a D-Bus, AppKit without a visible window
duplicates:
---

## Expected
NSWorkspace posts WillSleep, DidWake, ScreensDidSleep, ScreensDidWake and WillPowerOff.

## Actual
The names are defined in `external/cocotron/AppKit/NSWorkspace.m` (89 to 102) and nothing in the source posts one: Darling's newest saved source (get_tree.sh of `claude/compat-research`, laid from base commit 7515f45f), read and not run.

## Evidence
Branch `claude/discovery-audit`, folder `lab/discovery-audit`: `out/waits.json`, made by `waits.py`. Recordings: `farm/reference/seam-*` without the blind lists, 446 recordings.

## Reproduce
`python3 -B waits.py TREE INDEX.json`, or grep the source for the five names. To see it: a program that watches `[[NSWorkspace sharedWorkspace] notificationCenter]`, then `systemctl suspend` on real hardware; on a desk without sleep, a made-up PrepareForSleep signal on a D-Bus of its own.

## Affected
abyssoft-teleport, airsync, athas, battery, bettermouse, bleunlock, cadran, captain, catch, claudebar, cmd, cocoarestclient and 104 more. What people would meet (hypothesis): chats and mail that stay disconnected after waking, timers that are wrong, music that doesn't pause.

## Suggested repair
Listen to logind's `PrepareForSleep` and `PrepareForShutdown` once per app and post the five; ScreensDidSleep from the desktop's idle notice. One listener serves this and the next bug.

## Test result
