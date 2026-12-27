---
title: Work in a document that was never saved is lost when the app ends badly
area: files
status: new
certainty: measured
apps: 9
functions:
counted: upper bound, by imports: apps that link NSDocument; how many of them autosave in place was not counted
needs: a session with windows
duplicates:
---

## Expected
With `autosavesInPlace` YES, a document without a file is written to a file of its own (`NSAutosaveElsewhereOperation`), `autosavedContentsFileURL` names it, and it opens again at the next start (Apple's Document-Based App Programming Guide).

## Actual
Only a document that already has a file is autosaved. For any other the method calls the handler with no error and writes nothing, so nobody hears that the text is not kept.

## Evidence
- `src/external/cocotron/AppKit/NSDocument.m:2018`, `autosaveWithImplicitCancellability:completionHandler:`: `[self fileURL] != nil` is a condition
- `NSDocument.m:228`: `autosavedContentsFileURL` is kept, but only `setAutosavedContentsFileURL:` sets it
- `compat/demand/needs-2026-12-24.tar.xz` (what 219 surveyed apps link and send)
- Read in the source: Darling `c84a55145e` with the 162 patches, `unfinished/in-work/merged.tar.xz` and `factory/source` of 25 December, 17:33 UTC. Not seen in a run
- Seen in a run of Darling's own code in a plain Linux process (`parallel/bare` of branch `claude/darling-parallel` at `39722789`, tree of `combined-tree.sh`: upstream `92d42acb50` with the 162 patches and `merged.tar.xz`; `factory/source` 01 to 18 not applied), 25 December. No Darling, no macOS: the logic is Darling's, the kernel and the services aren't. `files-untitled-autosave.m`: the document was never asked for its text and `autosavedContentsFileURL` stayed nil

## Reproduce
branch `claude/files-media-frameworks`, `lab/files-media-frameworks/tests/files-untitled-autosave.m` (needs `check.h` beside it). New; its syntax is checked against Darling's headers; it has run only in the Linux trial above, and must pass on macOS first to count.

## Affected
New texts and notes in coteditor, markedit, markdown-preview and bibdesk. A crash is more likely here than on a Mac, so it counts for more.

## Suggested repair
Write to `~/Library/Autosave Information/` with `NSAutosaveElsewhereOperation`, set `autosavedContentsFileURL`, remove it on save or close, and open what lies there at the next start through `NSDocumentController`'s `reopenDocumentForURL:withContentsOfURL:...`.

## Test result
