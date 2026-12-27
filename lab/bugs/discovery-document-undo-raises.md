---
title: Undo in a document raises an exception, and a changed document counts as unchanged
area: discovery
status: new
certainty: measured
apps: 9
functions: 
counted: surveyed apps that link NSDocument (compat/demand)
needs: parallel/bare
duplicates: ui-document-never-knows-its-changes
---

## Expected
A document's undo manager closes a group at the end of each event: Undo takes back the last change and the window is marked as changed.

**This rests on our reading of macOS**; no Mac has run it yet (`VERIFY.md`, 12).

## Actual
`-[NSDocument undoManager]` opens a group when it makes the manager (`beginUndoGrouping`, NSDocument.m 265) and nobody closes it. The level stays 2, so (1) Undo raises `undo called with open nested group`; (2) no group ever closes, `_undoManagerDidCloseGroup:` never counts a change and `isDocumentEdited` stays NO: a program may close without asking to save. (2) for programs that leave the counting to the undo manager.

## Evidence
Joined tree (`parallel/tools/combined-tree.sh`, then `lanes.sh`, of `claude/lead-integration` 0a504095), compiled and run in `parallel/bare`: Darling's own AppKit in a plain process, not in Darling and not on macOS. `intent/intent.py find`, scene document: exception in 9 of 40 rows, wrong mark in 16 to 21 of 40. After this repair and the title's: 94 of 100 rows as wanted (3 of 40 before, with the files area's repairs 01 to 06 laid in both).
Branch `claude/discovery-audit`, `lab/discovery-audit/`.

## Reproduce
With TREE, WORK as `parallel/bare/README.md` says and BARE its folder: `$BARE/run.sh intent/intent.m document = "t:a undoall"` and `= "t:b"`. Both must say ok.

## Affected
bibdesk, coteditor, jslegendre-themeengine, markdown-preview, markedit, paintbrush, sequel-ace, sourcetree, virtualc64: those that use the document's own undo manager. Which do isn't known.

## Suggested repair
The files area's `workflows/repairs/00-document-knows-its-changes.patch`: the same repair, found apart. Ours is withdrawn.

## Test result
