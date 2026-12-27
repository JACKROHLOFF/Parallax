---
title: Type a letter, press Forward Delete, Undo: the original letter is gone and the typed one stays
area: discovery
status: new
certainty: measured
apps: 106
functions: 
counted: upper bound, surveyed apps that import NSTextView
needs: parallel/bare
duplicates:
---

## Expected
Undoing everything gives back the text as it was. (Any undo has to; no reading of macOS is needed for this one.)

## Actual
"three", caret before the last e, type x, Forward Delete, Undo until nothing is left to undo: "threx". `NSUndoTextOperation.m`, `coalesceAffectedRange:…` takes every deletion after typing for a Backspace, shortens the typed text by one and forgets the letter that really went. It is in the source with and without the files area's repair 02.

## Evidence
Found by `intent/intent.py find` (scene text, 1 row in 60, shortened by itself to `left t:b delete`), with all of the files area's repairs laid. Run in `parallel/bare`, not in Darling. Branch `claude/discovery-audit`.

## Reproduce
In TextEdit, or the test in the patch (`appkit-text-forward-delete-after-typing.m`): two lines FAIL without it, all are ok with it.

## Affected
Every editor and text field. Forward Delete is fn-Delete on a Mac laptop and a key of its own on most Linux keyboards, so people here meet it more often than Mac users do (hypothesis).

## Suggested repair
`lab/discovery-audit/repairs-joined/05-forward-delete-after-typing.patch`, for the joined tree; fits with and without the files area's 02. **Discovery holds this one.**

## Test result
