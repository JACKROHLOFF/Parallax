---
title: Scroll views never say that a person scrolls
area: discovery
status: new
certainty: measured
apps: 10
functions: 
counted: apps that asked macOS for it while they were recorded; that they suffer from its absence is a hypothesis
needs: windows
duplicates: ui-live-scroll-never-told
---

## Expected
NSScrollView posts WillStartLiveScroll, DidLiveScroll and DidEndLiveScroll around scrolling by hand.

## Actual
Defined in `external/cocotron/AppKit/NSScrollView.m` (71 to 76), posted nowhere: Darling's newest saved source (get_tree.sh of `claude/compat-research`, laid from base commit 7515f45f), read and not run.

## Evidence
Branch `claude/discovery-audit`, folder `lab/discovery-audit`: `out/waits.json`, made by `waits.py`. Recordings: `farm/reference/seam-*` without the blind lists, 446 recordings.

## Reproduce
A window with a scroll view, an observer of the three, one turn of the wheel.

## Affected
calyx, flowvision, lyricsx, macdown-3000, macshot-offline, shichizip, shichizip-zs, tablepro, wallpapermachine, yuzeguitarist-deck. Lists that load more, headers that hide and lyrics that stop following hang on it (hypothesis).

## Suggested repair
Post them in `scrollWheel:` by the phases of the event, and in the scroller's tracking. Documented behaviour, one file.

## Test result
