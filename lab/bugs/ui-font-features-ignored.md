---
title: Font features that an app asks for (digits of one width, small capitals, ligatures off or on, stylistic sets) do nothing
area: ui
status: new
certainty: measured
apps: 36
functions:
counted: upper bound, by imports: surveyed apps that link one of the four names for feature settings
needs: nothing
duplicates:
---

## Expected
The font substitutes the glyphs, and `CTFontCopyFeatureSettings` lists the settings (Core Text documentation).

## Actual
`CTFont.m` line 1981: "creating one from a descriptor does not read the descriptor's feature-settings attribute", the call always answers NULL. `kCTFontOpenTypeFeatureTag` and `...Value` stand only where they are defined. There is no engine for the tables GSUB and GPOS anywhere in the tree: no ligatures at all (`fi`, the arrows of programming fonts), and kerning only from the old `kern` table (`KTFont_FT.m` line 174 says so), which most fonts of today no longer carry. Read in source.

## Evidence
**Shared cause** with `files-right-to-left-text`, `ui-composed-emoji-in-pieces` and `ui-digits-change-width`: one glyph for one character. `coretext-font-feature-settings.c` and `coretext-has-feature-setting.c` in `cocotron/tests` assert the present answers (NULL and false), so they stay green and will fail when this is repaired. Source: the merged tree of `claude/clever-clarke-vs4j2n` at 66300ecc (`research/forecast/get_tree.sh` of `claude/compat-research` makes it), paths below `src/external/cocotron/AppKit/`. Counted in `compat/demand/needs-2026-12-24.tar.xz`. Nothing was run in Darling by this agent.

## Reproduce
Choose a programming font with ligatures in an editor. Test: branch `claude/ui-research-vs4j2n`, `lab/ui-research/tests/appkit-font-digits-and-features.m` (last two checks), no windows needed.

## Affected
coteditor, ghostty, iterm2, 1password among the 36; browsers and Electron apps shape their own text and link the names for other reasons.

## Suggested repair
HarfBuzz, which is on every Linux with the desktop, in the one place that makes runs (`CTLine.m`), and the text system of UIFoundation laying out through the same function. This is large; `tnum` alone is small and helps most apps.

## Test result
