---
title: QuickLook never makes a small picture of a file, not even of a PNG
area: files
status: new
certainty: measured
apps: 48
functions:
counted: upper bound, by imports: apps that link QLThumbnailGenerator
needs: nothing
duplicates:
---

## Expected
`generateBestRepresentationForRequest:completionHandler:` gives a picture of the file's contents, or its icon (Apple's page on QLThumbnailGenerator).

## Actual
All of its methods answer with `QLThumbnailErrorGenerationFailed`, whatever the file is. An app that asks for an icon (`...RepresentationTypeIcon`) gets the same.

## Evidence
- `src/frameworks/QuickLookThumbnailing/src/QLThumbnailGenerator.m`
- `compat/demand/needs-2026-12-24.tar.xz` (what 219 surveyed apps link and send): 48 link the class, 46 send the message
- Read in the source: Darling `c84a55145e` with the 162 patches, `unfinished/in-work/merged.tar.xz` and `factory/source` of 25 December, 17:33 UTC. Not seen in a run

## Reproduce
branch `claude/files-media-frameworks`, `lab/files-media-frameworks/tests/media-thumbnail.m` (needs `check.h` beside it). New; its syntax is checked against Darling's headers, it has run nowhere yet and must pass on macOS first to count.

## Affected
File lists and attachments show a grey icon or nothing (hypothesis). airsync, bettertouchtool, bitwarden, claude, Electron apps (`nativeImage.createThumbnailFromPath`).

## Suggested repair
ImageIO makes thumbnails already (`CGImageSourceCreateThumbnailAtIndex`), PDFKit draws pages and `AVAssetImageGenerator` gives film frames: choose by the file's type, else `-[NSWorkspace iconForFile:]`. No new engine is needed.

## Test result
