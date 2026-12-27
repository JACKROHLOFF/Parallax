---
title: TextEdit prints an empty page and crashes: a text view never follows its layout manager to another text
area: ui
status: new
certainty: measured
apps: 106
functions:
counted: upper bound, by imports: surveyed apps that link NSTextView. How many move a layout manager between texts isn't counted
needs: nothing
duplicates:
---

## Expected
The view shows the text of its layout manager. Apple's own TextEdit sample relies on it for printing: it makes a view, takes the layout manager from its text and adds it to the document's.

## Actual
`UIFoundation/src/NSTextStorage.m`: `addLayoutManager:` tells the layout manager and not its views; `removeLayoutManager:` leaves the layout manager pointing at the text it was taken from, which may be gone next. The view prints its own empty text and releases it once more than it has: signal 11 in the next autorelease pool.

## Evidence
- Run on 2026-12-25 with Darling's own compiled code on plain Linux (`parallel/bare` of `claude/darling-parallel`; upstream 92d42acb50 with the 162 patches and merged.tar.xz), **not yet in a full Darling and not on macOS**.
- TextEdit whole: the printed view is empty; then signal 11 in `_objc_release`. With the repair the page has the words and nothing crashes.
- Printing itself isn't covered here: plain Linux has no printing service.

## Reproduce
TextEdit: Print. Test: branch `claude/workflows-and-review`, `lab/workflows/tests/print-with-another-text.m`.

## Affected
Printing in text editors; editors that switch documents under one view.

## Suggested repair
branch `claude/workflows-and-review`, `lab/workflows/repairs/11-text-view-follows-its-text.patch`. Trial. The document's text is held once too often after such a print, on purpose: the other way could crash.

## Test result
