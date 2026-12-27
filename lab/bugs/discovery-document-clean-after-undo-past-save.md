---
title: Save, undo, then type: the document counts as saved although it isn't
area: discovery
status: new
certainty: measured
apps: 9
functions: 
counted: surveyed apps that link NSDocument
needs: document-undo-raises repaired first; parallel/bare
duplicates:
---

## Expected
After undoing past the last save, a new change can never bring the document back to what is on the disk, so it stays marked as changed.

**This rests on our reading of macOS**; no Mac has run it yet (`VERIFY.md`, 12).

## Actual
`updateChangeCount:` counts one down for the undo and one up for the new change and lands on 0. The window has no mark, and closing doesn't ask: the text is lost.

## Evidence
Joined tree (`parallel/tools/combined-tree.sh`, then `lanes.sh`, of `claude/lead-integration` 0a504095), compiled and run in `parallel/bare`: Darling's own AppKit in a plain process, not in Darling and not on macOS. 2 of 100 rows of `intent.py find`, after the undo repair.
Branch `claude/discovery-audit`, `lab/discovery-audit/`.

## Reproduce
With TREE, WORK as `parallel/bare/README.md` says and BARE its folder: `$BARE/run.sh intent/intent.m document = "t:cd save undoall t:a"`: must say ok, says `edited-mark-wrong`.

## Affected
Every document app that leaves the counting to NSDocument.

## Suggested repair
`lab/discovery-audit/repairs-joined/06-document-changed-after-undo-past-save.patch` on `claude/discovery-audit`, with a test (`appkit-document-changed-after-undo-past-save.m`: 2 of 11 lines FAIL without it, none with it, in `parallel/bare`). A change that comes while the count is below 0 puts the saved state out of reach until the next save; a redo is counted as a redo, not as a new change. Needs the files area's repair 00. **Discovery holds this one.** A Mac still has to say what `isDocumentEdited` answers after each step.

## Test result
