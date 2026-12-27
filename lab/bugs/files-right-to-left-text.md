---
title: Hebrew and Arabic are laid out from left to right in Core Text
area: files
status: new
certainty: measured
apps: 63
functions:
counted: upper bound, by imports: apps that make lines, frames or typesetters with Core Text; NSTextView apps (106) come on top if AppKit lays out through it
needs: fonts with Hebrew and Arabic
duplicates:
---

## Expected
Letters run from right to left, mixed with Latin by Unicode's bidirectional algorithm (UAX 9), and `CTRunGetStatus` says `kCTRunStatusRightToLeft` (CTRun.h).

## Actual
`CTLine.m` has no notion of direction: runs and glyphs are placed in the order of the characters, each to the right of the one before. `CTRunGetStatus` always answers `kCTRunStatusNoStatus`. Arabic letters aren't joined either: "glyphs stay one per input glyph (no substitution...)", says the comment.

## Evidence
- `src/external/cocotron/CoreText/CTLine.m`: neither "bidi", "ubidi" nor a writing direction occurs; `CTRun.m:42`; `CTFont.m:2323` (the comment)
- `compat/demand/needs-2026-12-24.tar.xz` (what 219 surveyed apps link and send): 25 apps link `CTRunGetStatus`
- Read in the source: Darling `c84a55145e` with the 162 patches, `unfinished/in-work/merged.tar.xz` and `factory/source` of 25 December, 17:33 UTC. Not seen in a run
- Seen in a run of Darling's own code in a plain Linux process (`parallel/bare` of branch `claude/darling-parallel` at `39722789`, tree of `combined-tree.sh`: upstream `92d42acb50` with the 162 patches and `merged.tar.xz`; `factory/source` 01 to 18 not applied), 25 December. No Darling, no macOS: the logic is Darling's, the kernel and the services aren't. `text-right-to-left.m`: status 0 for Hebrew and Arabic, the first letter at 0.0 on the left, letters run rightwards

## Reproduce
branch `claude/files-media-frameworks`, `lab/files-media-frameworks/tests/text-right-to-left.m` (needs `check.h` beside it). New; its syntax is checked against Darling's headers; it has run only in the Linux trial above, and must pass on macOS first to count.

## Affected
Everything written in Hebrew, Arabic, Persian or Urdu in native windows reads backwards. Browsers and Electron apps bring their own shaping and are not affected. By the same comment, scripts that need shaping (Devanagari, Thai marks) and ligatures come out wrong as well (hypothesis).

## Suggested repair
ICU is in Darling: `ubidi` for the order of runs. HarfBuzz, which is on every Linux, for joining and shaping. Both belong where `createRun` is called. Large, and it also gives ligatures and kerning by GPOS to every other language.

## Test result
