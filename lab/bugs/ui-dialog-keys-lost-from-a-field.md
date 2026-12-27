---
title: Return and Escape in a text field don't press OK and Cancel
area: ui
status: new
certainty: measured
apps: 163
functions:
counted: upper bound, by imports: surveyed apps that link NSTextField, NSSearchField or NSComboBox; hurt are dialogs with a field
needs: nothing
duplicates:
---

## Expected
While a person types in a field of a dialog, Return presses the default button unless the field's action takes it (NSTextField documentation, `textDidEndEditing:`), and Escape presses the button that has Escape as its key: the window looks for such a button first and only then sends `cancelOperation:` (NSResponder documentation).

## Actual
Return: `NSTextField.m` line 605 ends the editing, sends the action to nobody and stops. Escape: `NSWindow.m` line 5228 gives the key to the field's editor at once; it goes up as `cancelOperation:`, which the window answers with nothing. The window's buttons are asked only when nobody is typing.

## Evidence
- Run on 2026-12-25 with Darling's own compiled code on plain Linux (`parallel/bare` of `claude/darling-parallel`; upstream 92d42acb50 with the 162 patches and merged.tar.xz), **not yet in a full Darling and not on macOS**.
- `form-by-keyboard.m`: both fail, and pass with `repairs/04-dialog-keys.patch`. 171 of Darling's own tests on fields, windows, menus, alerts and responders answer as before (155 pass).
- **One fault hid another:** Escape seemed to work, because Return before it had left the field without an editor.
- Counted in `compat/demand/needs-2026-12-24.tar.xz` (what 219 surveyed apps link and send).

## Reproduce
In a dialog with a name field, OK and Cancel: type a name, press Return; again, press Escape. Test: branch `claude/workflows-and-review`, `lab/workflows/tests/form-by-keyboard.m`.

## Affected
Renaming, "new folder", passwords, every small question with a field.

## Suggested repair
branch `claude/workflows-and-review`, `lab/workflows/repairs/04-dialog-keys.patch`. A composition of an input method keeps its Escape. A trial, not integrated.

## Test result
