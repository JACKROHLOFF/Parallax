---
title: The space bar preview never gets its files: nobody asks the app to fill the Quick Look panel
area: files
status: new
certainty: measured
apps: 47
functions:
counted: apps that implement acceptsPreviewPanelControl: themselves; 65 link the panel
needs: windows
duplicates:
---

## Expected
When the panel opens, it looks along the responder chain for an object that says YES to `acceptsPreviewPanelControl:` and sends it `beginPreviewPanelControl:`, where apps set the data source (Apple's page on QLPreviewPanel).

## Actual
`QLPreviewPanel` never sends `acceptsPreviewPanelControl:`, `beginPreviewPanelControl:` or `endPreviewPanelControl:`. The panel opens empty unless the app sets the data source by itself. What does get in is shown only if `NSImage` reads it or it is UTF-8 text: no film, sound or web page.

## Evidence
- `src/frameworks/Quartz/QuickLookUI/src/QLPreviewPanel.m` (127 lines): the names stand only in the headers
- `src/frameworks/Quartz/QuickLookUI/src/QLPreviewView.m:75` and following
- `compat/demand/needs-2026-12-24.tar.xz` (what 219 surveyed apps link and send): the `own` list names the method in 47 apps
- Read in the source: Darling `c84a55145e` with the 162 patches, `unfinished/in-work/merged.tar.xz` and `factory/source` of 25 December, 17:33 UTC. Not seen in a run

## Reproduce
No program yet: it needs a window with a responder and the panel in front of it. By hand: transmission or sequel-ace, select a file, press space.

## Affected
alfred, appcleaner, coteditor, grandperspective, iterm2, transmission, sourcetree, telegram, visual-studio-code and 38 more implement it. Electron carries the methods for every app built with it (`previewFile`), so not each of the 47 uses them.

## Suggested repair
On `makeKeyAndOrderFront:` walk the chain from the main window's first responder, over the window, its delegate, the app and its delegate; send `begin...`, then `reloadData`; send `end...` on closing and on `updateController`.

## Test result
