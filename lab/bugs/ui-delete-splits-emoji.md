---
title: Delete and the arrow keys take half an emoji or a letter without its accent
area: ui
status: new
certainty: measured
apps: 166
functions:
counted: upper bound, by imports: of 219 surveyed apps, those that link NSTextView or NSTextField
needs: nothing
duplicates:
---

## Expected
One press of Delete, Forward Delete or an arrow takes the whole character that a person sees. Apple's String Programming Guide (Characters and Grapheme Clusters) asks for exactly this with `rangeOfComposedCharacterSequenceAtIndex:`.

## Actual
`NSTextView.subproj/NSTextView.m`: `deleteBackward:` (line 1976), `deleteForward:` (1951), `moveForward:` (1555), `moveBackward:` (1839) and the two `...AndModifySelection:` count one UTF-16 unit. An emoji has two or more, so half a surrogate pair stays in the text. `selectionRangeForProposedRange:granularity:` (870) returns a range by characters unchanged, so a selection can end inside a pair too. Read in source. That such a text can then not be saved as UTF-8 (`dataUsingEncoding:` answers nil) is what follows from the encoding and wasn't tried in an app.

## Evidence
Only `transpose:` and `NSStringDrawer.m` in all of AppKit ask for composed characters. Source: the merged tree of `claude/clever-clarke-vs4j2n` at 66300ecc (`research/forecast/get_tree.sh` of `claude/compat-research` makes it), paths below `src/external/cocotron/AppKit/`. Counted in `compat/demand/needs-2026-12-24.tar.xz`. Nothing was run in Darling by this agent.

## Reproduce
Type an emoji in any text field, press Delete once. Test: branch `claude/ui-research-vs4j2n`, `lab/ui-research/tests/appkit-text-keys-whole-characters.m`, no windows needed.

## Affected
Everybody who types an emoji, a flag, or an accent as a separate character, in every AppKit text view and field. Possible loss of a document when it is saved.

## Suggested repair
One helper for the character before and behind an index (`rangeOfComposedCharacterSequenceAtIndex:`), used by the six commands, and `selectionRangeForProposedRange:` with NSSelectByCharacter widening to whole characters (`rangeOfComposedCharacterSequencesForRange:`). Combining marks: moving goes over letter and mark together; `deleteBackwardByDecomposingPreviousCharacter:` is the command that takes only the mark.

## Test result
