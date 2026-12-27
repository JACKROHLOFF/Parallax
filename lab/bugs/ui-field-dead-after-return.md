---
title: After Return in a text field the keyboard is dead until the field is clicked again
area: ui
status: new
certainty: measured
apps: 163
functions:
counted: upper bound, by imports: surveyed apps that link NSTextField, NSSearchField or NSComboBox
needs: nothing
duplicates:
---

## Expected
Return sends the action and the person stays in the field: its text is selected and the next keys go into it. This is what macOS fields do in daily use and what the NSTextField documentation says of Return when nothing else takes it; a run on macOS should confirm the case with an action.

## Actual
`NSTextField.m`, `textDidEndEditing:` (line 605): Return ends the editing (`abortEditing` in `NSControl.m`, line 989) and sends the action, and nothing starts editing again. The field stays first responder without an editor, has no `keyDown:`, and every later key is lost. Escape in a search field after Return is lost too.

## Evidence
- Run on 2026-12-25 with Darling's own compiled code on plain Linux (`parallel/bare` of `claude/darling-parallel`; upstream 92d42acb50 with the 162 patches and merged.tar.xz), **not yet in a full Darling and not on macOS**.
- 9 of the 15 checks fail, three each for NSTextField, NSSearchField and NSComboBox: "hi", Return, "there" leaves the field empty.
- With `repairs/01-field-after-return.patch` all 15 pass, and 59 of Darling's own field, editor and responder tests answer as before.
- Counted in `compat/demand/needs-2026-12-24.tar.xz` (what 219 surveyed apps link and send).
- Part of the "dropped keys" cause: proven for this case.

## Reproduce
Type in a field, press Return, type on. Test: branch `claude/workflows-and-review`, `lab/workflows/tests/field-type-return-type.m` (needs `check.h` and `person.h` beside it).

## Affected
Chats, search fields, address bars, calculators, consoles, "add an item" fields: everything typed twice in a row. **A test that types once can't see it.**

## Suggested repair
branch `claude/workflows-and-review`, `lab/workflows/repairs/01-field-after-return.patch`: after the action, when the field is still first responder and has no editor, `selectText:`. A trial, not integrated.

## Test result
