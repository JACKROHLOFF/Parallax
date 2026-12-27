---
title: Who observes a window's `visible` or the app's `modalWindow` never hears of a change
area: discovery
status: new
certainty: measured
apps: 18
functions: 
counted: apps that asked macOS for it while they were recorded; that they suffer from its absence is a hypothesis
needs: windows
duplicates:
---

## Expected
Key-value observers of NSWindow.visible, NSApplication.modalWindow and NSWindow.contentLayoutRect are told.

## Actual
Neither class tells of them: `NSWindow.m` and `NSApplication.m` have will/didChangeValueForKey: for firstResponder, effectiveAppearance, mainWindow and keyWindow only. Darling's newest saved source (get_tree.sh of `claude/compat-research`, laid from base commit 7515f45f), read and not run.

## Evidence
Branch `claude/discovery-audit`, folder `lab/discovery-audit`: `out/waits.json`, made by `waits.py`. Recordings: `farm/reference/seam-*` without the blind lists, 446 recordings. Key `watched`.

## Reproduce
No window server needed for `modalWindow` in theory; `visible` needs one. Program: `[window addObserver:x forKeyPath:@"visible" options:0 context:NULL]`, then orderFront: and orderOut:; count the calls. macOS tells twice.

## Affected
`visible`: blobby-volley2, devilutionx, dosbox-staging-app, fs-uae-emulator, jclasslib-bytecode-viewer, luanti, marathon-2, marathon-infinity, termora, xemu, the games on SDL among them, which learn from it that they are shown or hidden. `modalWindow`: cemu, clementine, fontra-pak, gitahead, music-presence, opensoundmeter, vcmi, vicinae, apps on Qt.

## Suggested repair
will/didChangeValueForKey:@"visible" where `_isVisible` changes, `modalWindow` where the modal stack changes.

## Test result
