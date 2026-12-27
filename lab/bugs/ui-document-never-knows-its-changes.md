---
title: Joined source only: a document never counts as changed, so closing it throws away what was typed
area: ui
status: new
certainty: measured
apps: 106
functions:
counted: upper bound, by imports of NSTextView; the document apps among them
needs: nothing
duplicates:
---

## Expected
A step that can be undone makes the document changed (`isDocumentEdited`, NSDocument documentation); closing it then asks or saves.

## Actual
Two changes that are right by themselves meet. Duet 1's `fix-foundation/06` lets `beginUndoGrouping` open a group inside the group of the event and leaves a group that the program opened for the program to close. `NSDocument.m` (`undoManager`, line 265) opens one on creation and never closes it; it had been closed by accident at the end of the first event. So two groups stay open for good: no change is counted, nothing gets on the undo stack, Undo raises "undo called with open nested group". `NSTextFieldBinder.m` does the same after each commit.

## Evidence
- Run on 2026-12-25 with Darling's own compiled code on plain Linux (`parallel/bare` of `claude/darling-parallel`; upstream 92d42acb50 with the 162 patches and merged.tar.xz), **not yet in a full Darling and not on macOS**.
- TextEdit whole, joined source as it is: words are typed, Close, the window closes with no question and nothing is saved. In the source before the join the same run passes, so this came with the join.
- Not only on Close and not only in TextEdit: a small document app of our own loses the words typed after a save on Close, on Quit, and after changing between two documents, whether it asks before closing or saves by itself (`tests/quit-keeps-my-work.m`, files read by another process: 8 of 8 answers wrong). With the repair alone all are right; in the source before the join they are right too.
- Nobody else has a repair for it: searched in the patches of `claude/darling-parallel` and `claude/lead-integration` on 25 December, 22:45 UTC.
- `parallel/eval/gate` passes the repair (light test).
- Duet 1's gate could not see it: its tests ask the undo manager alone.

## Reproduce
Joined source, TextEdit: New, type, save; type more, close, open again. Test: branch `claude/workflows-and-review`, `lab/workflows/tests/document-knows-its-changes.m`.

## Affected
Every document app; every window with bound fields after its first commit.

## Suggested repair
branch `claude/workflows-and-review`, `lab/workflows/repairs/00-document-knows-its-changes.patch`. **Do this one first.** Trial, not integrated.

## Test result
