---
title: Text from top to bottom is placed by whatever was in memory
area: files
status: new
certainty: measured
apps: 11
functions:
counted: upper bound, by imports: apps that link CTFontGetVerticalTranslationsForGlyphs
needs: nothing
duplicates:
---

## Expected
`CTFontGetVerticalTranslationsForGlyphs` fills an array with the way from each glyph's horizontal origin to its vertical one (CTFont.h).

## Actual
The function prints a line and leaves the array as it was. The caller places the glyphs by what happened to be there.

## Evidence
- `src/external/cocotron/CoreText/CTFont.m:1920`
- `CTFontGetBoundingRectsForGlyphs` ignores the direction too
- `compat/demand/needs-2026-12-24.tar.xz` (what 219 surveyed apps link and send)
- Read in the source: Darling `c84a55145e` with the 162 patches, `unfinished/in-work/merged.tar.xz` and `factory/source` of 25 December, 17:33 UTC. Not seen in a run
- Seen in a run of Darling's own code in a plain Linux process (`parallel/bare` of branch `claude/darling-parallel` at `39722789`, tree of `combined-tree.sh`: upstream `92d42acb50` with the 162 patches and `merged.tar.xz`; `factory/source` 01 to 18 not applied), 25 December. No Darling, no macOS: the logic is Darling's, the kernel and the services aren't. `text-vertical.m`: the array still held 7777 in all four places

## Reproduce
branch `claude/files-media-frameworks`, `lab/files-media-frameworks/tests/text-vertical.m` (needs `check.h` beside it). New; its syntax is checked against Darling's headers; it has run only in the Linux trial above, and must pass on macOS first to count.

## Affected
Japanese and Chinese set vertically in inkscape, gimp and anki.

## Suggested repair
From the `vmtx` and `VORG` tables where a font has them; otherwise left by half the width and down by the ascent, as FreeType's `vertBearingX` and `vertBearingY` give it.

## Test result
