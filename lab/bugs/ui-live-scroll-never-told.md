---
title: Apps are never told that the user scrolls
area: ui
status: new
certainty: measured
apps: 14
functions:
counted: by imports: surveyed apps that link one of the three notification names
needs: nothing
duplicates:
---

## Expected
NSScrollView posts WillStartLiveScroll, DidLiveScroll and DidEndLiveScroll around scrolling by the user (its documentation).

## Actual
`NSScrollView.m` defines the three names (lines 71 to 76) and nothing in AppKit posts them. `scrollWheel:` (1947) and the scrollers move the document without a word. Read in source.

## Evidence
The names are there and link, so no check of names or empty methods can see it. Source: the merged tree of `claude/clever-clarke-vs4j2n` at 66300ecc (`research/forecast/get_tree.sh` of `claude/compat-research` makes it), paths below `src/external/cocotron/AppKit/`. Counted in `compat/demand/needs-2026-12-24.tar.xz`. Nothing was run in Darling by this agent.

Also found by `discovery-live-scroll-never-told.md`: 10 of 446 recorded apps asked macOS for one of these notices.

## Reproduce
Scroll a list whose app reacts to it. Test: branch `claude/ui-research-vs4j2n`, `lab/ui-research/tests/appkit-scroll-live-notifications.m`; it makes a window but never shows one.

## Affected
alt-tab, betterdisplay, bettertouchtool, cmux, ghostty, iina, iterm2, markdown-preview. What waits for the end of scrolling (loading more, showing or hiding bars, following the newest line of a terminal or chat) happens never or at the wrong time.

## Suggested repair
Post WillStart at the phase Began (or the first press in a scroller), DidLive after each step that the user's event or its coasting caused, DidEnd when the fingers are lifted and nothing coasts any more, or the mouse is let go. A wheel without phases: DidLive only, as the documentation says of devices without phases.

## Test result
