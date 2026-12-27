---
title: A print job that an app sends to a file goes to the printer instead
area: files
status: new
certainty: measured
apps: 15
functions:
counted: upper bound, by imports: 15 name NSPrintJobSavingURL and NSPrintSaveJob
needs: nothing
duplicates:
---

## Expected
With `NSPrintSaveJob` and `NSPrintJobSavingURL` in the print info's dictionary, `runOperation` writes the PDF there and answers YES (Apple's pages on NSPrintInfo).

## Actual
Set in the dictionary, the way apps do it, the address is not read. Only the old key `NSSavePath` is, so the job's destination stays the printer; without a printer `runOperation` answers NO and there is no file. With a printer it would come out on paper (hypothesis, read from the code).

## Evidence
- `src/external/cocotron/AppKit/NSPrintInfo.m:475`: the path comes from `NSPrintSavePath` alone, else `kPMDestinationPrinter`; `NSPrintPanel.m:952` sets both keys, so the panel works
- Seen in a run of Darling's own code in a plain Linux process (`parallel/bare` of branch `claude/darling-parallel` at `39722789`, tree of `combined-tree.sh`: upstream `92d42acb50` with the 162 patches and `merged.tar.xz`; `factory/source` 01 to 18 not applied), 25 December. No Darling, no macOS: the logic is Darling's, the kernel and the services aren't: with `NSPrintJobSavingURL` NO and no file, set before or after the disposition, in a new or the shared print info; with `NSSavePath` YES and a file. A text of 150 lines then came out on 3 to 5 pages of A4
- `compat/demand/needs-2026-12-24.tar.xz` (what 219 surveyed apps link and send)
- Open: `PDFDocument` found no text in that PDF there. It may be the trial (Quartz not loaded); not looked into

## Reproduce
branch `claude/files-media-frameworks`, `lab/files-media-frameworks/tests/workflow-print.m` (needs `check.h` beside it). New; its syntax is checked against Darling's headers; it has run only in the Linux trial above, and must pass on macOS first to count.

## Affected
"Save as PDF" and exports in firefox, libreoffice, the JetBrains and Java apps, cmux, dbeaver.

## Suggested repair
In `_pushPrintSettings`, take the path of `NSPrintJobSavingURL` first and `NSPrintSavePath` after it, and put the URL into `_settingsSignature` so that a change counts.

## Test result
