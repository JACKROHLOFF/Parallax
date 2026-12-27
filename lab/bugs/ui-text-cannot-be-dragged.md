---
title: Selected text cannot be dragged with the mouse
area: ui
status: new
certainty: measured
apps: 106
functions:
counted: upper bound, by imports: surveyed apps that link NSTextView
needs: windows
duplicates:
---

## Expected
Pressing on selected text and moving drags it, inside the text, to another view or another program; with Option it is copied (Mac User Guide). NSTextView has `dragSelectionWithEvent:offset:slideBack:` for it.

## Actual
`NSTextView.subproj/NSTextView.m`, `mouseDown:` (line 3937) begins a new selection wherever the press is. Nothing in the text view's sources begins a dragging session; the generated `dragSelectionWithEvent:offset:slideBack:` (`written/AppKit/src/NSTextView+AppKit.m` line 49) is a stand-in that nobody calls; accepting a drop is written (`performDragOperation:`, line 4387). Read in source.

## Evidence
 Source: the merged tree of `claude/clever-clarke-vs4j2n` at 66300ecc (`research/forecast/get_tree.sh` of `claude/compat-research` makes it), paths below `src/external/cocotron/AppKit/`. Counted in `compat/demand/needs-2026-12-24.tar.xz`. Nothing was run in Darling by this agent.

**Seen in a run** (2026-12-25, Darling's own code on plain Linux): `workflows/tests/edit-select-and-drag.m` of `claude/workflows-and-review` presses on a selected word and moves; the text stays. No window server ran, so only the text view's part is shown.

## Reproduce
Select a word in a text, press on it and move. Needs windows and a pointer; **no windowless test covers it.** `appkit-dragging-session-live.m` shows how a session is driven.

## Affected
Editors and notes: rearranging text by mouse, dragging a link or a word into another app.

## Suggested repair
In `mouseDown:`, when the press is a single click inside a selection that isn't empty: wait for a movement of some points (then write the selection to a dragging item and begin the session, removing the text after a move inside the same view) or for the release (then set the insertion point).

## Test result
