---
title: Films and sounds can't be exported: AVAssetExportSession can't be made
area: files
status: new
certainty: measured
apps: 5
functions:
counted: upper bound, by imports
needs: nothing
duplicates:
---

## Expected
`initWithAsset:presetName:` gives a session, and `exportAsynchronouslyWithCompletionHandler:` writes the file and calls the handler, also on failure (Apple's page).

## Actual
`initWithAsset:presetName:` answers nil. Should a session exist by another way, the export only logs a line and its handler is never called; the same for `determineCompatibleFileTypesWithCompletionHandler:`.

## Evidence
- Darling's own `src/frameworks/AVFoundation/src/AVAssetExportSession.m` is 41 lines; what is laid over it is `factory/objc/written/AVFoundation.tar.xz`, `src/AVAssetExportSession.m:172` to `:186` and `:216`
- `compat/demand/needs-2026-12-24.tar.xz` (what 219 surveyed apps link and send)
- Read in the source: Darling `c84a55145e` with the 162 patches, `unfinished/in-work/merged.tar.xz` and `factory/source` of 25 December, 17:33 UTC. Not seen in a run

## Reproduce
branch `claude/files-media-frameworks`, `lab/files-media-frameworks/tests/media-export.m` (needs `check.h` beside it). New; its syntax is checked against Darling's headers, it has run nowhere yet and must pass on macOS first to count.

## Affected
bettershot, claude, localsend, telegram, whatsapp: trimming a recording, sending a film.

## Suggested repair
`AVAssetReader` and `AVAssetWriter` are real in Darling (338 and 421 lines and more): an export is one read into the other. Begin with passthrough and `AppleM4A`, and call the handler with a failure for the rest.

## Test result
