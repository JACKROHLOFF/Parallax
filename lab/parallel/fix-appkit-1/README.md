# fix-appkit-1: AppKit classes before NSO

Stopped on December 25, 2026, 21:30 UTC, on the owner's word, in the middle of the work. Everything here ran only in the plain Linux process of `parallel/bare`. Nothing was run in a real Darling.

## Numbers

Answers that are macOS 27.3.1's (`compat/calls`), in the 149 classes before NSO without NSDocument (its 16 modal cases wait 6 seconds each):

| State | Right of 8,787 | Wrong methods of 3,188 |
|---|---|---|
| Start | 6,104 (69.5%) | 1,041 |
| With 01 | 6,229 | |
| With 01 and 02 | 6,248 (71.1%) | 999 |
| With all five, the unfinished 04 included | 6,320 (71.9%) | 981 |

Command, in `parallel/bare` after `. ./env.sh`: `./calls.sh appkit CLASS,CLASS,...`. `tools/lane-env.sh` builds that list (`$MINE`) and has the helpers `mine`, `worse`, `tst` and `snap`; its paths are those of the machine it ran on. There is no measured number for 01, 02, 03 and 05 without 04. The whole of AppKit was 10,610 of 15,602 (68.0%) at the start and wasn't measured again.

## Patches

`git apply` in the order of the numbers, to the tree that `parallel/bare/unpack.sh` makes. All five were applied to a fresh copy of the packed files; 04 touches nothing the others touch.

| Patch | What | Checked here |
|---|---|---|
| `patches/01-font-names` | unknown font names are nil, system font names, PostScript names | whole test set, answers |
| `patches/02-exact-advances` | text widths aren't rounded | its own tests, answers; not the whole set |
| `patches/03-box-measures` | NSBox rectangles | its own tests, answers; not the whole set |
| `patches/05-cursor-pictures` | cursors have pictures, resize cursors exist | its own tests, answers; not the whole set |
| `wip/04-colour-spaces` | colours keep their space | **breaks 7 tests, don't merge** |

Whole set with 01 (`python3 tests.py`): 2,506 ran, 2,145 ok, 3 no longer pass: `coregraphics-gstate-lifetime` (known to come and go), `filemanager-directory-urls-memory` (passes alone), `system-version-platform` (fails alone too: `_CFCopySystemVersionPlatformDictionary` is NULL; not looked into, no font code in it).

Whole set with 01 to 04: stopped after 1,391 of about 2,800 programs. Of those, 1,123 are in `bare/ok.txt` and 7 of them fail: `appkit-cached-display-layers`, `appkit-menu-colours`, `appkit-menu-dark`, `appkit-menu-font`, `appkit-menu-look`, `appkit-table-row-view-selection-emphasis`, `appkit-table-selection-colour`. Every one is a wrong colour, so it is laid to 04; that it isn't 02 or 03 was not proved by a run without 04.

## 04, what is wrong with it

`colorUsingColorSpace:` now converts by the profiles. Other places still put sRGB or device numbers under the name of a calibrated colour, and those now come out shifted: sRGB red reads as 1.00 0.15 0.00, menu grey 55 as 71. The seven answers it lost are the same thing: `-[NSBitmapImageRep colorAtX:y:]` (3) and `-[NSGradient interpolatedColorAtLocation:]` (4).

Next step: make the makers of such colours name the true space (NSBitmapImageRep, NSGradient, what NSColor's catalog and the menu and table drawing convert through), run the seven tests, then `calls.sh` for those classes, then the whole set. `colorUsingColorSpaceName:` between device and calibrated still copies numbers. CMYK was left to `fix-panels`, which should know of this patch.

## Found, not begun

No code exists for these. In order of worth:

1. **Values that are never nil on macOS and are nil here** (a Swift program traps on them): NSDatePicker(Cell) `textColor` (control text) and `backgroundColor` (white), NSMatrix `backgroundColor` and `cellBackgroundColor`, NSImage `backgroundColor` (clear) and `symbolConfiguration`, `-[NSApplication applicationIconImage]` without a bundle icon (`_windowApplicationIconImage` counts on nil from it).
2. **NSFormCell:** `initTextCell:` makes no title cell, so a form made in code has no titles at all. macOS: title is the text, `titleWidth` is the title cell's width until one is set.
3. **NSBrowser:** `setPath:` does nothing; `path`, `pathToColumn:`, `pathSeparator`, `isLoaded`, `loadedCellAtRow:column:`, `selectAll:`, `selectionIndexPath` and about 20 more are absent.
4. **NSMenu:** `highlightedItem`, `-[NSMenuItem isHighlighted]`, `isTornOff`, `isAttached` absent. A separator that gets a title stays a separator. Wrong indexes raise NSInternalInconsistencyException, `performActionForItemAtIndex:` ignores them, `insertItem:nil` is ignored. Sizes for today: rows 24 points in the default font, separators 11 and counted at the end too, empty width 16.
5. `-[NSApplication replyToApplicationShouldTerminate:]` ends the program when nobody asked it to quit; macOS ignores it then.
6. NSMatrix: a row added to a matrix without columns makes a column too; `selectText:`, `sortUsingSelector:` absent; the start class is NSActionCell.
7. CAEmitterCell, CASpringAnimation, CAScrollLayer and the touch bar items: many absent methods, none begun.

NSEvent raises for questions to the wrong kind of event (about 60 answers). Do that last: programs that get a 0 today would stop.

**An idea worth more than one patch:** many of the remaining differences are only widths, because Inter stands in for San Francisco ("1" is 5.29 wide here, 5.95 there). A program on the Mac that prints the advance of each character of the system font at each size would give a table of measured numbers to lay text out with. It hasn't been written, and how many answers it would mend hasn't been counted.

`tools/recorded.py 'REGEX'` prints macOS's answer beside ours for each matching method. Ages given as 11.0 are guesses, marked GUESS in the source.
