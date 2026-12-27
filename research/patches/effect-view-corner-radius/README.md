# Applications made with Tauri end before their first window

> **Its test fails on macOS.** Find out why before you adopt this patch: see *On macOS* below.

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

### On macOS: the test fails

macOS 27.3, the same way each time (three runs on arm64, two as x86-64 under Rosetta). Four checks fail: the view isn't opaque there as the test expects, and its corners and middle don't have the expected opacity when the view is drawn into a bitmap. That a view takes the radius isn't contradicted by this.

The reason hasn't been looked into: the test can be wrong, or the repair. The output is in [whole-darling/evidence/macos-other-20](../../whole-darling/evidence/macos-other-20).

## Not checked

The change was not tried in a Darling that was built and started. Only its own test was run here, not the rest of Darling's.

## Where it comes from

The public source of `window-vibrancy`. **The method isn't in Apple's public headers**, so its exact meaning is a guess; Darling's maintainers may see that differently. With it two such applications opened a window. The change, the test and this page were written with AI; no person has reviewed them line by line. No Apple program was disassembled.
