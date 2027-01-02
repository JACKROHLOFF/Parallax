# Editing text (NSTextView, NSTextStorage, NSLayoutManager, the pasteboard)

There is no `model.py` yet: the repair follows these rules, each taken from macOS's answers and checked by the recorded sequences as a whole.

- **The edit moves the selection, whoever makes it.** For a range [p, p+o) replaced by n characters: a selection before p stays; one from p+o on moves along; one that the edit touched becomes an
  insertion point at p+n. An insertion point at p counts as behind. The delegate is told once, also when the range stays the same, unless the selection lies before the edit. (All of 4,896 single edits and
  800 pairs.) No command places the insertion point itself, and undo doesn't either.
- What takes the place of the selection has the typing attributes. What is put elsewhere continues the text around it. Typed text always has a paragraph style.
- A plain view has one set of attributes. In a rich one the typing attributes come from the character before the insertion point, at the start of a paragraph from the one behind it. Typing doesn't change them.
- Plain characters put into the storage are an edit of characters only. Attributes are a second kind, written where they have to differ.
- New text over several styles takes the style of the first replaced character.
- Steps are named: Typing, Cut, Paste, Set Font, Underline, Center, Align Left, Align Right, Justify. Cutting without a selection makes a step too, and copying without one empties the pasteboard.
- An edit beyond the text raises. In Darling it wrote beyond the memory of the text.

Open: fonts without an italic, `selectParagraph:` in an empty text, attributes after the last character is deleted, undo after the text was changed without it (macOS raises).
Six of 700 recorded sequences don't go the same way every time in Darling. The cause isn't known.
