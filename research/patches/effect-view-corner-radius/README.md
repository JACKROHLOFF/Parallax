# Applications made with Tauri end before their first window

The Rust package `window-vibrancy` sends `setCornerRadius:` to an `NSVisualEffectView`, which didn't have it.

## What it changes

The view takes the radius and leaves its corners free.

From the top of Darling's source: `patch -p1 < change.patch`. It is made for the version below; newer ones may need it adapted.

## Evidence

Darling `ade0a52cb` (27 December 2026) without other changes, x86-64.

| Test | without the change | with it |
|---|---|---|
| `appkit-effect-view-corner-radius.m` | crashes | passes |

Measured in the [fast lab](../../../docs/fast.md). To see it yourself:

```sh
python3 -m parallax fast prove research/patches/effect-view-corner-radius/change.patch
```

### On macOS: the test passes

macOS 27.3, 5 of 5 runs on arm64 and as x86-64 under Rosetta: the view takes a radius, gives it back and isn't opaque. Before, the test also asked what `drawRect:` leaves in a bitmap. On macOS that is nothing, since the view is drawn elsewhere, so it is no longer asked.

One difference remains: on macOS the view is never opaque, in Darling it is until it gets a radius.

The runs are in [whole-darling/evidence](../../whole-darling/evidence).

## Not checked

The change was not tried in a Darling that was built and started. Only its own test was run here, not the rest of Darling's.

## Where it comes from

The public source of `window-vibrancy`. **The method isn't in Apple's public headers**, so its exact meaning is a guess; Darling's maintainers may see that differently. With it two such applications opened a window. The change, the test and this page were written with AI; no person has reviewed them line by line. No Apple program was disassembled.
