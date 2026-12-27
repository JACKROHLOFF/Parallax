---
title: An app's own commands never reach its Dock menu
area: lead
status: new
certainty: measured
apps: 43
functions: 
counted: apps in which macOS made the call, counted in the border recordings
needs: windows
duplicates:
---

## Expected
Right click on the app in the Dock shows what `applicationDockMenu:` returns.

## Actual
`applicationDockMenu:` stands in Darling's header only; no source calls it.

## Evidence
- `farm/reference/seam-*/`: macOS called it in 43 recorded apps
- `src/external/cocotron/AppKit/include/AppKit/NSApplication.h`

## Reproduce
Read the source, or: a delegate that logs the call, then a right click on the app in the panel. Which panel of the Linux desktop would show the menu isn't settled.

## Affected
markedit, tablepro, vimr, textmate, vcmi, prismlauncher, twake, kap and 35 more. People lose shortcuts such as New Window; the apps work without them.

## Suggested repair
Ask for the menu and offer it to the desktop's panel, or in the menu of the window's icon. Low in order.

## Test result
