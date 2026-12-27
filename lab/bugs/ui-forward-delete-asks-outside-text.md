---
title: Forward Delete at the end of a text asks the app about a character that does not exist
area: ui
status: new
certainty: measured
apps: 12
functions:
counted: by selectors: surveyed apps whose own classes implement textView:shouldChangeTextInRange(s):
needs: nothing
duplicates:
---

## Expected
The delegate is asked about ranges inside the text only. To be checked on a Mac: whether it is asked with an empty range or not at all.

## Actual
`NSTextView.subproj/NSTextView.m`, `deleteForward:` (line 1951): with the insertion point at the end it asks `shouldChangeTextInRange:{length, 1}` first and looks whether the range fits only afterwards (the line marked `// TEST`). A delegate that cuts the range out of the string gets NSRangeException. The first half is read in source; that a given app ends or drops the event because of it is a guess.

## Evidence
 Source: the merged tree of `claude/clever-clarke-vs4j2n` at 66300ecc (`research/forecast/get_tree.sh` of `claude/compat-research` makes it), paths below `src/external/cocotron/AppKit/`. Counted in `compat/demand/needs-2026-12-24.tar.xz`. Nothing was run in Darling by this agent.

## Reproduce
Forward Delete (fn Delete) at the end of a text. Test: branch `claude/ui-research-vs4j2n`, `lab/ui-research/tests/appkit-text-forward-delete-at-end.m`, no windows needed.

## Affected
alfred, betterdisplay, bettertouchtool, cmux, coteditor, iterm2, sequel-ace, sourcetree and four more implement the method.

## Suggested repair
Move the check for the end above the question to the delegate and return there.

## Test result
