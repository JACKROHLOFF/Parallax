---
title: The Settings command is missing or off, so no settings can be changed
area: lead
status: new
certainty: measured
apps: 161
functions: 2852
counted: counted in macOS's explorer recordings; seen failing here in eight apps
needs: windows, Swift, apps
duplicates:
---

## Expected
App menu > Settings opens the settings window.

## Actual
The menu item isn't there (`menuAction:`, SwiftUI's own, and the app's own actions), or is there and off (drawbot). Probably several causes: vimr and vamiga lack other commands too.

## Evidence
- `farm/results/functions-un-1b-arm.txt`: alienator88-sentinel, bettermouse, caskhub, vimr: 35 functions; drawbot off
- `farm/results/functions-un-2-arm.txt`: ishare, neon-vision-editor, miaoyan: 45 functions
- `farm/results/functions-fun-2.txt`: caskhub: 12 functions; miaoyan's opens by then
- counts: branch `claude/compat-research`, `lab/research/`manifest.json`, `windows-behind-commands`

## Reproduce
`research/families/families.py only settings 20 > only.json`, then `ONLY=only.json farm/farm.py run TAG PARTS caskhub ishare neon-vision-editor vimr bettermouse`. Needs windows, Swift and the apps.

## Affected
alienator88-sentinel, bettermouse, caskhub, vimr, ishare, neon-vision-editor, drawbot; miaoyan in one run.

## Suggested repair
Start with the SwiftUI apps: compare the app menu's items with macOS's recording right after the launch.

## Test result
