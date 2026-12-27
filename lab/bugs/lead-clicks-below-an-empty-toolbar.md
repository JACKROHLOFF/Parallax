---
title: A toolbar without items swallows the clicks on what lies below it
area: lead
status: new
certainty: measured
apps: 1
functions: 24
counted: run before-1; other apps with content below the toolbar aren't counted
needs: nothing
duplicates:
---

## Expected
In a window whose content reaches below its toolbar (`NSWindowStyleMaskFullSizeContentView`), a control of the content is pressed through the toolbar's empty places. macOS 27.3, MiaoYan's settings: the three buttons that choose a page lie there and work.

## Actual
The click lands in `NSToolbarView`. General, Editor and Fonts can't be chosen; 24 functions behind them are lost.

## Evidence
`farm/results/before-1.tar.xz`, miaoyan: "under it lies NSToolbarView" on all three buttons. Test below fails before the repair and passes after it, in `parallel/bare`.

## Reproduce
MiaoYan, Settings, click "Editor". Test: `tests/appkit-toolbar-lets-clicks-through.m`, in the patch.

## Affected
Apps that draw their own bar into the title bar and keep an empty toolbar for its height.

## Suggested repair
`patches/lead-clicks-below-an-empty-toolbar.patch`: `NSToolbarView hitTest:` gives way when it would be the target itself and a control of the content lies there. Bare content isn't pressed: there the toolbar still moves the window. That last part is our choice, not compared with macOS.

## Test result
