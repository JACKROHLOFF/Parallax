# Aligning a rectangle ignores pixels and wrong options

> **Its test fails on macOS.** Find out why before you adopt this patch: see *On macOS* below.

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

### On macOS: the test fails

macOS 27.3, the same way each time (three runs on arm64, two as x86-64 under Rosetta). One check fails (line 17): aligning a rectangle outward gives another one than the test expects. The test expects whole points; a display with two pixels to a point may explain it, which wasn't looked at.

The reason hasn't been looked into: the test can be wrong, or the repair. The output is in [whole-darling/evidence/macos-other-20](../../whole-darling/evidence/macos-other-20).

## Not checked

It was written on top of another draft for alignment (`lab/parallel/finish/patches/14-*`), which isn't here. Look at whether it is complete without that. The change was not tried in a Darling that was built and started. Only its own test was run here, not the rest of Darling's.

## Where it comes from

Values and behaviour come from calls that were recorded on macOS 27.3, from outside. The change, the test and this page were written with AI; no person has reviewed them line by line. No Apple program was disassembled.
