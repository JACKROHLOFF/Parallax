# A bitmap context counts too few bits

> **No longer needed.** Darling repaired this itself in darling-cocotron `68097b429` ("Onyx2D: bitmap contexts with 16-bit integer components"), which reached Darling's main repository on the morning of 27 December 2026. The page stays as a record.

`CGBitmapContextGetBitsPerPixel` said 24 for three components of 8 bits and a skipped one (`kCGImageAlphaNoneSkipFirst`, `...SkipLast`). The pixels have 32 bits.

## What it changes

The skipped component is counted.

In `src/external/cocotron` of Darling's source: `patch -p1 < change.patch`. It is made for the version below; newer ones may need it adapted.

## Evidence

Darling `ade0a52cb` (27 December 2026) without other changes, x86-64.

| Test | without the change | with it |
|---|---|---|
| `cgbitmapcontext-bits-per-pixel.m` | fails | passes |

Measured in the [fast lab](../../../docs/fast.md). To see it yourself:

```sh
python3 -m parallax fast prove research/patches/bits-per-pixel/change.patch
```

### On macOS

macOS 27.3 (26C62): the test passes, one run on arm64 and one as x86-64 under Rosetta.

## Not checked

In a Darling that was built and started, 213 related tests ended the same way with and without this change (together with four others): 197 pass and 16 fail in both.

## Where it comes from

"Pixel formats supported for bitmap graphics contexts" in Apple's "Quartz 2D Programming Guide". Found with an application that got no pixels because the number didn't fit its format. The change, the test and this page were written with AI; no person has reviewed them line by line. No Apple program was disassembled.
