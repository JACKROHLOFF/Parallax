---
title: Toolbar items, tabs and segments don't lead to what they show on macOS
area: lead
status: new
certainty: hypothesis
apps: 129
functions: 2964
counted: counted in macOS's explorer recordings; seen failing here in five apps
needs: windows, apps
duplicates:
---

## Correction, 25 December, evening: this is not one bug

Sorted by the method that the item calls (macOS's recordings, first toolbar item or tab on each way; on it + behind it):

| What it is | Method | Apps | Functions | Darling's source (joined tree) |
|---|---|---|---|---|
| tabs of a SwiftUI settings window | `updateSelection:` | 36 | 815 | written: `AppKitTabView.swift` puts them into the toolbar. The one app that showed them missing (tartelet, `un-3`) ran on the build whose SwiftUI lacked 10,761 names, so it proves nothing |
| tabs of an `NSTabView` | none | 30 | 619 | written; sequel-ace 'Socket' and catch 'Feeds' were missing in runs before the joined tree |
| tabs of an `NSTabViewController` in the toolbar | `_toolbarItemAction:` | 13 | 306 | written after FSNotes' own storyboard keys; fsnotes was the app that failed, in a run before that |
| the app's own item, which swaps the view itself | many | the rest | about 1,000 | nothing shared but the click |

So the delegate guess below is dropped (`parallel/laws`: asked inside `setToolbar:` on both systems), no single fault is known today, and every failure we have is older than the code that should do it. Run the first three as three groups; a fault in one says nothing about the others.
What is still wrong by the source: `lead-settings-tab-not-remembered`.

## Expected
A toolbar item, tab or segment changes what the window shows; its controls can then be used.

## Actual
Items or tabs aren't there, or a segment keeps its value. The cause is a guess: apps make the content of toolbar items and tabs when asked for it, and a delegate that isn't asked leaves the window empty.

## Evidence
- `farm/results/functions-un-1b-arm.txt`: tab 'Socket' of sequel-ace, 12 functions behind it
- `farm/results/functions-un-2-arm.txt`: tabs and toolbar items in catch's settings
- `farm/results/functions-fun-2.txt`: three toolbar items in fsnotes' settings, 41 functions behind them; segments keep their value in 2 apps
- counts: branch `claude/compat-research`, `lab/research/`manifest.json`, `navigation-in-windows`

These runs are older than the work on window frames and toolbars of 25 December, 16:00 UTC: test with today's source.

## Reproduce
`research/families/families.py only toolbar 12 > only.json` (also `tabs`, `segments`), then `ONLY=only.json farm/farm.py run TAG PARTS fsnotes catch sequel-ace`. Needs windows and the apps.

## Affected
Settings windows most of all: sequel-ace, catch, fsnotes, amethyst, moves.

## Suggested repair
Find in fsnotes which `NSToolbarDelegate` or `NSTabViewController` call macOS makes and Darling doesn't (`seam/seam.py`), before changing anything.

## Test result
