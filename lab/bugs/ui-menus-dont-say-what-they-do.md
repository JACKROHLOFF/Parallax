---
title: Undo never says what it takes back, some commands keep an old title, and Bold does nothing right after an Undo
area: ui
status: new
certainty: measured
apps: 106
functions:
counted: upper bound, by imports: surveyed apps that link NSTextView; setTitleWithMnemonic: is sent by 2 (bettertouchtool, praat)
needs: nothing
duplicates:
---

## Expected
"Undo Typing", "Redo Paste": AppKit puts the action's name behind the word (NSUndoManager documentation, `undoMenuItemTitle`). A title given with a mnemonic is the title. The Bold command follows the font of the selected text.

## Actual
Three small causes. 1. Nothing in AppKit asks for the action's name, and typing has none. 2. `NSMenuItem.m`, `setTitleWithMnemonic:` (line 539) stores the text and leaves the title as it was. 3. `NSUndoTextOperation.m` brings fonts back without telling the font manager: the menu still offers "Unbold" for text that is regular again, so Command-B does nothing until the selection moves.

## Evidence
- Run on 2026-12-25 with Darling's own compiled code on plain Linux (`parallel/bare` of `claude/darling-parallel`; upstream 92d42acb50 with the 162 patches and merged.tar.xz), **not yet in a full Darling and not on macOS**.
- The three tests fail and pass with patches 07, 08 and 09 of `repairs/`; 150 of Darling's own tests on menus, fonts, undo and text views were compared, none got worse.
- Seen first in Darling's TextEdit: Bold, Undo, Bold leaves the word regular; "Make Rich Text" stays for a rich text, where it makes it plain.
- Counted in `compat/demand/needs-2026-12-24.tar.xz` (what 219 surveyed apps link and send).

## Reproduce
In TextEdit: select a word, Command-B, Command-Z, Command-B. Tests: branch `claude/workflows-and-review`, `lab/workflows/tests/undo-says-what-it-takes-back.m`, `title-with-mnemonic.m`, `bold-after-undo.m`.

## Affected
Text editors; every Edit menu.

## Suggested repair
branch `claude/workflows-and-review`, `lab/workflows/repairs/07-undo-says-what-it-takes-back.patch`, `08-title-with-mnemonic.patch`, `09-font-menu-follows-undo.patch`. Trials, not integrated. The app's own word is kept, so a translated menu stays translated.

## Test result
