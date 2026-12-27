---
title: Opening and saving a UTF-16 text garbles it; rich text loses title, author, paper, margins and tables; a rich text with pictures opens empty
area: ui
status: new
certainty: measured
apps: 106
functions:
counted: upper bound, by imports: surveyed apps that link NSTextView; how many save such files isn't counted
needs: nothing
duplicates:
---

## Expected
A file that is opened, changed by one letter and saved holds everything it held before; a file that can't be read is refused with a message.

## Actual
Found before the consolidation began, filed so that it isn't lost. (1) `-[NSString dataUsingEncoding:]` writes UTF-16 and UTF-32 without a byte order mark, so the same text read back is garbage. (2) A UTF-16 file is opened as Latin-1 and saved so. (3) RTF drops title, author and other properties, paper, margins, view and hyphenation. (4) `.rtfd` opens as an empty text. (5) A web archive opens as its bytes and is saved over. (6) RTF tables become plain text ("leftright") and are saved so. (7) HTML opens as plain words and can't be saved; `.doc`, `.docx`, `.odt` are refused and their files stay whole.

## Evidence
- Run on 2026-12-25 with Darling's own compiled code on plain Linux (`parallel/bare` of `claude/darling-parallel`; upstream 92d42acb50 with the 162 patches and merged.tar.xz), **not yet in a full Darling and not on macOS**.
- `workflows/tests/`: `data-byte-order-mark` (13 answers wrong), `text-files-of-each-kind`, `rtf-keeps-the-document`, `textedit-formats` (whole TextEdit).

## Reproduce
TextEdit: open a UTF-16 text, type a letter, save, open it again.

## Affected
Every editor that uses AppKit's reading and writing of text; UTF-16 also in any program that writes strings with `dataUsingEncoding:`.

## Suggested repair
branch `claude/workflows-and-review`, `lab/workflows/repairs/15` to `17` for (1) to (5). **Not in the build.** They pass Duet 1's gate together with 01 to 14 and 18, light mode only. (6) and (7): no repair.

## Test result
