---
title: Command-click does not add rows to a selection, and a selection by Shift never shrinks
area: ui
status: new
certainty: measured
apps: 53
functions:
counted: by imports and selectors: surveyed apps that link NSTableView or NSOutlineView and send setAllowsMultipleSelection:
needs: nothing
duplicates:
---

## Expected
Command-click adds or takes away one row, Shift-click and Shift with the arrows extend from the row where the selection began and shrink again on the way back (Mac User Guide, Select items). `selectedRow` is the row that was selected or added last (NSTableView documentation).

## Actual
`NSTableView.m`: `mouseDown:` tests `NSAlternateKeyMask` for adding a row (line 3056), so **Option** does it and a Command-click is a plain click that drops the selection. Taking a row away asks `numberOfSelectedColumns` (3060) where rows are meant. `selectedRow` (1633) answers the first selected row, and Shift-click (3071) and `_moveUp:extend:` use it as the row where the selection began: after Shift-Down twice, Shift-Up selects one more row above instead of one less. No row of origin is kept. Read in source.

## Evidence
No test clicks a row with Command (`appkit-table*.m`, `appkit-outline*.m`); `appkit-table-delegate-selection` presses Shift once, away from the first row. Outline views inherit all of it. Source: the merged tree of `claude/clever-clarke-vs4j2n` at 66300ecc (`research/forecast/get_tree.sh` of `claude/compat-research` makes it), paths below `src/external/cocotron/AppKit/`. Counted in `compat/demand/needs-2026-12-24.tar.xz`. Nothing was run in Darling by this agent.

## Reproduce
Command-click a second row in any list. Test: branch `claude/ui-research-vs4j2n`, `lab/ui-research/tests/appkit-table-selection-by-hand.m`; it makes a window but never shows one.

## Affected
aldente, alfred, alt-tab, androidtool, anydesk, appcleaner, bibdesk, bettertouchtool: files, messages, records or rules can't be picked together with the mouse, so moving, deleting or exporting several at once is out of reach. An operation on `selectedRow` hits the wrong row after a multiple selection.

## Suggested repair
Test `NSCommandKeyMask` there; compare with `numberOfSelectedRows`. Keep `_selectionAnchor` (set by a plain click, a plain arrow, Command-click and by `selectRowIndexes:` with one row) and `_lastSelectedRow` (what `selectedRow` answers). Shift-click and Shift-arrows select from the anchor to the row reached.

## Test result
