---
title: A flick on the touchpad stops dead in every app that scrolls by itself
area: ui
status: new
certainty: measured
apps: 80
functions:
counted: upper bound, by selectors: surveyed apps that ask an event for its momentumPhase and implement scrollWheel: themselves; 104 ask for it at all
needs: windows
duplicates:
---

## Expected
After the fingers are lifted macOS goes on sending scroll events with `momentumPhase` Began, Changed and Ended to the view under the pointer (NSEvent documentation of momentumPhase). Chromium, Qt and games let these move their content.

## Actual
Nobody makes such events. `kCGScrollWheelEventMomentumPhase` is only read when events are joined (`CoreGraphics/CGEventStream.m` line 76). The coasting is a timer inside `-[NSScrollView scrollWheel:]` (`NSScrollView.m` line 1947, mode 2), so only NSScrollView's own documents coast. An app's own view gets phase Ended and then nothing. Read in source; how a flick feels in such an app wasn't tried.

## Evidence
`appkit-precise-scroll-events` checks that a precise event has no momentum phase, which is right for the fingers' part, and no test asks for what comes after. Source: the merged tree of `claude/clever-clarke-vs4j2n` at 66300ecc (`research/forecast/get_tree.sh` of `claude/compat-research` makes it), paths below `src/external/cocotron/AppKit/`. Counted in `compat/demand/needs-2026-12-24.tar.xz`. Nothing was run in Darling by this agent.

## Reproduce
Flick with two fingers in a Chromium-based app or a Qt app, against the same in a list. Can't be tested without windows and a touchpad or the compositor's virtual pointer (`appkit-wayland-finger-scroll.sh` has one: after its gesture, count events with a momentum phase; there have to be some, falling to 0, the last with Ended).

## Affected
1password, anki, audacity, bitwarden, blender, brave-browser, bruno, burp-suite and most Electron apps: long pages and lists move only as far as the fingers do. our Linux desktop runs on a MacBook, so this is the ordinary way to scroll there.

## Suggested repair
Make the coasting where the events are made (CoreGraphics' Wayland and X11 input: after the axis stop, synthesize decaying scroll events with momentum phases until a new touch, a click or the end), and let NSScrollView follow these events instead of its own timer.

## Test result
