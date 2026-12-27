---
title: A window that must keep its proportions, or that decides its own size, can be pulled to any shape
area: ui
status: new
certainty: measured
apps: 96
functions:
counted: upper bound, by selectors: surveyed apps that implement windowWillResize:toSize: (58) or send the setters for aspect ratio (68) or size steps (71)
needs: windows
duplicates:
---

## Expected
`windowWillResize:toSize:` is asked for each size and its answer holds; a window with `contentAspectRatio` keeps it; `resizeIncrements` are steps in points (NSWindow documentation).

## Actual
`NSWindow.m`: `platformWindow:frameSizeWillChange:` (line 6704), the one place that knows all three rules, is called only from AppKit's own loop (2247), which isn't used when the window system resizes. The backends have neither the ratio nor the steps. And `setAspectRatio:`, `setContentAspectRatio:` and `setResizeIncrements:` write one shared field, `_resizeIncrements` (2606 to 2739): steps of 10 by 20 are taken for a ratio of 1 to 2. The X11 backend sets no PAspect or PResizeInc. Read in source.

## Evidence
 Source: the merged tree of `claude/clever-clarke-vs4j2n` at 66300ecc (`research/forecast/get_tree.sh` of `claude/compat-research` makes it), paths below `src/external/cocotron/AppKit/`. Counted in `compat/demand/needs-2026-12-24.tar.xz`. Nothing was run in Darling by this agent.

## Reproduce
Drag the corner of a video player's window. Test: branch `claude/ui-research-vs4j2n`, `lab/ui-research/tests/appkit-window-live-resize-by-hand.m` (last two checks), needs a drag. The shared field alone: `appkit-window-size-rules-kept-apart.m` there, no windows needed.

## Affected
Players and mirrors of a screen show black bars or a stretched picture; windows that snap to rows of text stop between them.

## Suggested repair
Keep ratio, content ratio and steps apart. In the Wayland backend pass a configured size with `resizing` set through `platformWindow:frameSizeWillChange:` before it is taken (xdg-shell allows a floating window to be smaller than the configured size, a tiled one has to obey). On X11 set PAspect and PResizeInc in the size hints.

## Test result
