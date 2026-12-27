---
title: A text that can be read but not edited ignores every key: no scrolling, no selecting, no Escape
area: ui
status: new
certainty: measured
apps: 100
functions:
counted: upper bound, by imports and selectors: surveyed apps that link NSTextView and send setEditable:
needs: nothing
duplicates:
---

## Expected
In a selectable, not editable text Page Up, Page Down, Home and End scroll, Shift with the arrows selects, and a key that means nothing there goes on along the responder chain, so Escape closes the sheet around it and Tab goes to the next control. Known from everyday use of macOS and Apple's Text Editing guide; **not recorded by us, one run of the test on a Mac settles it.**

## Actual
`NSTextView.subproj/NSTextView.m`, `keyDown:` (line 3848) does something only `if ([self isEditable])` and otherwise drops the key without passing it on. The field editor of a label that can be selected is such a view as well. Read in source.

## Evidence
 Source: the merged tree of `claude/clever-clarke-vs4j2n` at 66300ecc (`research/forecast/get_tree.sh` of `claude/compat-research` makes it), paths below `src/external/cocotron/AppKit/`. Counted in `compat/demand/needs-2026-12-24.tar.xz`. Nothing was run in Darling by this agent.

## Reproduce
Click into a licence text, a log or a copyable label, press Page Down, Shift-Right, Escape or Tab. Test: branch `claude/ui-research-vs4j2n`, `lab/ui-research/tests/appkit-text-read-only-keys.m`, no windows needed.

## Affected
Licence, log, help, changelog and message texts; selectable labels keep the keyboard for themselves (Tab goes nowhere). Work by keyboard stops there.

## Suggested repair
Send the key through `interpretKeyEvents:` when the view is selectable, and `[super keyDown:]` when it is neither. The commands that change text have to refuse in a view that isn't editable (`insertText:replacementRange:` does; `insertText:`, `deleteBackward:` and the others need the same check at the top, or in `shouldChangeTextInRanges:`).

## Test result
