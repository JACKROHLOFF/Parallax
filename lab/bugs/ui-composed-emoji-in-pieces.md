---
title: Emoji with a skin tone, flags and families are drawn as several pictures, over or beside one another
area: ui
status: new
certainty: measured
apps: 166
functions:
counted: upper bound, by imports: surveyed apps that link NSTextView or NSTextField; 73 make lines with Core Text
needs: nothing
duplicates:
---

## Expected
One picture for the whole sequence (Unicode Technical Standard 51).

## Actual
Core Text: `createClusterRun` (`CTLine.m` line 415) finds the right font for the whole sequence, but keeps one glyph per character, all at one place with no advance after the first. So the brown square is drawn over the thumb and the letters of a flag over each other. AppKit's own text: `fixFontAttributeInRange:` (`NSMutableAttributedString.m` line 44) looks for a font for each character by itself, and `NSGlyphGenerator.m` makes one glyph for each, side by side: a flag becomes two boxed letters, a family three people. The joiner and the sign that asks for colour (U+200D, U+FE0F) may show as missing glyphs; that part is a guess. Read in source.

## Evidence
Not covered by `coretext-color-font-fallback.c`, which tests single emoji. Source: the merged tree of `claude/clever-clarke-vs4j2n` at 66300ecc (`research/forecast/get_tree.sh` of `claude/compat-research` makes it), paths below `src/external/cocotron/AppKit/`. Counted in `compat/demand/needs-2026-12-24.tar.xz`. Nothing was run in Darling by this agent.

**Seen in a run** (2026-12-25, Darling's own code on plain Linux, not a full Darling): 9 of the 10 checks fail. Core Text gives 2 glyphs for a skin tone or a flag and 3 for a keycap; in AppKit's text a family is 72 points wide where one picture is 24. "One glyph for each character" is therefore proven for both ways of drawing text.

## Reproduce
Type a flag in any text field. Test: branch `claude/ui-research-vs4j2n`, `lab/ui-research/tests/appkit-text-composed-emoji.m`, no windows needed, but a font with colour emoji.

## Affected
Chats, notes, browsers' own fields, file names. The heart in its usual form is a sequence as well.

## Suggested repair
The sequence has to go through the font's GSUB table (HarfBuzz, see `ui-font-features-ignored`). Until then: draw only the first glyph of an emoji sequence in `createClusterRun` and let the others be null glyphs, in the text system too; a thumb without its skin tone is better than one under a square.

## Test result
