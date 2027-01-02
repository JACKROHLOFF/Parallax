# Moving the insertion point and extending the selection

- A selection begins at one end and is extended at the other. One that a program sets begins at its start, whatever was selected before. (Darling kept an old beginning.)
- Steps by character move the extending end, also past the beginning.
- Jumps by word, line, paragraph or document that pass the beginning **keep** what was selected: the selection then begins at its other end.
- The end of a line is before its line break. Moving up in the first line goes to the start, down in the last one to the end.

Open: words in addresses (`a.b/c`), emoji, a position between the two characters of a Windows line break, and macOS's odd answers at a line break that ends the text, where about 30 of
6000 sequences were right before by accident and aren't now.
