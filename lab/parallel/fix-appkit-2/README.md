# fix-appkit-2: the second half of AppKit

Repairs of answers that Darling's AppKit gives otherwise than macOS 27.3.1, in the classes from NSObjectController to NSWorkspace, NSText*, NSTable*, NSToolbar*, NSView, NSWindow and NSTouchBar*.
One cause per patch. All of it is only proved here: in Darling's own code in a plain Linux process (`bare`), not in a real Darling.

Apply in order to the packed tree with `git apply`:

    for p in patches/*.patch; do git -C "$TREE" apply "$PWD/$p"; done

The numbers:

    python3 recording.py mac.tsv                    # macOS's answers, with the slip in them put right (below)
    cd ../bare; MACOS=/full/path/of/mac.tsv TOP=0 ./calls.sh appkit

| Patch | What macOS does | Answers repaired |
| --- | --- | --- |
| 01 segments-out-of-range | a segment that is not there answers nothing instead of raising | 116 |
| 02 scroller-widths | 17 and 13 points for a program built with SDK 26, 15 and 11 before; line border of 2 | 58 |
| 03 text-storage | what a text storage and a paragraph style start with | 63 |
| 04 text-view-links-and-start | links are drawn blue and underlined; Helvetica 12, sizes, ranges | 32 |
| 05 tree-controller-actions | add, insert, add child, insert child and remove work | 31 |
| 06 values-made-in-code | steppers, sliders, switches, stack and split views made in code | 133 |

## A slip in the recording

Calls 16908 to 16998 (NSWindow) stand one line too early in the recorded answers of macOS. 49 answers that Darling gives rightly counted as wrong.
`recording.py` puts them in their place in a copy; the recording itself is not changed.

## State when the work was stopped (Dec 25, 21:30 UTC)

Checked:

- Patches 01 to 06 apply in order to the packed tree and give exactly the tree they were tested in.
- Whole `tests.py` with 01 to 06: 2,150 of 2,801 programs ok, 1 no longer passes: `corefoundation/tests/system-version-platform.c` (version dictionary is NULL). No patch here touches CoreFoundation; why it fails was not looked into.
- Each patch was asked for its own classes only; the table's numbers come from those runs, and none lost an answer.

Not checked:

- A full `calls.sh appkit` with all six patches. The start was 10,611 of 15,602 answers (10,660 with the corrected recording); the sum of the table is 433, so about 11,093 is expected, not measured.
- Anything in a real Darling.

Unfinished: `wip/07-view-geometry.UNCHECKED.patch` (NSView). Never compiled. `wip/tools` holds the scripts of this lane as they were, with paths of its own machine in `env.sh`.

Exact next step: apply 01 to 06, then the wip patch, compile AppKit, run `calls.sh appkit NSView,NSWindow,NSScreen`, the new test and the tests `view`, `layout`, `scroll`, `clip` and `print`; then make it patch 07.

## What was found and not repaired

The number is how many of the 219 surveyed apps send a selector of that name, to any class.

- NSToolbarItem (120 to 160): an action, image, title or border changes the item's sizes; the palette label follows the label; the tag starts at -1. NSToolbar starts with display mode 1 and size mode 1.
- NSPasteboardItem (24 to 137): a type name without a dot is refused with NO. NSPasteboard `clearContents` counts from 0.
- NSText and NSTextView (up to 162): minimum and maximum sizes follow the frame; not editable or not selectable turns off the checking types and the completion range; `defaultParagraphStyle` is nil.
- NSTextField (up to 162): not editable is also not selectable; bezeled draws its background; wrapping labels get a size (0 x 0 now); `borderShape` and `importsGraphics` are missing.
- NSTableColumn (78 to 117): the title starts as "Field", and `sizeToFit` measures it. NSTableView: `style` 0, faint grid lines, inserting or removing rows that are not there raises, `rowViewAtRow:` answers nil.
- NSPathControl (32 to 162): editable from the start; the placeholder strings are missing.
- NSPopUpButton (up to 123): the selected tag is -1 without a selection. Its index exceptions depend on NSMenu, which is fix-appkit-1's.
- NSMatrix (84): white background. NSResponder `menu` raises NSGenericException.
- An NSSliderCell made without a slider starts with a maximum of 0.
- The slider, colour picker and sharing items of the Touch Bar and the scrubber's views are empty classes that log "Stub called". 44 apps link NSSliderTouchBarItem, mostly Electron.
- UTType is better than its number: 33 of its wrong answers are only the missing type database in `bare`.

Differences that are not faults: display density 2 on the recorded Mac, text alignment 1 and 2 swapped on Apple silicon, NSStatusItem recorded from a bare init, scroller preference.
Left as decisions: the new look's knob rectangles, TextKit 2 behind NSTextView (`textLayoutManager`), overlay scroller widths for SDK 26.
