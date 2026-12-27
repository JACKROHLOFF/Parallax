---
title: Apps are never told that a new day began or the clock was set
area: discovery
status: new
certainty: measured
apps: 5
functions: 
counted: apps that asked macOS for it while they were recorded; that they suffer from its absence is a hypothesis
needs: Foundation
duplicates:
---

## Expected
NSCalendarDayChangedNotification comes at midnight, NSSystemClockDidChangeNotification when the clock is set.

## Actual
Defined in `external/corefoundation/NSCalendar.m:20` and `NSDate.m:13`, posted nowhere: Darling's newest saved source (get_tree.sh of `claude/compat-research`, laid from base commit 7515f45f), read and not run.

## Evidence
Branch `claude/discovery-audit`, folder `lab/discovery-audit`: `out/waits.json`, made by `waits.py`. Recordings: `farm/reference/seam-*` without the blind lists, 446 recordings.

## Reproduce
No windows needed: a program with a run loop that watches both, started at 23:59:55 of a faked clock (a sandbox with its own time), or while the clock is set.

## Affected
cadran, darkline, dot, onit-sidekick, wallpapermachine. Calendars and to-do lists would show yesterday (hypothesis).

## Suggested repair
A timerfd with TFD_TIMER_CANCEL_ON_SET tells both on Linux.

## Test result
