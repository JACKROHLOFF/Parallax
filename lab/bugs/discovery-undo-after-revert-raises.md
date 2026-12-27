---
title: Undo after "Revert" raises: the text's old undo steps are still offered
area: discovery
status: new
certainty: measured
apps: 3
functions: 
counted: surveyed apps that send or have revertToContentsOfURL:ofType:error:
needs: document-undo-raises repaired first; parallel/bare
duplicates:
---

## Expected
Not known: either the undo steps go with the revert, or undoing works. An exception is neither.

**This rests on our reading of macOS**; no Mac has run it yet (`VERIFY.md`, 12).

## Actual
Undo is offered after the revert and applies old ranges to the new text: `NSInvalidArgumentException ... Range or index out of bounds`.

## Evidence
Joined tree (`parallel/tools/combined-tree.sh`, then `lanes.sh`, of `claude/lead-integration` 0a504095), compiled and run in `parallel/bare`: Darling's own AppKit in a plain process, not in Darling and not on macOS. 4 of 100 rows of `intent.py find`, after the undo repair.
Branch `claude/discovery-audit`, `lab/discovery-audit/`.

## Reproduce
With TREE, WORK as `parallel/bare/README.md` says and BARE its folder: `$BARE/run.sh intent/intent.m document = "t:a revert undoall"`. On a Mac: is Undo grey after the revert?

## Affected
bibdesk, coteditor, markedit.

## Suggested repair
The files area's `workflows/repairs/10-revert-to-saved.patch` forgets the undo steps on revert. Whether macOS does is the question for the Mac.

## Test result
