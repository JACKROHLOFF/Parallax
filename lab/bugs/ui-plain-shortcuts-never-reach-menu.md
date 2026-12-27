---
title: Menu shortcuts without Command, such as F5, Space or Delete, do nothing
area: ui
status: new
certainty: measured
apps: 20
functions:
counted: recorded on macOS: of 150 explored apps, 17 have commands on F-keys and 5 on Space (two have both); commands on Delete not counted, because the recording leaves out their modifiers
needs: windows
duplicates:
---

## Expected
A menu takes a plain F5 with and without the function flag: genuine macOS 27.3, `compat/asked/function-key-equivalents.macos`. Space or Delete go to the view that has the keyboard first and to the menu if nobody takes them; that order is known from use and should be checked on a Mac with the test.

## Actual
`NSApplication.m`, `sendEvent:` (line 2365) offers a key to the menus only if Command, Option or Control is held. All other keys go to the window, and `-[NSWindow keyDown:]` (`NSWindow.m` line 5989) asks only the window's own views again, never the main menu. So no route leads there. Read in source.

## Evidence
**A false green light:** `appkit-menu-key-equivalents`, `...-display` and the answers in `compat/asked` ask `-[NSMenu performKeyEquivalent:]` directly or press Command, so they all pass. Source: the merged tree of `claude/clever-clarke-vs4j2n` at 66300ecc (`research/forecast/get_tree.sh` of `claude/compat-research` makes it), paths below `src/external/cocotron/AppKit/`. Counted in `compat/demand/needs-2026-12-24.tar.xz`. Nothing was run in Darling by this agent.

## Reproduce
Press F5 in an app with a command on it. Test: branch `claude/ui-research-vs4j2n`, `lab/ui-research/tests/appkit-menu-plain-key-equivalents.m`, needs windows (a key window).

## Affected
Recorded with F-keys: opensoundmeter, gramps, solvespace, textmate, winc, rustgis, jclasslib-bytecode-viewer, freac, miaoyan, neon-vision-editor, aegisub, calyx, openaudible, suzuri, paperback, pinta, keystore-explorer. With Space (play and pause, scroll): yt-music, blankie, jasper-app, paperback, solvespace. The farm chooses menu items by their action, so it can't notice.

## Suggested repair
In `-[NSApplication sendEvent:]` count a character of the function key range (0xF700 to 0xF8FF, without the arrows, Home, End and the page keys) like a key with Command. In `-[NSWindow keyDown:]`, after the window's own `performKeyEquivalent:`, ask `[NSApp mainMenu]` (not in a modal session, unless the item works when modal, as `modalGateTarget` already decides).

## Test result
