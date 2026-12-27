---
title: A pop-up list longer than the screen cannot be scrolled to its end, and no menu scrolls with the wheel
area: ui
status: new
certainty: measured
apps: 109
functions:
counted: upper bound, by imports: surveyed apps that link NSPopUpButton; only lists longer than the screen meet it
needs: windows
duplicates:
---

**Withdrawn as filed, 25 December 2026.** On macOS 27.3.1 a menu of 300 items is taller than the screen too (1,255 points on 1,117). Open and unknown: can a person scroll to its end in Darling? See `consolidation/ui.md`.


## Expected
A menu that doesn't fit is cut at the screen's edge, shows an arrow there and scrolls, with the wheel as well (Human Interface Guidelines, Menus).

## Actual
`NSPopUpWindow.m`, `runTrackingWithEvent:`: the window gets the height of all items, whatever the screen's. Its view has no scrolling: the window is moved by a row while the pointer is within the menu and outside the visible frame less 4 points, which needs a pointer that can get there and a window that may move beyond the screen (**on Wayland a guess that neither holds**). `moveDown:` chooses items that nobody can see. Menus proper do cut and scroll (`NSSubmenuView.m`), but `scrollWheel:` there (line 260) isn't reached while a menu is open: the masks of both tracking loops (`NSMenuView.m` 527, `NSPopUpView.m` 517) leave the wheel out. The turned wheel stays in the queue; that it then scrolls the window below once the menu closes is a guess. Read in source.

## Evidence
The menu tests in `cocotron/tests` open short menus. The recordings of 150 apps show one pop-up list with more than 25 items (syntax-highlight, 31), so the farm rarely meets it. Source: the merged tree of `claude/clever-clarke-vs4j2n` at 66300ecc (`research/forecast/get_tree.sh` of `claude/compat-research` makes it), paths below `src/external/cocotron/AppKit/`. Counted in `compat/demand/needs-2026-12-24.tar.xz`. Nothing was run in Darling by this agent.

## Reproduce
Open a list of fonts or time zones. Test: branch `claude/ui-research-vs4j2n`, `lab/ui-research/tests/appkit-popup-typing-and-long-lists.m` (last two checks), needs windows.

## Affected
Lists of fonts, languages, countries, time zones and encodings: the end of the list can't be chosen.

## Suggested repair
Show such a list with the menu windows that exist already: `_chooseFromMenuWithSubmenusBelow:` (`NSPopUpButtonCell.m`) does so for lists with submenus; use it whenever the list is taller than the visible frame, or always. Put the wheel into the mask of the menu's loop and hand the event to the menu view under the pointer.

## Test result
