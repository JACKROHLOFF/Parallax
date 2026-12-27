---
title: Saving or copying rich text loses alignment, indents, spacing, tabs, links and more, and colours what follows
area: ui
status: new
certainty: measured
apps: 106
functions:
counted: upper bound, by imports: surveyed apps that link NSTextView; hurt are those that save, open, copy or paste rich text
needs: nothing
duplicates:
---

## Expected
A text saved as rich text, opened again or pasted elsewhere looks as it did: `RTFFromRange:documentAttributes:` and `initWithRTF:documentAttributes:` write and read the text's attributes (NSAttributedString documentation).

## Actual
`RTF.subproj/NSRichTextWriter.m` writes font, size, bold, italic, underline and colours, nothing else; `NSRichTextReader.m` knows no word for paragraphs, links, strikethrough or raised text. Without a word, without an error: **all alignment, indents, line and paragraph spacing, tab stops, links, strikethrough, super- and subscript, baseline and kerning are gone.** A colour is never taken back: after one red word the rest of the text is red. Sizes lose their half points. **A file from a Mac that is opened, changed by one letter and saved has lost them for good.**

## Evidence
- Run on 2026-12-25 with Darling's own compiled code on plain Linux (`parallel/bare` of `claude/darling-parallel`; upstream 92d42acb50 with the 162 patches and merged.tar.xz), **not yet in a full Darling and not on macOS**.
- `rtf-keeps-formatting.m`: 21 checks fail, among them five that read a text written by hand after the RTF specification. With `repairs/06-rich-text-keeps-formatting.patch` all pass, and 93 more of Darling's own tests that name RTF, pasteboards or paragraph styles answer as before.
- Seen first in a whole app: Darling's own TextEdit, run on plain Linux (`tools/textedit.sh`, `tests/textedit-rich.m`): centre a line, save, close, open: it is on the left.
- Not repaired: tables, lists as lists, pictures in RTF, headers.
- Counted in `compat/demand/needs-2026-12-24.tar.xz` (what 219 surveyed apps link and send).

## Reproduce
In TextEdit: centre a line, save, close, open again. Test: branch `claude/workflows-and-review`, `lab/workflows/tests/rtf-keeps-formatting.m`.

## Affected
TextEdit, notes, mail, word processors; copying formatted text between any two apps.

## Suggested repair
branch `claude/workflows-and-review`, `lab/workflows/repairs/06-rich-text-keeps-formatting.patch`. A trial, not integrated. Before it is taken: compare with what macOS writes for the same text; the words `\slleading`, `\slminimum`, `\slmaximum` are from memory of files that macOS wrote.

## Test result
