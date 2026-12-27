# Replacing with an unreadable pattern raises

`-replaceOccurrencesOfString:withString:options:range:` with `NSRegularExpressionSearch` and a pattern that isn't a regular expression tried to put nil into its cache and raised an exception about that. Its key was leaked in every call.

## What it changes

Nothing is replaced and 0 is returned. The key is released.

In `src/external/foundation` of Darling's source: `patch -p1 < change.patch`. It is made for the version below; newer ones may need it adapted.

## Evidence

Darling `ade0a52cb` (27 December 2026) without other changes, x86-64.

| Test | without the change | with it |
|---|---|---|
| `nsstring-replace-invalid-pattern.m` | fails | passes |

Measured in the [fast lab](../../../docs/fast.md). To see it yourself:

```sh
python3 -m parallax fast prove research/patches/unreadable-pattern/change.patch
```

### Again, in a whole Darling

Darling `375a89756` with darling-foundation `a544423e6`, built and started, x86_64: without the change the test fails 5 of 5 times, with it alone it passes 5 of 5, and with all eight patches of that run, too. [Eight patches in a Darling that was built and started](../../whole-darling/README.md) has the recordings and the scripts.

### On macOS

macOS 27.3: the test passes 5 of 5 times, on arm64 and as x86-64 under Rosetta.

## Not checked

Apple's documentation doesn't say what happens with such a pattern; macOS 27.3 behaves as this patch does. The code marks that as a `QUIRK:`, as Darling's rules ask. In a Darling that was built and started, 213 related tests ended the same way with and without this change (together with four others): 197 pass and 16 fail in both.

## Where it comes from

swift-corelibs-foundation (Apache 2.0) returns 0 there. No code was copied. The change, the test and this page were written with AI; no person has reviewed them line by line. No Apple program was disassembled.
