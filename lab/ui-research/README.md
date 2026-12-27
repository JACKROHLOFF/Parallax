# UI research: rendering, windows, input, menus

Twenty-two bugs, fifteen guest tests, two scans and one extension of the explorer. Base: `claude/clever-clarke-vs4j2n` at 66300ecc.

**What is known and what isn't.** Every fault was read in the merged source, with file and line in its bug file. The numbers of apps are counted in `compat/demand/needs-2026-12-24.tar.xz` (219 apps) and, for F5 and its like, in the macOS recordings; most are upper bounds by imports. **No test here has run**, neither in Darling nor on a Mac: they compile for Intel against Darling's headers, no more. The right answers come from Apple's documentation, and each test names the lines that a Mac has to settle first.

The bugs are on `claude/darling-bug-report`, `lab/bugs/ui-*.md`. `manifest.json` lists bugs and tests for programs (`python3 manifest.py DIR_OF_BUGS` writes it again).

## What to repair first

By apps, by how often a person meets it in a day, and by the size of the repair. The order is a judgement.

| | bug | apps, at most | the repair | windows needed to test |
|---|---|---|---|---|
| 1 | `ui-search-as-you-type-never-searches` | 45 | small, one method | no |
| 2 | `ui-delete-splits-emoji` | 166 | small, one helper; can keep a document from being saved | no |
| 3 | `ui-table-command-click` | 53 | small | no |
| 4 | `ui-links-look-like-text` | 32 | small | no |
| 5 | `ui-desktop-dark-mode-ignored` | 140 | small, in our Linux desktop alone if wanted | yes |
| 6 | `ui-digits-change-width` | 118 | small to middling | no |
| 7 | `ui-live-resize-never-told`, `ui-resize-rules-ignored` | 105, 96 | middling, one place in the Wayland backend | yes, and a drag |
| 8 | `ui-read-only-text-ignores-keys`, `ui-lists-ignore-page-keys` | 100, 63 | small | no |
| 9 | `ui-menu-typing-finds-wrong-item`, `ui-long-popup-runs-off-screen` | 168, 109 | small, middling | yes |
| 10 | `ui-undo-after-input-method` | 166 | middling; for people who write Chinese, Japanese, Korean | no |
| 11 | `ui-composed-emoji-in-pieces`, `ui-font-features-ignored` | 166, 36 | large: a shaping engine | no |

## Causes that several bugs share

1. **One character, one glyph.** No shaping engine anywhere: composed emoji, font features, digits of one width, ligatures, kerning of today's fonts, and with the files agent's `files-right-to-left-text` Hebrew and Arabic. HarfBuzz in the one place that makes runs settles them together.
2. **Text is counted in UTF-16 units**, not in what a person sees as a character.
3. **The window system acts and AppKit isn't told**: resizing, the desktop's colours, the Dock's badge; the discovery agent's `...-never-told` bugs are the same thing for power, screens and keyboards.
4. **Set, stored, given back, never used.** Such a setting passes every test that sets it and reads it back.

## Where the present tests give false comfort

- Menu shortcuts are tested by asking the menu, not by sending the key to the app.
- Search fields are tested by their delegate and their button; that a list gets shorter while typing is looked at nowhere.
- Font features have two tests that assert the present answers (nothing, no) as right.
- Dark mode is tested by posting the notification that nobody posts outside of the test.
- The explorer clicks, chooses and types the word `quartz`. It holds no modifier, presses no key with a meaning, turns no wheel and drags nothing, so the five bugs above about keys, wheels and selections cannot show in its numbers.

## Finding more without us

- `settings_nobody_reads.py`: settings that apps make and Darling only stores. `leads-settings.tsv` has its 61 lines with at most one use of the getter; two are filed as bugs, the others are **leads, not read** (`setFloatsGroupRows:`, `setAllowsMagnification:` and `setCanHide:` look most promising). It has false alarms: `setBecomesKeyOnlyIfNeeded:` stands there and works.
- `constants_nobody_reads.py`: constants that apps link and that stand only where they are defined (`leads-constants.txt`). It led to the font features.
- Both want `NEEDS=` the unpacked needs files and the merged source (`research/forecast/get_tree.sh` on `claude/compat-research`), take under two minutes and run on any computer. Run them after each rebase and look at the lines that are new.
- `explore-by-hand.patch`: teaches the explorer (`mac-suite/suite/explore.h`) three things for every window it finds: rows by Shift and Command, an emoji typed and deleted in every text field, and the wheel with its phases. It says in words what was selected, typed and told, so that a recording from a Mac can be held against one from Darling. Off unless `BY_HAND=1`; old recordings stay comparable. `git apply --directory=lab` it from the top. It compiles; it hasn't run. **One recording on the Mac with `BY_HAND=1` is what turns most of this folder from read into measured**, for every app at once. It types into the app's own fields and takes the text out again: only in the lab's sandbox.

## Running the tests

One file each, built like the other guest tests, with AppKit (and CoreText for two). Lines `ok` and `FAIL`, last `END n checks, m failures`; 0 is good, 1 is a failure, 77 is a skip with its reason. A line that starts with `control:` checks the test itself: if it fails, the others mean nothing. `appkit-window-live-resize-by-hand.m` prints `READY` and its frame and waits for a drag.

## Looked at and found in order

CALayer drawing (order by `zPosition`, masks, corners, filters, shadows) has its own tests in `cocotron/tests` and reads what apps set. Completion handlers of NSAnimationContext, zooming, scroll views in scroll views.

## Not looked at

Accessibility, printing, drag and drop between apps, colour management, text in TextKit 2, touch bars. Nothing here was seen on a screen.
