# Undo (NSUndoManager)

Every application with an Edit menu. macOS 27.3.1. `model.py` holds the rules as a program; they predict 991 and 985 of 1000 recorded sequences.

- A manager that groups by event opens a group by itself for the first action, posts **no** checkpoint for it, and asks the run loop **once** to close it. It stays asked when the program closes that
  group itself: an action before the run loop has run is then refused, and the run loop raises.
- A group that is closed inside another stays a unit: it is undone with its parent, in its place, and `undoNestedGroup` can undo it alone while the parent is open.
- The action name and "can be thrown away" belong to the outermost group, and go with it to the other side. Without a name both are `""`, never nil.
- Any new action ends what could be redone, **also one that is refused** because no group is open. Closing an empty group does so too; naming one doesn't.
- `levelsOfUndo` 0 is no limit. Setting it cuts what can be undone, not what can be redone.
- Undoing nothing is no error. Undoing with a group open is one, except for the group of the event.
- While an action is undone the level is 1, both names are the one of the action, and groups opened then tell only checkpoints.

Not covered: what stays of the counters after `levelsOfUndo` and `removeAllActionsWithTarget:` with a group open.

**Read "0% before" with care.** Every sequence differed from its first step, because names were nil instead of empty. How much else was wrong shows in where the sequences went on to differ.
