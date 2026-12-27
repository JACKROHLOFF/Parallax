---
title: Handlers that are never called: 242 generated methods swallow the block they are given
area: files
status: new
certainty: measured
apps: 35
functions:
counted: upper bound, by imports: apps that link the class and send the message, 45 methods
needs: nothing
duplicates:
---

## Expected
A method that takes a completion handler calls it, with an error if need be. One that takes a block to enumerate calls it for each item.

## Actual
242 methods from the factory take a block and neither call nor keep it. An app that waits for the answer waits for ever. The project's own check for this, `compat/shape/silent.py`, reads Darling's source and never the generated frameworks, so its small number (7) hides them.

## Evidence
- Counted with branch `claude/files-media-frameworks`, `lab/files-media-frameworks/tools/unanswered.py`: 244 in `factory/objc/written`, Darling answers 2 itself, 45 are sent by surveyed apps
- The largest: `AVCaptureStillImageOutput` 8 apps; `-[NSLayoutManager enumerateEnclosingRectsForGlyphRange:...]` 8 (coteditor, iterm2, tableplus: `written/AppKit/src/NSLayoutManager+AppKit.m:163`); `-[CNContactStore enumerateContactsWithFetchRequest:...]` 6; exporting a film 5 (`files-film-export-refused`); `NSUserAppleScriptTask` 4; `SFSafariApplication` 3
- Known to be wrong in the list: abstract methods whose private subclass answers, such as `sendPingWithPongReceiveHandler:`
- `compat/demand/needs-2026-12-24.tar.xz` (what 219 surveyed apps link and send)
- Read in the source: Darling `c84a55145e` with the 162 patches, `unfinished/in-work/merged.tar.xz` and `factory/source` of 25 December, 17:33 UTC. Not seen in a run
- **Corrected on 2026-12-25, 22:40 UTC, by its author:** the largest example was wrong in part. Darling has `enumerateEnclosingRectsForGlyphRange:...` itself, in UIFoundation, and it works on plain Linux (`tests/methods-that-pretend.m` of `claude/workflows-and-review`, `lab/workflows/`). The count looked only for methods in the same library. Whether the generated empty one in AppKit covers it in a Darling with the factory's frameworks is open: `tools/shadowed.py` there lists 82 generated AppKit methods that UIFoundation has as well, 23 of them empty. A trial on plain Linux, with the generated category added to the test, did **not** cover Darling's. Run `methods-that-pretend.m` in a Darling with those frameworks.

## Reproduce
`python3 unanswered.py DARLING_TREE WRITTEN_TREE NEEDS_FOLDER` (branch `claude/files-media-frameworks`, `lab/files-media-frameworks/tools/unanswered.py`)

## Affected
Boxes round selected or marked text don't show in coteditor, iterm2 and tableplus; a search in contacts ends without a word; whatsapp asks for the microphone and waits (hypotheses: what each app shows wasn't seen).

## Suggested repair
In the factory: a method with a completion handler and no known behaviour calls the handler with an error, later and on the queue that Apple's page names. By hand first: `enumerateEnclosingRects` (the glyph rects are there) and `requestRecordPermission` (YES when a microphone may be used). Let `silent.py` read `factory/objc/written` too.

## Test result
