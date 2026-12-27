# UNFINISHED: picker focus after Go to Folder

The candidate does one thing in `NSWindow._detachSheetContextAnimateAndOrderOut`. When the closing sheet held the key window, the app is still active, and no other window took the key, it asks the visible, eligible sheet parent to become key. This is a shared sheet path. The present evidence comes from the private lab runtime and does not establish that native AppKit makes the same handoff at the same point.

The exact input sequence is in [replay-picker.sh](replay-picker.sh). It expects the already-staged private GitUp fixture and before/after overlays, and runs through the sandbox. It proves screenshots were captured. Interpret their visible state and the test output to judge focus.

| Private A/B | Control | Candidate |
| --- | --- | --- |
| AppKit SHA-256 | `1c5b5d632e73a59d2880ac5837e8ba81db644b71e3874b0448a46e08c867e392` | `9b6479e76f95c917fb657e481fc77a385c0b14c4e2b14d3f22a925780ed7ce9e` |
| GitUp run | `last-mile-gitup-picker-control-1798241001` | `last-mile-gitup-picker-fixed-1798241034` |
| Picker before Go to Folder and while its sheet was open | Same pixels in both runs | Same pixels in both runs |
| After Escape | Welcome covers the picker | The picker matches the unobstructed frame from before the sheet |
| After Return | [Welcome covers the folder names](../evidence/gitup-picker-after-go-control.png) | [Both folder names remain visible](../evidence/gitup-picker-after-go-candidate.png) |
| Click Alpha and press Open | [The click left the image unchanged](../evidence/gitup-picker-row-click-control.png). Open reported an error on the parent `last-mile-repos`. | [The click highlighted Alpha](../evidence/gitup-picker-row-click-fixed.png). Open reached the independent document error for `last-mile-alpha`. |
| Component foreground accept and cancel | Both failed. Main window received the keys. | Both passed. Modeless sheet parent received the keys. |
| Component background dismissal | The other window kept the keys. | The other window kept the keys. |
| Existing component programs | Key/main window, file-picker navigation, print-panel sheets passed. | Same three passed. |

No native or X11 run was made with the candidate. The private runtime is x86-64 Sway/Wayland, joined `473592e1` with the pop-up patch and without the factory framework overlay. GitUp is the pinned 1.6.0 bundle. Keep the patch outside `parallel/passed.txt`. When the lead asks for verification, first reproduce the issue on the frozen build. Then compare the candidate with all of the same runtime and factory inputs, and verify native Go to Folder and background-sheet behavior.
