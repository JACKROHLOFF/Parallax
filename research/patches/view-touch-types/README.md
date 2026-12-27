# Two ways to allow touches disagree

`setAcceptsTouchEvents:` is the older way of allowing the touches of a trackpad, and `allowedTouchTypes` didn't know about it. A focus ring type that doesn't exist was kept.

## What it changes

Both say the same, and an unknown focus ring type is ignored.

From the top of Darling's source: `patch -p1 < change.patch`. It is made for the version below; newer ones may need it adapted.

## Evidence

Darling `ade0a52cb` (27 December 2026) without other changes, x86-64.

| Test | without the change | with it |
|---|---|---|
| `appkit-view-touch-types.m` | fails | passes |

Measured in the [fast lab](../../../docs/fast.md). To see it yourself:

```sh
python3 -m parallax fast prove research/patches/view-touch-types/change.patch
```

### On macOS

macOS 27.3: the test passes (one run, arm64).

## Not checked

Touches of a real trackpad weren't tried. The patch holds two concerns; Darling will want them apart. The change was not tried in a Darling that was built and started. Only its own test was run here, not the rest of Darling's.

## Where it comes from

Values and behaviour come from calls that were recorded on macOS 27.3, from outside. The change, the test and this page were written with AI; no person has reviewed them line by line. No Apple program was disassembled.
