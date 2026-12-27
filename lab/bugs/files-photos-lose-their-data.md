---
title: A converted or smaller photo loses its date, place and direction
area: files
status: new
certainty: measured
apps: 18
functions:
counted: upper bound, by imports: 18 link CGImageDestinationAddImageFromSource; 4 name the Exif dictionary
needs: nothing
duplicates:
---

## Expected
`CGImageDestinationAddImageFromSource` carries over what the source holds (orientation, Exif, GPS, IPTC), and what the caller passes is added on top (Apple's page). `CGImageDestinationAddImage` writes the `{Exif}` and `{GPS}` dictionaries it is given.

## Actual
Only the pixels and what the caller passes go on. Of that, JPEG keeps the orientation and the resolution; the Exif and GPS dictionaries are ignored. So a photo taken upright is saved lying on its side whenever the app counts on the source's orientation. HEIC can't be written at all.

## Evidence
- `src/external/cocotron/Onyx2D/O2ImageDestination.m:217`: makes the image and calls `AddImage` with the caller's properties
- `src/external/cocotron/Onyx2D/O2Encoder_JPG.m:43` and `:125`: the Exif segment has the orientation and the resolution, nothing else
- `src/frameworks/ImageIO/src/CGImageDestination.m:176`: `CGImageDestinationAddImageAndMetadata` drops the metadata; the comment says so
- `O2ImageDestinationCopyTypeIdentifiers`: PNG, JPEG, TIFF, GIF, BMP
- `compat/demand/needs-2026-12-24.tar.xz` (what 219 surveyed apps link and send)
- Read in the source: Darling `c84a55145e` with the 162 patches, `unfinished/in-work/merged.tar.xz` and `factory/source` of 25 December, 17:33 UTC. Not seen in a run
- Seen in a run of Darling's own code in a plain Linux process (`parallel/bare` of branch `claude/darling-parallel` at `39722789`, tree of `combined-tree.sh`: upstream `92d42acb50` with the 162 patches and `merged.tar.xz`; `factory/source` 01 to 18 not applied), 25 December. No Darling, no macOS: the logic is Darling's, the kernel and the services aren't. `image-metadata.m`: the source's orientation, date and place were read (6, date, 12.5) and none of them was in the converted file; writing them kept only the orientation. `workflow-pictures.m`: no destination for `public.heic`, and `public.jpeg-2000` is taken but Finalize answers false

## Reproduce
branch `claude/files-media-frameworks`, `lab/files-media-frameworks/tests/image-metadata.m` (needs `check.h` beside it). New; its syntax is checked against Darling's headers; it has run only in the Linux trial above, and must pass on macOS first to count. Its second half has a source with Exif made by hand, so it is judged apart from the first.

## Affected
Making pictures smaller or converting them: clop, bettershot, internxt-drive, telegram, whatsapp, bibdesk, aldente. Nothing tells the person.

## Suggested repair
Smallest step with the largest use: in `AddImageFromSource`, take the source's `Orientation` when the caller names none (not when `kCGImageDestinationImageMaxPixelSize` turned it). Then copy the source's APP1 segment for JPEG to JPEG, and write the Exif and GPS entries that `ImageIO` can already read.

## Test result
