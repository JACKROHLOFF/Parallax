# accessibility on macOS

Neither test has run: this Mac hasn't given the permission to control other programs, which is the owner's decision. An app may ask about itself without it, so most guesses are answered in `../../compat/asked/accessibility-of-ones-own.macos` (27.3.1, 26C91).

- **Subroles of windows.** NSWindow with a title bar: AXStandardWindow, whatever its buttons or level, also with the title bar alone (ours says AXDialog). NSWindow without one: AXUnknown, but AXDialog if it is resizable. NSPanel with a title bar: AXDialog, also with all four buttons. Utility and HUD panels: AXFloatingWindow. Non-activating panel: AXSystemDialog. Panel without a title bar: AXUnknown.
- **Errors**, on a window of one's own: an attribute that doesn't exist or that a window lacks −25205; a parameterized one −25213; setting one that doesn't exist −25205, the place to a string −25200, the role 0; an action it lacks −25206, one that doesn't exist −25205; count or values of an attribute that isn't a list, and children from 1000 on, −25201; no name −25201.
- **A process that has ended, one without a user interface, and launchd: −25204 (CannotComplete), at once.** Without the permission this may hide another error for foreign processes.
- **Actions named by the elements**: window AXRaise; button, check box, radio button AXPress; pop-up button AXShowMenu AXPress; text field, combo box, search field AXShowMenu AXConfirm; slider and stepper AXIncrement AXDecrement; scroll area AXScroll{Left,Right,Up,Down}ByPage; label, picture, progress, segmented control none.
