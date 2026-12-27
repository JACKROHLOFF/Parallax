# What macOS does where the tests of java-windows fail

macOS 27.3 (26C62), Apple silicon. Full answers: `../../compat/asked/java-font-details.macos` and `java-control-details.macos`, with their programs beside them.

## jrs_font.c

- **"one kind can be made of the other": the test is wrong.** Aligning for fractions doesn't make a style fractional: 0x0 → 0x3, 0x3 → 0x3, 0x7 → 0x7. Aligning for whole pixels gives 0x0 for every style, so smoothing goes too. The styles for the hints are 0x0 when smoothing is off (aa 1), whatever the other hint; 0x3 for aa 0 and 2–8; 0x7 for the same with fractions on (fm 2).
- `JRSFontGetRenderingStyleForContext` of a new bitmap is 0x3f; after `JRSFontSetRenderingStyleOnContext` with 0x0, 0x3, 0x7 it is 0x30, 0x33, 0x37.
- **"whole pixels" of a box: the test is wrong for a smooth style.** With 0x3 and 0x7 the boxes are Core Text's own, with fractions (W in Helvetica 13: 0.2349 0 11.8574 9.3247). Only 0x0 gives whole pixels (0 0 13 10).
- Advances: 0x3 rounds each one (12 3 4 7 9 4), 0x7 doesn't. The functions return the sum of the widths and the union of the boxes. A transform scales and turns them; its offset plays no part.
- **"no characters, no font": macOS returns the font itself**, retained, for NULL and 0, and also when it has every character. NULL only when no font has them (half of a pair, private and unassigned signs). If one of several is missing, one font that has all of them.

## jrsui_controls.c

- **Nothing is drawn until the program has an `NSApplication`** (0 of 71 widgets without one). Way of asking: call `NSApplicationLoad()` first.
- **`JRSUIControlRelease(NULL)` ends the program with signal 5**: take that line out of the test. `JRSUIControlDraw` without a control, renderer or context and `JRSUIRendererRelease(NULL)` do nothing.
- With both changed, four checks are left:
  - "tab" draws nothing with direction right. It draws with up, down, north and south (2, 3, 6 and 7) in sizes mini to regular.
  - "menu item" (53) draws nothing in any of 4,032 settings; neither do 22, 26, 27, 38, 41, 55, 64 and 69.
  - "a point on the thumb" and "above the thumb": **`JRSUIControlGetHitPart` ignores `thumbStart` and goes by `kJRSUI_Key_value`.** In 200 with a proportion of 0.25: value 0 → thumb 0–50, 0.5 → 75–125, 1 → 150–200, before it trackMin (3), behind it trackMax (4), beside the bar none (0). `JRSUIControlGetScrollBarPartBounds` does go by `thumbStart`: thumb 14 0 43, 100 0 43, 143 0 43 for 0, 0.5, 1, at least 26 long, arrows 28 at both ends.
