---
title: A film picture in two or three planes can't be handed to the system: CVPixelBufferCreateWithPlanarBytes always fails
area: files
status: new
certainty: measured
apps: 59
functions:
counted: upper bound, by imports: apps that link the function
needs: nothing
duplicates:
---

## Expected
The function wraps the caller's planes (NV12, I420) without a copy, answers `kCVReturnSuccess` and calls the release callback at the end (CVPixelBuffer.h).

## Actual
It returns `kCVReturnInvalidPixelFormat` for everything. Its neighbour for pictures in one plane, `CVPixelBufferCreateWithBytes`, works.

## Evidence
- `src/frameworks/CoreVideo/src/CVPixelBuffer.c:363`: four lines, no use of the arguments
- `compat/demand/needs-2026-12-24.tar.xz` (what 219 surveyed apps link and send)
- Read in the source: Darling `c84a55145e` with the 162 patches, `unfinished/in-work/merged.tar.xz` and `factory/source` of 25 December, 17:33 UTC. Not seen in a run
- Seen in a run of Darling's own code in a plain Linux process (`parallel/bare` of branch `claude/darling-parallel` at `39722789`, tree of `combined-tree.sh`: upstream `92d42acb50` with the 162 patches and `merged.tar.xz`; `factory/source` 01 to 18 not applied), 25 December. No Darling, no macOS: the logic is Darling's, the kernel and the services aren't. `media-planar-buffer.c`: error -6680

## Reproduce
branch `claude/files-media-frameworks`, `lab/files-media-frameworks/tests/media-planar-buffer.c` (needs `check.h` beside it). New; its syntax is checked against Darling's headers; it has run only in the Linux trial above, and must pass on macOS first to count.

## Affected
Chromium and Electron wrap decoded and camera pictures this way before they encode them with VideoToolbox (video calls, recording in a page). Whether they fall back on their own encoder was not seen (hypothesis).

## Suggested repair
Follow `CVPixelBufferCreateWithBytes`: check the format's plane count, take over the plane table (the buffer's `planes` hold offsets, so they need the difference to the first plane or an address each), keep the callback.

## Test result
