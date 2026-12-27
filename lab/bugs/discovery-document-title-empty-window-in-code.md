---
title: A document whose window is made in code has no title
area: discovery
status: new
certainty: measured
apps: 4
functions: 
counted: surveyed apps that link NSDocument and send addWindowController:
needs: parallel/bare; the expected side rests on a Mac run that is still to be done
duplicates:
---

## Expected
`addWindowController:` with a window that is there already gives the window the document's name.

**This rests on our reading of macOS**; no Mac has run it yet (`VERIFY.md`, 12).

## Actual
`-[NSWindowController setDocument:]` only keeps the document. The title is set when a nib is loaded or the file changes, so a window made in code is called "".

## Evidence
Joined tree (`parallel/tools/combined-tree.sh`, then `lanes.sh`, of `claude/lead-integration` 0a504095), compiled and run in `parallel/bare`: Darling's own AppKit in a plain process, not in Darling and not on macOS. `intent.py find`, scene document: 7 of 40 rows before, 32 of 40 once the undo fault no longer hid it.
Branch `claude/discovery-audit`, `lab/discovery-audit/`.

## Reproduce
The test in the patch, with and without it, in `parallel/bare` or on a Mac: every line must say `ok`.

## Affected
bibdesk, markdown-preview, markedit, virtualc64 may be affected (hypothesis).

## Suggested repair
Branch `claude/discovery-audit`, `lab/discovery-audit/repairs-joined/04-document-window-in-code-title.patch`, for the joined tree, one cause with its test inside. **Discovery holds this one**; nobody else needs to write it. Tried in bare, not yet in Darling.

## Test result
