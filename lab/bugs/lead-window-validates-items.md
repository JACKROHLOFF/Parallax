---
title: -[NSWindow validateUserInterfaceItem:] is missing, and Electron's window class calls it on super
area: lead
status: new
certainty: measured
apps: 16
functions: 296
counted: counted in macOS's border recordings; the gap itself is counted in the source, its effect is a guess
needs: AppKit without a visible window
duplicates:
---

## Expected
`NSWindow` conforms to `NSUserInterfaceValidations` (macOS's header) and answers YES or NO.

## Actual
No class from `NSWindow` up to `NSObject` has the method in the source of 25 December, 17:33 UTC. What follows is a guess: the call to `super` in `ElectronNSWindow` raises (unrecognized selector) each time a menu is validated, so commands are off. No saved log of a run shows it, and no saved run holds one of these apps.

## Evidence
- `src/external/cocotron/AppKit/NSWindow.m`: no such method
- `farm/reference/seam-*/`: `ElectronNSWindow validateUserInterfaceItem:` in 16 apps
- branch `claude/compat-research`, `lab/research/`manifest.json`, `window-validates-items`

## Reproduce
`research/tests/appkit-window-validates-interface-items.m` on branch `claude/compat-research` with `cloud/t.sh`. A window object is enough; no app needed. The test has run nowhere yet: on macOS it has to pass first to count.

## Affected
keeweb, nethlink, sleek-app, kyokan-bob, colamd, yandex-music-unofficial, sqlectron, twake, iconset, kap, nota, jasper-app, parsify, token-monitor, telegram-a, openmtp.

## Suggested repair
Add the method to `NSWindow`: NO for `performClose:`, `performMiniaturize:` and `performZoom:` where the style mask forbids it, else YES. The rules in full should be asked of macOS.

## Test result
