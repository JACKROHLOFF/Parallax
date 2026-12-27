---
title: An animated GIF shows only its first picture: each picture is written as a file of its own
area: files
status: new
certainty: measured
apps: 11
functions:
counted: upper bound, by imports: apps that name the GIF dictionary or the delay; some only read GIFs
needs: nothing
duplicates:
---

## Expected
A destination of type `com.compuserve.gif` for three pictures writes one file with three pictures, each with its delay, and the loop count that `CGImageDestinationSetProperties` was given.

## Actual
For every picture the encoder writes a whole GIF: header, colours, picture and end mark. Three pictures become three files one behind the other, and a reader stops at the first end mark. The delay is always 0, `CGImageDestinationSetProperties` does nothing, and the header says GIF87a.

## Evidence
- `src/external/cocotron/Onyx2D/O2Encoder_GIF.m`, `O2GIFEncoderWriteImage`: header at the top, `0x3B` at the end, both for each image; the four delay bytes of `control[8]` are 0
- `src/external/cocotron/Onyx2D/O2ImageDestination.m:155` (`O2ImageDestinationSetProperties` is empty) and `:174` (each `AddImage` calls the encoder at once)
- `compat/demand/needs-2026-12-24.tar.xz` (what 219 surveyed apps link and send)
- Read in the source: Darling `c84a55145e` with the 162 patches, `unfinished/in-work/merged.tar.xz` and `factory/source` of 25 December, 17:33 UTC. Not seen in a run
- Seen in a run of Darling's own code in a plain Linux process (`parallel/bare` of branch `claude/darling-parallel` at `39722789`, tree of `combined-tree.sh`: upstream `92d42acb50` with the 162 patches and `merged.tar.xz`; `factory/source` 01 to 18 not applied), 25 December. No Darling, no macOS: the logic is Darling's, the kernel and the services aren't. `image-animated-gif.m`: one picture instead of three, 110 bytes after the first end mark, no time, no loop

## Reproduce
branch `claude/files-media-frameworks`, `lab/files-media-frameworks/tests/image-animated-gif.m` (needs `check.h` beside it). New; its syntax is checked against Darling's headers; it has run only in the Linux trial above, and must pass on macOS first to count. It reads the bytes itself, so a fault of the reader doesn't count.

## Affected
Saving a screen recording or pictures as an animation: clop, shottr, cmux, openclip, telegram. `Finalize` answers YES, so the app believes that it worked.

## Suggested repair
Write header, screen and `NETSCAPE2.0` block once (the loop count is known, as `SetProperties` comes before), a local colour table for each picture, and the end mark in `Finalize`. Take the delay from `{GIF}`: `UnclampedDelayTime`, else `DelayTime`, in hundredths of a second.

## Test result
