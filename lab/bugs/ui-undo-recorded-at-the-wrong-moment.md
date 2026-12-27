---
title: Undo empties a text the program loaded, and is grey after commands that change the text storage
area: ui
status: new
certainty: measured
apps: 106
functions:
counted: upper bound, by imports: surveyed apps that link NSTextView; 13 send shouldChangeTextInRange:replacementString: or its plural themselves and lose Undo for those commands
needs: nothing
duplicates:
---

## Expected
A text view records Undo when a change is announced with `shouldChangeTextInRange(s):replacementString(s):` (NSTextView documentation), whoever makes it. `setString:` and `replaceCharactersInRange:withString:` announce nothing (Darling's own source records that macOS 10.14.4 and 26.7.3 don't ask there), so they are not undoable.

## Actual
`NSTextView.subproj/NSTextView.m` records in `_replaceCharactersInRange:...` (line 2926), its own way of changing the text, and not in `shouldChangeTextInRange:` (1140, 1173). So: 1. text a program sets is recorded as if typed: **Undo after opening empties the text**, and the document counts as changed and asks to be saved; reverting has the same effect a moment later. 2. A program that announces a change and edits the storage gets no Undo. 3. Marked text is announced and never recorded, see [Undo after a composed word](ui-undo-after-input-method.md).

## Evidence
- Run on 2026-12-25 with Darling's own compiled code on plain Linux (`parallel/bare` of `claude/darling-parallel`; upstream 92d42acb50 with the 162 patches and merged.tar.xz), **not yet in a full Darling and not on macOS**.
- 8 checks of `text-the-program-sets.m` fail and 2 of `edit-type-and-undo.m`; with `repairs/02-text-undo.patch` both pass, `document-whole-life.m` closes a reverted document without asking, and the UI agent's `appkit-text-undo-after-composition.m`, which aborted with "Range or index out of bounds", passes its 7 checks.
- 124 of Darling's own tests on text, undo, documents, fields and bindings answer the same with and without the repair (108 pass in both).
- `readFromData:` that sets the text before the view allows Undo doesn't meet case 1; a view from a nib with "Undo" ticked does.
- Counted in `compat/demand/needs-2026-12-24.tar.xz` (what 219 surveyed apps link and send).

## Reproduce
Open a file in an editor and press Command-Z. Tests: branch `claude/workflows-and-review`, `lab/workflows/tests/text-the-program-sets.m`, `edit-type-and-undo.m`, `document-whole-life.m` (need `check.h` and `person.h` beside them).

## Affected
Editors, notes, code editors, anything with a document. Losing the text by one Command-Z after opening is a risk to people's work, as the emptied text can be saved.

## Suggested repair
branch `claude/workflows-and-review`, `lab/workflows/repairs/02-text-undo.patch`: keep the announced ranges with their old text, record them in `didChangeText`, let the view's own commands drop the announcement, record nothing for the program's setters, and keep the first announcement while a composition goes on. One change for all three. A trial, not integrated. Unsure: whether macOS also records nothing for `replaceCharactersInRange:withRTF:`, and what it does with earlier steps when `setString:` replaces the text.

## Test result
