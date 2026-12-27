# The Objective-C runtime can't handle tagged pointers

> **Its test fails on macOS.** Find out why before you adopt this patch: see *On macOS* below.

On x86-64 the mark of a tagged pointer is its lowest bit. The compiler takes for granted that `this` is aligned, so it dropped every question for that bit in the runtime's C++ part, and `retain`, `release`, weak references and `object_getClass` read such a pointer as an address. Nobody noticed, because no class of Darling made one.

## What it changes

The question is asked in a way that the compiler can't drop, and dates are tagged pointers, as nearly every date is on macOS.

From the top of Darling's source. It touches 2 parts that are repositories of their own or belong to Darling's main one, so it can't be one pull request: `patch -p1 < change.patch`. It is made for the version below; newer ones may need it adapted.

## Evidence

Darling `ade0a52cb` (27 December 2026) without other changes, x86-64.

| Test | without the change | with it |
|---|---|---|
| `dates-in-pointers.m` | crashes | passes |

Measured in the [fast lab](../../../docs/fast.md). To see it yourself:

```sh
python3 -m parallax fast prove research/patches/tagged-dates/change.patch
```

### On macOS: the test fails

macOS 27.3, the same way each time (two runs on arm64, two as x86-64 under Rosetta). The test first needs `#import <objc/runtime.h>` to build. Then two checks fail: a date with the time -0.0 comes back as another number, on macOS itself. All others pass.

The reason hasn't been looked into: the test can be wrong, or the repair. The output is in [whole-darling/evidence/macos-other-20](../../whole-darling/evidence/macos-other-20).

## Not checked

It changes the heart of the runtime and what every date is, in two parts of Darling. The first half could go alone. arm64 wasn't tried. A Java program that died in 3 of 3 runs didn't in 2 of 2 with it, which is little evidence. The change was not tried in a Darling that was built and started. Only its own test was run here, not the rest of Darling's.

## Where it comes from

That dates are tagged was seen on macOS 27.3; the layout of the bits is that in LLDB's open source. The change, the test and this page were written with AI; no person has reviewed them line by line. No Apple program was disassembled.
