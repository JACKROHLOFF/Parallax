---
title: Link, Styles, Spacing, List and Table are in the menu, can be chosen, and do nothing
area: ui
status: new
certainty: measured
apps: 106
functions:
counted: upper bound, by imports: surveyed apps that link NSTextView; how many have these commands in their menus isn't counted
needs: nothing
duplicates:
---

## Expected
Each opens its panel: `orderFrontLinkPanel:`, `orderFrontStylesPanel:`, `orderFrontSpacingPanel:`, `orderFrontListPanel:`, `orderFrontTablePanel:`.

## Actual
Empty methods: `NSTextView.m` (orderFrontLinkPanel:), `NSTextViewCommands.m` (spacing, list, table), `NSFontManager.m` (styles, only a log line). The menu items aren't grey, so a person gets no answer at all. "Copy Ruler" and "Paste Ruler" are unwritten too.

## Evidence
- Run on 2026-12-25 with Darling's own compiled code on plain Linux (`parallel/bare` of `claude/darling-parallel`; upstream 92d42acb50 with the 162 patches and merged.tar.xz), **not yet in a full Darling and not on macOS**.
- Found by `tools/every_command.sh`: every one of the 118 commands in TextEdit's menu bar pressed once, each in a process of its own, 15 seconds in all. No command raised, hung or ended the app.
- Commands listed there as "nothing" and right so: Show All, Clear Menu, Jump to Selection, Actual Size, Check Document Now (nothing misspelt). "Complete" and "Hide" need a full Darling to judge.

## Reproduce
TextEdit, rich text: Edit > Link; Format > List, Table, Text > Spacing, Font > Styles.

## Affected
Text editors with Apple's standard Format menu.

## Suggested repair
No repair tried. Until there are panels, grey items would be more honest than silent ones.

## Test result
