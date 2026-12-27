---
title: Apps are never told that another desktop is in front
area: discovery
status: new
certainty: measured
apps: 37
functions: 
counted: apps that asked macOS for it while they were recorded; that they suffer from its absence is a hypothesis
needs: windows
duplicates:
---

## Expected
NSWorkspace posts NSWorkspaceActiveSpaceDidChange when another space comes to the front. In 6 of the 37 recordings that asked, it came while they were recorded.

## Actual
The name is defined in `external/cocotron/AppKit/NSWorkspace.m` 85 and nothing in the source posts it. `-[NSWindow isOnActiveSpace]` answers YES always (NSWindow.m 3002). Darling's newest saved source (get_tree.sh of `claude/compat-research`, laid from base commit 7515f45f), read and not run.

## Evidence
Branch `claude/discovery-audit`, folder `lab/discovery-audit`: `out/waits.json`, made by `waits.py`. Recordings: `farm/reference/seam-*` without the blind lists, 500 recordings with lists 16 and 17.

## Reproduce
A program that watches `[[NSWorkspace sharedWorkspace] notificationCenter]`; switch the virtual desktop on the Linux side. On Wayland a client hears of it only where the compositor offers ext-workspace; on X11 the root window's _NET_CURRENT_DESKTOP changes.

## Affected
aks-desktop, basecamp, cadran and 34 more: overlays, window switchers and menu bar tools that redraw or follow to the new desktop (hypothesis).

## Suggested repair
Watch _NET_CURRENT_DESKTOP on X11 and ext-workspace on Wayland, once per app and only when somebody observes the name.

## Test result
