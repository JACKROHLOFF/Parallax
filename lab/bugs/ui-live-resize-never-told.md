---
title: An app is never told that its window is being resized by hand
area: ui
status: new
certainty: measured
apps: 105
functions:
counted: upper bound, by selectors: of 219 surveyed apps, those that implement viewWillStartLiveResize, viewDidEndLiveResize or the two window delegate methods, ask inLiveResize, or name the notifications
needs: windows
duplicates:
---

## Expected
`windowWillStartLiveResize:` and `windowDidEndLiveResize:`, the two view methods, and `inLiveResize` in between (NSWindow and NSView documentation). Apps draw a cheap picture while the edge moves and the good one at the end, and save the size at the end.

## Actual
`NSWindow.m`: only AppKit's own loop calls `platformWindowWillBeginSizing:` and `platformWindowDidEndSizing:` (`_resizeWithEvent:`, lines 2234 and 2251). Before it gets there it hands the resize to the window system (`resizeByWindowSystemInDirection:`) and returns. A resize that the compositor or window manager begins never comes by there at all. `Wayland.backend/WaylandWindow.m` knows that a resize goes on (`configure->resizing`, `_pendingResizing`, line 2163) and uses it only to decide about the size. `kCGSToplevelEventWillBeginSizing` and `...DidEndSizing` (`CGSWindow.h` 39 and 40) exist; nobody sends or handles them. Read in source.

## Evidence
No existing test asks for these calls in a resize by hand. Source: the merged tree of `claude/clever-clarke-vs4j2n` at 66300ecc (`research/forecast/get_tree.sh` of `claude/compat-research` makes it), paths below `src/external/cocotron/AppKit/`. Counted in `compat/demand/needs-2026-12-24.tar.xz`. Nothing was run in Darling by this agent.

## Reproduce
Drag a window's edge. Test: branch `claude/ui-research-vs4j2n`, `lab/ui-research/tests/appkit-window-live-resize-by-hand.m`: it waits for a drag that a harness or a person makes, and says SKIP without one. **No windowless test covers this**: the fault is that the backend says nothing.

## Affected
Apps that wait for the end to lay out again, to redraw sharply or to save (terminals, web views, editors, players). What each one does without the calls wasn't looked at.

## Suggested repair
In the Wayland window, when `_pendingResizing` turns on or off in an applied configure, tell the window through its delegate calls (`platformWindowWillBeginSizing:`, `platformWindowDidEndSizing:`), the end also when the window is unmapped. X11 has no such flag: begin with the first ConfigureNotify after `_NET_WM_MOVERESIZE` or with a second change of size within a short time, end when none came for some 200 ms (a guess to be tried).

## Test result
