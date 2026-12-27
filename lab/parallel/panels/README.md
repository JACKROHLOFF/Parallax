# System panels (lane "panels")

macOS's own Spelling, Substitutions, Colors, Fonts, Typography and About panels for Darling, made from what recorded apps showed of them on macOS 27.3.

State: **compiled** for x86_64 and arm64 with Darling's headers, and **run here** in a stand-in (GNUstep on Ubuntu). **No panel has been seen on a Darling screen yet.**

## Patches, in this order

`git apply` in the root of the combined tree. Tried on the in-work trees of d3e7f58 and 15f6748.

| Patch | What it does | In the stand-in, against the recordings |
| --- | --- | --- |
| `0001-panel-builder` | One builder makes the views from a generated table | the others need it |
| `0002-spelling-and-substitutions` | Both panels, the spell checker behind them, the user's quotes | Spelling opens the same 34 of 34, steps 424 of 460. Substitutions 6 of 7, steps 62 of 64 |
| `0003-colour-panel` | Five pickers, palettes that are kept, opacity, swatches | opens the same 23 of 26, steps 538 of 737 |
| `0004-about-panel` | Standard About panel | words and order the same 192 of 192, size 129 of 169 (the rest hangs on font widths here) |
| `0005-font-panel` | Collections, families under their letters, typefaces, favorites, Typography panel; no nib | opens the same 17 of 25, steps 300 of 344 (which fonts there are is left out) |
| `0006-show-and-hide-in-the-menu` | "Show Fonts" reads "Hide Fonts" while the panel is open | compiled only |

After them, with a real Darling: `mac-suite/suite/try.sh AppKit appkit-panel-about-as-recorded appkit-panel-colors-as-recorded appkit-panel-fonts-as-recorded appkit-panel-spelling-as-recorded appkit-panel-substitutions-as-recorded` (the tests are in `tests/`), then `farm/functions.py TAG`. Before: 0 of 107 functions in the system's own panels (`farm/results/un-3-functions.txt`).

## Tools

| File | What it does |
| --- | --- |
| `panel_facts.py`, `panel-facts.json` | Joins all recordings (blind lists stay shut) into one table for each panel. `panel_facts.py show fonts`, `show colours Rename` |
| `consensus.py`, `system-behaviour.json` | What does the same in many unrelated programs is macOS's own: 169 steps with what they do. `consensus.py show alert` |
| `panel_table.py`, `generated/` | Makes the C tables. `panel_table.py measured ANSWER.macos` takes places that the Mac measured |
| `compile.sh TREE FILE.m...` | Compiles AppKit files or whole paths for both processors in seconds, without a build tree |
| `player.h` | Walks a recorded way and tells what changed in the recorder's words |
| `native/run.sh TREE OUT`, `native/replay.py OUT/panels -v` | Builds the tree's sources here and plays every recorded walk on them, about 25 seconds in all: what differs, how often, in which app. Runs differ by up to 4 steps, since the stand-in's clipboard server sometimes drops a reply |
| `make_tests.py OUT/panels`, `native/tests.sh OUT` | Writes guest tests from the recordings, and runs them here first (four of five; Substitutions needs Darling's text view) |
| `make_patches.py CLEAN EDITED` | Writes `patches/` again |
| `ask/panel-places.m` | The question to the Mac, see below |

To take another panel or window: add its title to `TITLES` in `panel_facts.py`, write its parts into `panel_table.py`, name its opening action in `make_tests.py`.

## Open

- Places marked L in `generated/` are laid by hand within recorded sizes. `ask/panel-places.m` asks macOS for all of them, for the order of the web safe colors, the 51 colors of the third list and the CMYK numbers.
- Of the 199 color steps that differ, most hang on macOS's CMYK and display profiles (blue is 87, 61, 0, 0 % there, 100, 100, 0, 0 % here); in three recordings the RGB fields take letters, in eight they don't.
- Whether a font panel shows the style menu: 5 of 25 programs had none, and nothing recorded says why.
- Open and Save: the recorder can't see into them (another process). Known are only the sizes: Open 880 x 448 (73 programs), Save 370 wide and 167 to 354 high. Their code belongs to the cloud session.
