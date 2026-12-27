---
title: Windows of Qt programs have nothing in them for a screen reader: a view's old accessibility answer is never asked for
area: lead
status: new
certainty: measured
apps: 28
functions: 665
counted: open recordings of macOS: apps with Qt's window or view class, and what they do there
needs: nothing
duplicates:
---

## Expected
A view that answers only `accessibilityAttributeValue:` (the way from before 10.10) is heard by whoever asks `accessibilityChildren`. macOS's recordings show it: the recorder asks the new method and gets Qt's buttons, boxes and texts.

## Actual
`NSView accessibilityChildren` gives the subviews and never asks the class's own old method. Qt has nothing else: in 5.15, 6.2, 6.5, 6.8 and today's version `qnsview_accessibility.mm` overrides only the old one, and switches its accessibility on in it. So the window looks empty.

## Evidence
- Run `before-1`: iaito 2 things found where macOS has 55, vcmi 2 of 41. Every element there reads "1 views".
- In that run 70 of the 665 lost functions are these two apps': most are the tester's blindness, not the app's. Two buttons clicked by eye in iaito worked.
- Test below: fails before the repair, passes after it, in `parallel/bare`. Not run with a Qt app, not in Darling.

## Reproduce
`patches/lead-old-accessibility-answers.patch` brings `tests/appkit-accessibility-old-answers.m`. Whole: iaito and vcmi in the farm; the first window must list more than "1 views".

## Affected
For people: screen readers, voice control and window tools in every Qt program. For us: every number about a Qt program is too low.

## Suggested repair
The patch: when the class has an `accessibilityAttributeValue:` of its own, ask it for the children; if that ends in NSView's again, the subviews are the answer.

## Test result
