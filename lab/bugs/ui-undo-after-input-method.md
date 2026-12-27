---
title: Undo after a composed word leaves the unfinished composition in the text, or cuts other text
area: ui
status: new
certainty: measured
apps: 166
functions:
counted: upper bound, by imports: surveyed apps that link NSTextView or NSTextField; met by people who write with an input method
needs: nothing
duplicates:
---

## Expected
Undo takes away the whole composed word and brings back what it replaced. Marked text is provisional by the documentation of NSTextInputClient.

## Actual
`NSTextView.subproj/NSTextView.m`: `setMarkedText:selectedRange:replacementRange:` (line 3714) changes the storage without telling the undo manager. The final `insertText:` (3578) then registers the marked text as the text before. So Undo turns "你" back into "ni", and a selection that the composition replaced never returns. `unmarkText` (3779), a composition ended by a click, registers nothing at all, and earlier steps then hold wrong places: Undo cuts text that belongs to something else. Read in source; the texts that result are worked out by hand and are what the test asks.

## Evidence
The backend commits by `cancelComposition` and then `commitComposition:` (`NSCGSInputMethod.m` line 58), which hides the first case for real input methods under Wayland and X11, because the marked text is emptied before; **the lost selection and the click remain there**. Input methods inside the program and web engines that call the methods directly meet all three. No existing test of compositions looks at undo. Source: the merged tree of `claude/clever-clarke-vs4j2n` at 66300ecc (`research/forecast/get_tree.sh` of `claude/compat-research` makes it), paths below `src/external/cocotron/AppKit/`. Counted in `compat/demand/needs-2026-12-24.tar.xz`. Nothing was run in Darling by this agent.

**Seen in a run** (2026-12-25, Darling's own code on plain Linux, not a full Darling): "ab" with a composed word undone gives "anib", a replaced selection doesn't return. The test's own control failed for another reason, [Undo recorded at the wrong moment](ui-undo-recorded-at-the-wrong-moment.md), whose trial repair covers this bug as well.

## Reproduce
Select a word, write another over it with a Chinese, Japanese or Korean input method, press Command-Z. Test: branch `claude/ui-research-vs4j2n`, `lab/ui-research/tests/appkit-text-undo-after-composition.m`, no windows needed.

## Affected
Everybody who writes Chinese, Japanese or Korean, in every AppKit text.

## Suggested repair
When marking begins, keep the replaced attributed text and its range. When it ends (commit or `unmarkText`), register one undo operation from that text to the final one, with the marked range as the replacement range; when it is cancelled, put the kept text back.

## Test result
