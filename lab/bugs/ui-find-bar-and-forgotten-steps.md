---
title: Tab doesn't reach the Replace field of the find bar, and typing after an app forgets its undo steps can't be undone
area: ui
status: new
certainty: measured
apps: 106
functions:
counted: upper bound, by imports: surveyed apps that link NSTextView
needs: nothing
duplicates:
---

## Expected
Tab goes from Find to Replace. After `removeAllActions`, new typing is a new step.

## Actual
1. `NSTextFinder.m` never links the two fields, so what is typed after Tab is lost, and Replace All deletes the words. 2. `NSTextView.m` adds typing to its last recorded step without asking whether the undo manager still has it; apps forget steps after opening, saving or reverting.

## Evidence
- Run on 2026-12-25 with Darling's own compiled code on plain Linux (`parallel/bare` of `claude/darling-parallel`; upstream 92d42acb50 with the 162 patches and merged.tar.xz), **not yet in a full Darling and not on macOS**.
- Find "two", Tab, "2", Replace All: "one two one two" becomes "one  one ".

## Reproduce
TextEdit: Find and Replace by keyboard. Tests: branch `claude/workflows-and-review`, `lab/workflows/tests/find-bar-by-keyboard.m`, `undo-after-forgetting.m`.

## Affected
Text editors.

## Suggested repair
branch `claude/workflows-and-review`, `lab/workflows/repairs/12-find-bar-tab.patch`, `13-typing-after-forgetting.patch`. Trials.

## Test result
