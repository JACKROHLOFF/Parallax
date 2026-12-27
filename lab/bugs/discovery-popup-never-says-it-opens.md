---
title: A pop-up button doesn't say that it opens, so lists filled at that moment stay old
area: discovery
status: new
certainty: measured
apps: 4
functions: 
counted: apps that asked macOS for it while they were recorded; that they suffer from its absence is a hypothesis
needs: windows
duplicates:
---

## Expected
NSPopUpButtonWillPopUp is posted before the menu shows (Apple's page on NSPopUpButton).

## Actual
The name is only defined (`external/cocotron/AppKit/NSPopUpButton.m` 27) and posted nowhere, while the cell posts its own, NSPopUpButtonCellWillPopUp. Darling's newest saved source (get_tree.sh of `claude/compat-research`, laid from base commit 7515f45f), read and not run.

## Evidence
Branch `claude/discovery-audit`, folder `lab/discovery-audit`: `out/waits.json`, made by `waits.py`. Recordings: `farm/reference/seam-*` without the blind lists, 500 recordings with lists 16 and 17.

## Reproduce
`tests/popup-says-it-opens.m` (needs a window). New: it has been compiled and run nowhere yet; an error in building it is the test's fault and no result.

## Affected
accordance, gitup-app, runtimeviewer and one more. Apps use the moment to fill the list (hypothesis).

## Suggested repair
One line in the cell before it opens the menu: post it with the button as the object. NSPopUpButtonCell.m 1072 posts the cell's own notification at the right moment already; add the button's there.

## Test result
