---
title: After an entry in a list is edited the arrows are dead, and Escape doesn't give an edit up
area: ui
status: new
certainty: measured
apps: 57
functions:
counted: upper bound, by imports: surveyed apps that link NSTableView; hurt are lists with cells that can be edited
needs: nothing
duplicates:
---

## Expected
Return, Tab and Escape end the edit and the list has the keyboard again; Escape leaves the entry as it was.

## Actual
`NSTableView.m`, `_finishEditingWithTextMovement:` (line 2694) ends with `makeFirstResponder: nil`, whatever ended the edit, so the window has the keys and the list none. Nothing in the table answers `cancelOperation:`: after Escape the edit goes on. Tab doesn't go to the next column either (the code for it stands there, switched off with a FIX comment; not repaired here).

## Evidence
- Run on 2026-12-25 with Darling's own compiled code on plain Linux (`parallel/bare` of `claude/darling-parallel`; upstream 92d42acb50 with the 162 patches and merged.tar.xz), **not yet in a full Darling and not on macOS**.
- `list-sort-edit-remove.m`: 3 of 18 checks fail and pass with `repairs/05-list-keys-after-edit.patch`; the same 171 tests answer as before.
- Whether macOS begins to edit the next row after Return isn't settled; in neither case are the keys lost.

## Reproduce
Double-click an entry, type, press Return, press Down. Test: branch `claude/workflows-and-review`, `lab/workflows/tests/list-sort-edit-remove.m`.

## Affected
Lists of files, tasks, layers and rules with cells of the older kind.

## Suggested repair
branch `claude/workflows-and-review`, `lab/workflows/repairs/05-list-keys-after-edit.patch`. A trial, not integrated.

## Test result
