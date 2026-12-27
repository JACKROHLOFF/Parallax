---
title: Typing in an open menu goes to any item with that capital letter somewhere, never to a word
area: ui
status: new
certainty: measured
apps: 168
functions:
counted: upper bound, by imports: surveyed apps that link NSMenu; 109 link NSPopUpButton
needs: windows
duplicates:
---

**Withdrawn as filed, 25 December 2026.** macOS 27.3.1 doesn't choose by the beginning of the title either, once more than two letters are typed; its rule isn't known. Darling differs in four answers, but don't repair it by this file. See `consolidation/ui.md`.


## Expected
Typing the first letters of an item's name moves to it (Mac User Guide, keyboard shortcuts for menus). Not recorded by us, one run of the test on a Mac settles it.

## Actual
`NSMenu.subproj/NSMenuView.m` (line 740) and `NSPopUpView.m` (`insertText:`, line 714) look for the typed letter, made a capital, anywhere in the title, each key by itself. S finds "Old Slovak" before "Slovak"; W finds nothing in "Swedish"; an item written small is never found; "sw" can't be typed as a word. Space counts as a letter in a menu instead of choosing the item. Read in source.

## Evidence
 Source: the merged tree of `claude/clever-clarke-vs4j2n` at 66300ecc (`research/forecast/get_tree.sh` of `claude/compat-research` makes it), paths below `src/external/cocotron/AppKit/`. Counted in `compat/demand/needs-2026-12-24.tar.xz`. Nothing was run in Darling by this agent.

## Reproduce
Open a list of languages, type "sw". Test: branch `claude/ui-research-vs4j2n`, `lab/ui-research/tests/appkit-popup-typing-and-long-lists.m`, needs windows.

## Affected
Long lists of languages, fonts, countries, time zones; people who work without a mouse.

## Suggested repair
One helper for both: collect the letters typed within about a second, compare them with the beginning of the titles without regard to case and accents, take the first match.

## Test result
