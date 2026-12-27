# What macOS does where the tests of screen-capture fail

macOS 27.3 (26C62), Apple silicon, with the permission to record the screen. Full answers in `../../compat/asked/`: `screencapturekit-strings.macos`, `window-pictures-in-order.macos`, `display-stream-details.macos`.

- **ScreenCaptureKit's keys are other strings**: `SCStreamUpdateFrameStatus`, `…DisplayTime`, `…DisplayResolution` (scale factor), `…ContentScale`, `…ContentRect`, `…BoundingRect`, `…ScreenRect`, `…DirtyRect` (dirty rects, without s), `…PresenterOverlayContentRect`, all beginning with `SCStreamUpdateFrame`. The domain is `com.apple.ScreenCaptureKit.SCStreamErrorDomain`. An error made by hand has no text of its own.
- A new `SCStreamConfiguration`: 1920 × 1080, interval 1/60, pixel format 420v, queue depth 8, 48000 Hz, 2 channels, cursor shown, scalesToFit NO, preservesAspectRatio YES, stream name "", colour space, matrix and background nil, rectangles zero, ignoreShadowsSingleWindow YES.
- **cg-display-stream-contract, line 60: the test is wrong.** Without a queue a stream is made. NULL comes back without a handler, for width or height 0, 100000 × 100000, format RGBA or 0, and display 12345. Display 0, l10r, 420v and 420f are fine.
- **Line 81: `IOSurfaceGetUseCount` is 0 in the handler**; leave the check out. Starting or stopping twice answers 0; the handler is told of the stop once, without surface or update; NULL answers 1001.
- **coregraphics-window-list-image, "both, the front one in front": our order is the wrong way round.** The array goes from front to back: its first window is on top, whatever the order on the screen. Three windows of one place, seven orders, always the first one's colour.
- screencapturekit_declined: content comes here because the permission is given, so the declined case can't be seen on this Mac.

## Seen in Darling in the lab (not on macOS)

- **coregraphics-window-list-image fails under Wayland with the new capture code** (this test passed or was skipped before): `CGWindowListCreateImage` of a window gives the desktop's colour. The window is drawn and on the screen, but the compositor placed it in the middle, while `CGWindowListCreateImage` cuts the piece out of the screen where the program believes the window to be (100, 120). For the program's own windows, take the window's own buffer; where only the screen is to be had and the place isn't known, give no picture rather than a wrong one.
- `screencapture-every-way.m`, line 157: the block's first argument has to be a `CMSampleBufferRef`, otherwise it doesn't build with Xcode 27.
