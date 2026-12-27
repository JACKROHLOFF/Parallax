---
title: Page Up, Page Down, Home and End do nothing in lists and other scrolled views
area: ui
status: new
certainty: measured
apps: 63
functions:
counted: upper bound, by imports: surveyed apps that link NSTableView or NSOutlineView
needs: nothing
duplicates:
---

## Expected
They scroll the list that has the keyboard and leave its selection (support.apple.com/102650).

## Actual
`NSTableView.m` `keyDown:` (line 3679) keeps only the up and down arrows and hands on the rest. `NSScrollView.m` and `NSClipView.m` have neither `keyDown:` nor `scrollPageDown:`, `scrollPageUp:`, `scrollToBeginningOfDocument:` or `scrollToEndOfDocument:`; only NSTextView has them. The window interprets the key in the end, finds the command in `StandardKeyBindings.keybindings`, and nobody carries it out. Read in source.

## Evidence
 Source: the merged tree of `claude/clever-clarke-vs4j2n` at 66300ecc (`research/forecast/get_tree.sh` of `claude/compat-research` makes it), paths below `src/external/cocotron/AppKit/`. Counted in `compat/demand/needs-2026-12-24.tar.xz`. Nothing was run in Darling by this agent.

## Reproduce
Click into a long list and press Page Down. Test: branch `claude/ui-research-vs4j2n`, `lab/ui-research/tests/appkit-list-page-keys.m`; it makes a window but never shows one.

## Affected
Long lists in appcleaner, bibdesk, alfred and others by keyboard; collection views and an app's own views in a scroll view as well.

## Suggested repair
Give NSScrollView `keyDown:` for these four keys (and `scrollPageUp:`, `scrollPageDown:`, `scrollLineUp:`, `scrollLineDown:`, `scrollToBeginningOfDocument:`, `scrollToEndOfDocument:`), moving by the visible height less `verticalPageScroll`. The key gets there along the responder chain by itself.

## Test result
