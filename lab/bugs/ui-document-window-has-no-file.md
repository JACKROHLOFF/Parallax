---
title: A document's window is never told which file it shows
area: ui
status: new
certainty: measured
apps: 117
functions:
counted: upper bound, by imports: surveyed apps that link NSWindowController; only those with documents are hurt (9 link NSDocument)
needs: nothing
duplicates:
---

## Expected
`synchronizeWindowTitleWithDocumentName` sets the title and the represented file (NSWindowController documentation).

## Actual
`NSWindowController.m` line 357 reads the document's path into a variable, never uses it and sets only the title. `representedURL` stays nil, so there is no file icon or path menu, and assistive programs find no document.

## Evidence
- Run on 2026-12-25 with Darling's own compiled code on plain Linux (`parallel/bare` of `claude/darling-parallel`; upstream 92d42acb50 with the 162 patches and merged.tar.xz), **not yet in a full Darling and not on macOS**.
- `document-whole-life.m`: "and its file" fails, and passes with `repairs/03-document-window-file.patch`. Nothing else in AppKit sets it.
- Counted in `compat/demand/needs-2026-12-24.tar.xz` (what 219 surveyed apps link and send).

## Reproduce
Save a document and ask its window for `representedURL`. Test: branch `claude/workflows-and-review`, `lab/workflows/tests/document-whole-life.m`.

## Affected
Document apps; window switchers, time trackers and screen readers that ask for the open file.

## Suggested repair
branch `claude/workflows-and-review`, `lab/workflows/repairs/03-document-window-file.patch`: one line, `setRepresentedURL:` with the document's `fileURL`.

## Test result
