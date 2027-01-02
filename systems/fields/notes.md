# Text fields, the field editor, the focus and the search field

One window has one editor for all its fields. `model.py` isn't written yet.

- However editing ends, the order is the same: the delegate is asked if something was changed; the field takes the text; the delegate is told **while the editor is still there**, with the movement
  (Return 16, Tab 17, Backtab 18, 0 when the focus goes elsewhere); the editor goes; the action is sent, always after Return and after the rest if the cell says so; then the focus moves on.
- At the moment the delegate is told, the focus is the window after Return and Tab, and still the editor when the focus goes elsewhere. Applications decide by that whether to save.
- After Return the field is edited again with all its text selected. Tab without another view to go to does the same.
- `selectText:` and focusing a field end what is being edited, in this field or another. In Darling another field took the editor away, and **the text of the first was lost**.
- `makeFirstResponder:` answers whether the former responder gave way. When the new one refuses, or is in another window, the window gets the focus and the answer is YES. A plain view gets the focus though it
  doesn't accept it.
- A field that is no longer editable isn't selectable either, unless it was made so.
- The search field sends its action while the user types, 0.5, 0.4, 0.3 and then 0.2 seconds after the last key, by length. At once with `sendsSearchStringImmediately`, and when it is emptied, before the delegate
  hears of the change. With `sendsWholeSearchString` only on Return. Escape empties it and stays. In Darling it never sent anything.

Open: the key loop over fields that can't be edited.
