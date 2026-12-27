---
title: An error that belongs to one window stops the whole app
area: ui
status: new
certainty: measured
apps: 4
functions:
counted: by selectors: surveyed apps that send presentError:modalForWindow:delegate:didPresentSelector:contextInfo: (alt-tab, bibdesk, coteditor, textmate)
needs: windows
duplicates:
---

## Expected
The error comes as a sheet of its window, the call returns at once, and the delegate is told afterwards (NSResponder documentation).

## Actual
`NSResponder.m`, `presentError:modalForWindow:...` (line 274) shows an alert for the whole app, waits, and calls the delegate before it returns; its comment says so. Read in source.

## Evidence
 Source: the merged tree of `claude/clever-clarke-vs4j2n` at 66300ecc (`research/forecast/get_tree.sh` of `claude/compat-research` makes it), paths below `src/external/cocotron/AppKit/`. Counted in `compat/demand/needs-2026-12-24.tar.xz`. Nothing was run in Darling by this agent.

## Reproduce
Save a document to a place that refuses it, with two documents open. No test: with no person at the screen the present code waits for ever.

## Affected
NSDocument apps, when a file can't be opened or saved.

## Suggested repair
Build the alert with `[NSAlert alertWithError:]` and show it with `beginSheetModalForWindow:completionHandler:`, which exist, running the recovery attempter in the handler. Keep the present way for a nil window.

## Test result
