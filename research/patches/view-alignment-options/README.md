# Aligning a rectangle ignores pixels and wrong options

`-[NSView backingAlignedRect:options:]` didn't work in pixels of the display, and took options that leave an edge of the rectangle open.

## What it changes

It works in pixels, and such options raise `NSInvalidArgumentException`. NSWindow and NSScreen share the check.

From the top of Darling's source: `patch -p1 < change.patch`. It is made for the version below; newer ones may need it adapted.

## Evidence

Darling `ade0a52cb` (27 December 2026) without other changes, x86-64.

| Test | without the change | with it |
|---|---|---|
| `appkit-view-alignment-options.m` | fails | passes |

Measured in the [fast lab](../../../docs/fast.md). To see it yourself:

```sh
python3 -m parallax fast prove research/patches/view-alignment-options/change.patch
```

### On macOS: the test passes

macOS 27.3, 5 of 5 runs on arm64 and as x86-64 under Rosetta. Before, it expected whole points, but most Macs have two pixels to a point, and there half a point is a whole pixel. That it works in pixels is just what the patch is about. The test now asks how many there are.

The runs are in [whole-darling/evidence](../../whole-darling/evidence).

## Not checked

It was written on top of another draft for alignment (`lab/parallel/finish/patches/14-*`), which isn't here. Look at whether it is complete without that. The change was not tried in a Darling that was built and started. Only its own test was run here, not the rest of Darling's.

## Where it comes from

Values and behaviour come from calls that were recorded on macOS 27.3, from outside. The change, the test and this page were written with AI; no person has reviewed them line by line. No Apple program was disassembled.
