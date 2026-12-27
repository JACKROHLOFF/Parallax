---
title: CAMetalDisplayLink never calls its delegate, so apps built with GPUI may show nothing
area: lead
status: new
certainty: measured
apps: 2
functions: 33
counted: counted in macOS's border recordings; the gap itself is read in the source, its effect is a guess
needs: windows, Metal
duplicates:
---

## Expected
After `addToRunLoop:forMode:` the link calls `metalDisplayLink:needsUpdate:` for each frame, and the update holds a drawable.

## Actual
In `factory/objc/written` (QuartzCore) `addToRunLoop:forMode:` and `invalidate` only log "Stub called", and `-[CAMetalDisplayLinkUpdate drawable]` returns nothing. No other source has the class. Nothing in Darling's source calls `metalDisplayLink:needsUpdate:`.
What follows is a guess: an app that draws only when the link calls shows an empty window.

## Evidence
- `factory/objc/written/QuartzCore.tar.xz`: `src/CAMetalDisplayLink.m`, `src/CAMetalDisplayLinkUpdate.m`
- `farm/reference/seam-unseen-10/athas.txt.xz`, `seam-unseen-7/ghostex.txt.xz`: both make a link with a delegate of `gpui_apple::display_link` and ask for its drawable

## Reproduce
`tests/metal-display-link-calls.m` beside this file (new; not run anywhere yet, on macOS it has to pass first). Needs Metal and a window. Then athas or ghostex: does the window show anything?

## Affected
athas and ghostex on macOS. 39 of the surveyed apps name the class in their program (`compat/demand/needs-2026-12-24.tar.xz`), most of them on Chromium or Electron; whether they use it is unknown. Because the class is there, an app that looks for it finds it and then waits for calls that never come: worse than if it were missing.

## Suggested repair
Until it works, take the class out of the generated framework, so that apps fall back to `CADisplayLink`. Then build it on `CADisplayLink`, which Darling has: at each tick take `[layer nextDrawable]`, hand it over in the update, honour `paused`.

## Test result
