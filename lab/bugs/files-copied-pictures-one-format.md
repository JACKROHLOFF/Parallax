---
title: A picture copied in a Mac app reaches Linux programs only as TIFF, which browsers can't paste
area: files
status: new
certainty: measured
apps: 119
functions:
counted: upper bound, by imports: apps that link a TIFF or PNG pasteboard type
needs: windows for the Linux side; the test needs nothing
duplicates:
---

## Expected
macOS offers a copied picture as both TIFF and PNG, whichever the app put there (believed from how apps find pictures there; the test asks macOS). Linux programs built on Chromium paste `image/png` and no TIFF (hypothesis: from their documentation, not tried here).

## Actual
Only what the app stored is offered. `NSImage` stores TIFF alone, and that goes to the desktop as `image/tiff`. The other way, a Linux screenshot is there as PNG alone, and an app that asks for TIFF finds nothing.

## Evidence
- `src/external/cocotron/AppKit/NSImage.m:1090`: the only type written is TIFF
- `src/external/cocotron/AppKit/NSPasteboard.m:714`, `dataForType:`: only file URLs are derived from another type
- `src/external/cocotron/CoreGraphics/CGSSelection.m:88`: one name of the desktop for each type
- `compat/demand/needs-2026-12-24.tar.xz` (what 219 surveyed apps link and send)
- Read in the source: Darling `c84a55145e` with the 162 patches, `unfinished/in-work/merged.tar.xz` and `factory/source` of 25 December, 17:33 UTC. Not seen in a run
- Seen in a run of Darling's own code in a plain Linux process (`parallel/bare` of branch `claude/darling-parallel` at `39722789`, tree of `combined-tree.sh`: upstream `92d42acb50` with the 162 patches and `merged.tar.xz`; `factory/source` 01 to 18 not applied), 25 December. No Darling, no macOS: the logic is Darling's, the kernel and the services aren't. `files-clipboard-picture.m`: PNG put there is offered as PNG only, TIFF as TIFF only, a picture object as TIFF only

## Reproduce
branch `claude/files-media-frameworks`, `lab/files-media-frameworks/tests/files-clipboard-picture.m` (needs `check.h` beside it). New; its syntax is checked against Darling's headers; it has run only in the Linux trial above, and must pass on macOS first to count.

## Affected
"Copy image" in bettershot, shottr or a browser and paste into a Linux chat or a document in the browser; pasting a Linux screenshot into Mac apps that look for TIFF only.

## Suggested repair
In `NSPasteboardTypesWithAliases` and `NSPasteboardDerivedDataForType`, derive PNG from TIFF and TIFF from PNG, the way file URLs are derived there. Give the same to the desktop: offer `image/png` for a TIFF and convert when it is asked for.

## Test result
