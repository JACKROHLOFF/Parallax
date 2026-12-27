---
title: A setting that is reset stays on the screen, and choosing the old value again isn't saved
area: discovery
status: new
certainty: measured
apps: 20
functions: 
counted: apps that link NSUserDefaultsController (compat/demand); reach, not proof that each resets a setting
needs: parallel/bare
duplicates:
---

## Expected
When a program takes a default away (`removeObjectForKey:`, "Restore defaults"), controls bound to `NSUserDefaultsController` go back to what they show without one. Setting nil through the controller takes the default away.

**This rests on our reading of macOS**; no Mac has run it yet (`VERIFY.md`, 12).

## Actual
The control keeps the old value. When the person then types that same value, nothing is stored, because the controller believes that it is there: the choice is lost at the next start. `NSUserDefaultsControllerProxy.m`, `userDefaultsDidChange:` only goes through the keys that still exist. `setValue:forKey:` puts nil into a dictionary, which raises (read, not run).

## Evidence
Joined tree (`parallel/tools/combined-tree.sh`, then `lanes.sh`, of `claude/lead-integration` 0a504095), compiled and run in `parallel/bare`: Darling's own AppKit in a plain process, not in Darling and not on macOS. `intent/intent.py find` found it (scene settings: 27 of 40 rows as wanted before, 100 of 100 after the repair). Found by random steps, without a detector.
Branch `claude/discovery-audit`, `lab/discovery-audit/`.

## Reproduce
The test in the patch (`appkit-defaults-controller-taken-away.m`), with and without it, in `parallel/bare` or on a Mac: every line must say `ok`.

## Affected
alt-tab, anydesk, beardie, bettertouchtool, bibdesk, brave-browser, handbrake-app, jitsi, rectangle, sequel-ace and 10 more link the class.

## Suggested repair
Branch `claude/discovery-audit`, `lab/discovery-audit/repairs-joined/03-defaults-taken-away.patch`, for the joined tree, one cause with its test inside. **Discovery holds this one**; nobody else needs to write it. Tried in bare, not yet in Darling.

## Test result
