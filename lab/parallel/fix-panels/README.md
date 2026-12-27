# fix-panels: macOS's own panels on Darling's own AppKit
State of 25 Dec 2026, 21:40 UTC. Stopped on the owner's word with work left; nothing here has run in a real Darling. Base: the packed tree of `../bare` (all 37 merged patches).

| What | Before | After | Command (in `../bare`, after `. ./env.sh`) |
|---|---|---|---|
| The five recorded panel tests as they came | 1 of 5 | 2 of 5 (About, Fonts) | `FOLDER=$PWD/../panels/tests python3 tests.py` |
| The same five, corrected (below) | 2 of 5 | **5 of 5** with `patches/` | `FOLDER=$PWD/../fix-panels/tests python3 tests.py` |
| All tests in that folder | 2 of 9 | **9 of 9** with `patches/` | the same |
| All 73 recorded walks through the panels, steps that do what macOS did | 1,207 of 1,665 | **1,379** with `wip/` too | `python3 ../fix-panels/walks/walks.py` (21 s; `-w`, `-v` say what differs) |
| - colours, fonts, spelling, substitutions | 526, 276, 343, 62 | 537, 317, 463, 62 of 737, 354, 510, 64 | |
| Darling's own tests | 2,148 of 2,505 | 2,149 with `patches/` | `python3 tests.py` (9 minutes here) |
| `tests/src/contacts_store.m` | fails in line 182 | passes with `wip/07` | `./run.sh $TREE/tests/src/contacts_store.m` |

`bare-writes.patch` first (`git apply` at the repository's root): `../bare/shim.c` didn't lead mkdir, rename, unlink, chmod, mkstemp and others into the guest's root, so no program could make a folder or save a file below its home. The spelling tests need it. It isn't applied here because `bare/` is the lead's.

## Checked: `patches/`, in this order
Whole of `tests.py` passed over them (two "no longer pass", both explained: `system-version-platform` needs a `SystemVersion.plist` that the pack doesn't bring, its link in the guest's root leads nowhere; `filemanager-directory-urls-memory` had no end while four compilers ran and passes alone).
The six compile for x86_64 and arm64, except `03`: x86_64 only, `../panels/compile.sh` lacks the header folder of `corefoundation`.

1. `01-color-from-cmyk`: colours made of inks can be turned into every RGB and gray space.
2. `02-font-panel-style-stays`: the style button keeps what was chosen.
3. `03-mutable-character-set`: `[[NSMutableCharacterSet alloc] init]` could not be filled. General: every program that builds a set this way.
4. `04-spell-engine`: Darling had no spell checker at all behind its class. Now one that reads Hunspell's dictionaries, our own code. Against the real libhunspell, 6,000 random words each: en_US, es, it, ru 100 %, de 99.9 %, en_GB 98.4 %, hu 95.1 %; loads in 6 to 38 ms. (The dictionaries and the library were test material and are not in the repository.)
5. `05-spell-checker`: languages, results for "nothing wrong", learned and ignored words, completions as macOS answers them.
6. `06-search-field-sends-while-typing`: search fields said nothing before Return. GUESS: 0.3 seconds of pause.

## Not checked by the whole run: `wip/`, after all of `patches/`
Compiled, their own tests and the tests named after their files (calendar, date, search, spell, color, font, panel) show no loss; the whole run was stopped at 262 of 2,798 programs.

- `07-equal-dates-and-calendars` with `wip/tests/nsdatecomponents-equal.m`. Compiled for x86_64 only. May overlap with `fix-foundation`: compare before merging.
- `08-typed-word-stays`: 120 of the recorded spelling steps.
- `09-font-panel-without-a-font`: 32 font steps, 14 openings. Touches `NSFontManager.m`, which lies in `fix-appkit-1`'s range.

**Exact next step:** `python3 tests.py` with `patches/` and `wip/` applied; when nothing is lost, move the three from `WIP` to `CAUSES` in `make_patches.py` and the test to `tests/`.

## The tests that were changed, and why that is right
`correct_tests.py` writes `tests/appkit-panel-*` from `../panels/tests`; what macOS was recorded to do is changed nowhere but in one place, where the test now asks for more. All corrections are to the player (how a test presses things) or to the state it starts in.

| Test | Change | Why by macOS's own answers | Easier? |
|---|---|---|---|
| Colours, Substitutions, Spelling, Fonts | a segment is pressed (`performClick:`) and not chosen by `setSelectedSegment:` | `compat/asked/segments-select-any.macos`: in a momentary control `selectedSegment = 2` leaves -1 on macOS. The recorder clicked with the mouse; the old player pressed nothing | No: the control's real way is tested and the step is the same. Only Colours has such steps (2); in the others the changed line is never reached |
| the same four | `openURL:` is caught on the class of `[NSWorkspace sharedWorkspace]` | nothing of macOS: Darling's shared workspace is a subclass, so the old catch never heard it. It only watches | No |
| Colours | the sliders' last choice is removed from the defaults first | the recorded programs each started with their own settings; here a run before left its choice | No, only repeatable |
| Substitutions | smart quotes are off at the start | `panels/panel-facts.json`: "Smart Quotes" turned three things **on** in 5 of 6 programs, so they were off. The old test started with them on and left that step unjudged | **Stricter:** that step is judged now. It then passes without any repair of Darling, so its failure was the test's alone |
| Spelling | brings three small dictionaries and teaches `quartz` and `quarto` | the recorded Mac had both words learned and had English dictionaries; the program under test had none | **Partly, and to be known:** the five words of the dictionary are chosen so that the guesses can be the recorded ones. The test proves that the panel drives the checker as on macOS. It does not prove that Darling guesses like macOS. That is measured by nothing yet; compared with libhunspell only the verdict right or wrong was |

Fonts needs none of its changes: it passes as it came with `patches/02`. About has only one more `#import`.
`walks/player.m` gives the checker the recorded Mac's guesses and learned words, for the same reason: the walks measure the panels, not the dictionary.

## Left, and what is to be decided
- **Inks (CMYK), about 60 of the 200 colour steps.** macOS goes through a printing press's profile. Known: C is 0 .64 .86, M+Y .85 .14 .16, Y 1 .94 .01, all inks 0 0 0; back: FFFFFF is 0 0 0 0, A5CDFF 28 10 0 0, 0000FF 87 61 0 0, FFFCE5 2 1 10 0, C3741C 5 52 96 13, F9D98C 3 12 48 0. The 16 corners measured on a Mac would allow a small table of our own.
- **"Developer" colours:** 48 of macOS's 51 are there; the names of three are unknown (`../panels/ask/panel-places.m` asks a Mac).
- **"Web Safe Colors":** which one macOS chooses as nearest is not understood; the two segments stay longer there.
- **Fonts:** after a favourite is set or taken away, the collection button reports index 0 on macOS (9 steps). Some programs' panels have no style button, nobody knows why.
- **Automatic spelling:** macOS checks and corrects by default, Darling doesn't. It would change typing in every text view, so it is a decision and not a repair.
- **Dictionaries:** KEEPCASE, COMPOUNDRULE and some rarer rules are not understood by the engine (Hungarian 95 %).
- What Darling's spell engine finds depends on the dictionaries of the Linux beside it (`/usr/share/hunspell`).

`make_patches.py TREE` writes both folders from the tree (first commit, tag `checked`, working state) and proves that they give it back.
