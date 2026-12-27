---
title: Fonts, cameras and disks that change while an app runs go unnoticed
area: discovery
status: new
certainty: measured
apps: 42
functions: 
counted: recordings that asked for at least one of the names; that they suffer is a hypothesis
needs: windows
duplicates:
---

## Expected
macOS posts NSFontSetChanged and CTFontManagerFontChanged when a font is installed or registered, AVCaptureDeviceWasConnected and WasDisconnected for a camera or microphone, NSWorkspaceDidRenameVolume for a disk.

## Actual
All of them are only defined (NSFont.m 37, CoreText/CTFontManager.m 11, frameworks/AVFoundation/constants.m 35, NSWorkspace.m 843) and posted nowhere. None came during the recordings, since nothing was plugged in or installed. Darling's newest saved source (get_tree.sh of `claude/compat-research`, laid from base commit 7515f45f), read and not run.

## Evidence
Branch `claude/discovery-audit`, folder `lab/discovery-audit`: `out/waits.json`, made by `waits.py`. Recordings: `farm/reference/seam-*` without the blind lists, 500 recordings with lists 16 and 17.

## Reproduce
Fonts, without hardware: watch kCTFontManagerRegisteredFontsChangedNotification and NSFontSetChangedNotification, then call CTFontManagerRegisterFontsForURL with a font file, scope process. Whether macOS posts both for that scope hasn't been recorded; run it there first.

## Affected
Fonts: avogadro, cemu, clementine, basecamp, colamd, diversion-app and others, 25 and 12 recordings. Cameras: atoll, bettercapture, ishare. Disks: obelisk, opendisk. A list that was read at the start stays as it was (hypothesis).

## Suggested repair
Fonts at the end of CTFontManagerRegister..., and from a watch on fontconfig's folders; cameras from PipeWire or udev beside the code that lists them; disks where NSWorkspace already posts mount and unmount.

## Test result
