---
title: Apps are never told that the keyboard layout changed
area: discovery
status: new
certainty: measured
apps: 73
functions: 
counted: apps that asked macOS for it while they were recorded; that they suffer from its absence is a hypothesis
needs: windows
duplicates:
---

## Expected
NSTextInputContext posts KeyboardSelectionDidChange, Carbon sends kTISNotifySelectedKeyboardInputSourceChanged.

## Actual
Both are only defined; the second in `frameworks/Carbon/HIToolbox/src/constants.c`: Darling's newest saved source (get_tree.sh of `claude/compat-research`, laid from base commit 7515f45f), read and not run. `com.apple.KeyboardUIModeDidChange` stands nowhere.

Asking doesn't help either: `-[NSTextInputContext selectedKeyboardInputSource]` returns `com.apple.keylayout.US` whatever the layout is (`external/cocotron/AppKit/NSTextInput.m` 195). 18 more recordings asked it (chipmunk, cpu-info, drivecraft, expo-orbit and others); their Mac answered with its own layout, `com.apple.keylayout.ABC`.

## Evidence
Branch `claude/discovery-audit`, folder `lab/discovery-audit`: `out/waits.json`, made by `waits.py`; for the fixed answer `out/fixed_answers.json`, made by `fixed_answers.py`. Recordings: `farm/reference/seam-*` without the blind lists, 446 recordings.

## Reproduce
A program that watches the three while the layout is switched on the desktop.

## Affected
athas, avogadro, bettershot, calyx, captain, cemu, chapar, clementine, colamd, cutter, dash-dash, electron-fiddle and 61 more. Shortcuts drawn or read by the old layout after a switch (hypothesis).

## Suggested repair
The Wayland backend hears of the new keymap already (wl_keyboard.keymap): post both there.

## Test result
