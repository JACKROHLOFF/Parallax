---
title: The number of unread things on an app's icon is never shown
area: ui
status: new
certainty: measured
apps: 85
functions:
counted: upper bound, by selectors: surveyed apps that send setBadgeLabel:
needs: windows
duplicates:
---

## Expected
The Dock shows the text on the icon until it is taken away.

## Actual
`NSDockTile.m` line 37 stores the text and nothing reads it. Read in source.

## Evidence
Found with `ui-research/settings_nobody_reads.py`. Same family as `lead-dock-menu-never-asked`: nothing connects the Dock's calls with the desktop. Source: the merged tree of `claude/clever-clarke-vs4j2n` at 66300ecc (`research/forecast/get_tree.sh` of `claude/compat-research` makes it), paths below `src/external/cocotron/AppKit/`. Counted in `compat/demand/needs-2026-12-24.tar.xz`. Nothing was run in Darling by this agent.

## Reproduce
Get a message in a chat program that isn't in front. No windowless test: a set value reads back correctly today, the fault is that nobody passes it on.

## Affected
Mail, chats, downloads, to-do lists.

## Suggested repair
Send `com.canonical.Unity.LauncherEntry.Update` on the session bus with `count` and `count-visible` for texts that are numbers (KDE's task manager and several docks read it), from the same bridge that serves the menu and the status items. On our Linux desktop the bar has to read it as well; whether it does wasn't looked at.

## Test result
