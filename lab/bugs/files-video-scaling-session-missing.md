---
title: Video pictures can't be scaled or converted: VTPixelTransferSession can't be made
area: files
status: new
certainty: measured
apps: 57
functions:
counted: upper bound, by imports
needs: nothing
duplicates:
---

## Expected
`VTPixelTransferSessionCreate` makes a session, and `VTPixelTransferSessionTransferImage` copies a picture into another size and format (VTPixelTransferSession.h).

## Actual
Create answers `kVTPixelTransferNotSupportedErr` and sets the session to NULL; transfer always answers `kVTInvalidSessionErr`.

## Evidence
- `src/frameworks/VideoToolbox/src/VTSessions.c:2027` to `2041`, under the heading "Pixel Transfer Stubs"
- `compat/demand/needs-2026-12-24.tar.xz` (what 219 surveyed apps link and send)
- Read in the source: Darling `c84a55145e` with the 162 patches, `unfinished/in-work/merged.tar.xz` and `factory/source` of 25 December, 17:33 UTC. Not seen in a run

## Reproduce
branch `claude/files-media-frameworks`, `lab/files-media-frameworks/tests/media-pixel-transfer.c` (needs `check.h` beside it). New; its syntax is checked against Darling's headers, it has run nowhere yet and must pass on macOS first to count.

## Affected
Mostly Electron and Chromium apps, which use it for camera and screen pictures before they encode them (from what Chromium is known to do; no app was watched): video calls and screen sharing. Also blender.

## Suggested repair
FFmpeg, which Darling's VideoToolbox decodes with already, has libswscale for exactly this. BGRA, NV12 (video and full range) and I420 cover the usual formats.

## Test result
