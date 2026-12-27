---
title: Methods that always raise: 254 generated methods throw on every call, though macOS only threw at an object that was not set up
area: files
status: new
certainty: measured
apps: 70
functions:
counted: upper bound, by imports: apps that link the class and send the message, 50 methods; 67 without NSScrubber
needs: nothing for the list; a camera for the photo test
duplicates:
---

## Expected
`-[AVCapturePhotoOutput capturePhotoWithSettings:delegate:]` raises only while the output has no active video connection, and otherwise takes the photo. The same holds for the others: the exception depends on the state of the object.

## Actual
The factory asked macOS once, with a new object that was connected to nothing, saw an exception, and wrote a method that raises whatever it is given: "can't be called". An app that does it right gets an exception where macOS never throws one.

## Evidence
- `factory/objc/write.py`, `raises()`: a rule that is only `Raise` becomes an unconditional `[NSException raise: ...]`
- The question behind the photo method: `factory/objc/learned/AVFoundation.jsonl.xz`, id 3645, macOS said "No active and enabled video connection" to an output made with `init` and nothing else
- Counted with branch `claude/files-media-frameworks`, `lab/files-media-frameworks/tools/raises.py`: 255 such methods in `factory/objc/written`, Darling has one of them itself, 254 are left, 50 are sent by surveyed apps
- The largest: photo output 51 apps; `NSScrubber registerClass:forItemIdentifier:` 42 (harmless for now: nothing in AppKit asks a responder for its touch bar); `AVCaptureStillImageOutput` 8; `AVAssetReaderAudioMixOutput` 6; `CBMutableService`, `AVAssetReaderVideoCompositionOutput`, four classes of Virtualization 3 each; making a Photos change request 2
- `compat/demand/needs-2026-12-24.tar.xz` (what 219 surveyed apps link and send)
- Read in the source: Darling `c84a55145e` with the 162 patches, `unfinished/in-work/merged.tar.xz` and `factory/source` of 25 December, 17:33 UTC. Not seen in a run
- **Seen in a run** (2026-12-25, plain Linux): the generated `registerClass:forItemIdentifier:` of NSScrubber, compiled by itself and given a class and the name "x", raises "itemIdentifier must not be nil". So these methods do raise when they are used rightly; that is no longer a reading.

## Reproduce
`python3 raises.py DARLING_TREE WRITTEN_TREE NEEDS_FOLDER` (branch `claude/files-media-frameworks`, `lab/files-media-frameworks/tools/raises.py`) lists them all with their apps. In a run: branch `claude/files-media-frameworks`, `lab/files-media-frameworks/tests/media-photo-capture.m` (needs `check.h` beside it). New; its syntax is checked against Darling's headers, it has run nowhere yet and must pass on macOS first to count. Without a camera it ends with 77, which is no pass.

## Affected
Taking a photo in 51 apps, nearly all of them built on Chromium or Electron, where a web page takes it (hypothesis: how each app deals with the exception wasn't seen; an exception nobody catches ends the app). Reading a film's sound with a mix: bettershot, google-gemini, telegram, whatsapp.

## Suggested repair
In `write.py`, write a raise only where the rule names an argument. For a bare `Raise`, write a method that logs once and answers in the way a failure is told: nil with an error, or the delegate's failure call. Then ask macOS the same question about an object that is set up. `raises.py` with `JSON=file` can guard the number in the regression check.

## Test result
