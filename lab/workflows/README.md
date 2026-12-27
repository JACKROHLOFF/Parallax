# Whole user workflows, and a check of the repairs

`tests/` does what a person does (keys and mouse go through the program's event queue, menu items are validated first) and judges what the person has in the end. `review/` is the check of the runtime repairs. `repairs/` holds trial repairs that settle a question; they are proposals, nothing is integrated. `results/` says what was run where.

Run one test: `clang -o t NAME.m -framework Cocoa && ./t` on macOS or in Darling, or `parallel/bare/run.sh $PWD/NAME.m` of `claude/darling-parallel` on plain Linux (flag `-I` for this folder). **No test of this folder has run on macOS yet**, so what macOS answers comes from its documentation or from observations that Darling's own source records.

## The repairs

Nineteen patches (00 to 14 are in the build of 25 December, 2b173867; 15 to 18 are not) for the joined source (`parallel/tools/combined-tree.sh`, then `lanes.sh`, with `lead/patches/01`), from its root, in their order: `git apply 01-...patch`. One cause each, with its test as `src/external/cocotron/tests/appkit-*.m`. 04 needs 01, 07, 09 and 13 need 02; the others stand alone.

| Patch | What a person gets back |
| --- | --- |
| **00-document-knows-its-changes** | a changed document asks or saves when it is closed; broken only in the joined source |
| 01-field-after-return | type on after Return in a field |
| 02-text-undo | Undo doesn't empty an opened text; a program's announced changes can be undone; a composed word is undone whole |
| 03-document-window-file | the window knows its file |
| 04-dialog-keys | Return and Escape press OK and Cancel while typing in a field |
| 05-list-keys-after-edit | the arrows work after an entry was edited; Escape gives an edit up |
| 06-rich-text-keeps-formatting | saved and copied rich text keeps alignment, indents, spacing, tabs, links, strikethrough, raised and lowered text |
| 07-undo-says-what-it-takes-back | "Undo Typing" |
| 08-title-with-mnemonic | commands whose title changes show the new one |
| 09-font-menu-follows-undo | Bold works right after an Undo |
| 10-revert-to-saved | "Revert to Saved" goes back to the saved file and doesn't raise |
| 11-text-view-follows-its-text | TextEdit prints the words, not an empty page followed by a crash |
| 12-find-bar-tab | Tab goes from Find to Replace |
| 13-typing-after-forgetting | typing can be undone after an app has cleared its undo steps |
| 14-writing-direction-undone | a changed writing direction can be undone |
| 15-text-files-of-each-kind | UTF-16 files and rich texts with pictures open as they are; what can't be read is refused |
| 16-rtf-keeps-the-document | title, author, paper, margins, view and hyphenation survive a save |
| 17-utf16-with-its-mark | UTF-16 and UTF-32 data can be read back |
| 18-typing-at-the-start-of-a-line | a letter typed first in a line looks like that line (**GUESS**) |

**04 is in doubt**: on macOS, Return in a form of discovery's model didn't press OK (`bugs/VERIFY.md` 12). `CONSOLIDATION.md` has where everything stands.

**The gate** (`parallel/eval/gate`, light test, base c129f4d6bebc: `lead-integration` 0a504095 with all lanes and `lead/01`): 00 passes alone; 00 to 03 together; all fifteen together. Results in `results/gate/`. On the way it caught two faults of ours: password fields lost their text (11) and pasting into them raised (02). One earlier run of all fifteen was refused for `-[NSView canDraw]`, which also changes between the gate's own three base runs. **Light mode only:** the full mode hasn't been run to its end, and nothing here has run in a full Darling (`bugs/VERIFY.md`, 13 and 14).

## A whole app

`tools/textedit.sh tests/textedit-day.m`, `tests/textedit-rich.m` and `tests/textedit-more.m` run Darling's own TextEdit (Apple's sample, with its nibs) in `parallel/bare` and work in it by menus, keys and mouse. With the repairs all three pass, in the joined source too; without them they fail. `tools/types_db.py` gives `bare` the registry of file types that a service fills in Darling; without it every file has no type there and no document app gets far.

`tools/every_command.sh OUT` presses every command of TextEdit's menu bar once, each in a process of its own, says what a person would see change, and takes it back with Undo. `tests/edit-commands-undone.m` does the same with the 113 commands of a text view, by asking the class for them.
