---
title: "Revert to Saved" raises in every document app of the usual kind
area: ui
status: new
certainty: measured
apps: 5
functions:
counted: surveyed apps that name revertDocumentToSaved: or revertToContentsOfURL:ofType:error: (alt-tab, bibdesk, markdown-preview, markedit, textmate)
needs: nothing
duplicates:
---

## Expected
The document asks, calls `revertToContentsOfURL:ofType:error:` and presents its error (NSDocument documentation).

## Actual
`NSDocument.m`, `revertDocumentToSaved:` calls `revertToSavedFromFile:ofType:`, from before 10.4, which ends in `loadDataRepresentation:ofType:`; a document that reads with an NSError doesn't have it, and it raises.

## Evidence
- Run on 2026-12-25 with Darling's own compiled code on plain Linux (`parallel/bare` of `claude/darling-parallel`; upstream 92d42acb50 with the 162 patches and merged.tar.xz), **not yet in a full Darling and not on macOS**.
- TextEdit whole: File, Revert, "Revert": NSInternalInconsistencyException. With the repair the saved words come back.

## Reproduce
TextEdit: open, type, Revert. Test: branch `claude/workflows-and-review`, `lab/workflows/tests/document-second-thoughts.m`.

## Affected
Document apps.

## Suggested repair
branch `claude/workflows-and-review`, `lab/workflows/repairs/10-revert-to-saved.patch`. Trial. It also forgets the undo steps; that macOS does so is a guess.

## Test result
