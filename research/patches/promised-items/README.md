# A web address says it has a promised file

A URL that isn't a file's has no promised item. `checkPromisedItemIsReachableAndReturnError:` and `promisedItemResourceValuesForKeys:` answered otherwise.

## What it changes

The first says NO with Cocoa's error 262, the second leaves out keys without a value instead of failing as a whole.

From the top of Darling's source: `patch -p1 < change.patch`. It is made for the version below; newer ones may need it adapted.

## Evidence

Darling `ade0a52cb` (27 December 2026) without other changes, x86-64.

| Test | without the change | with it |
|---|---|---|
| `nsurl-promised-items.m` | fails | passes |

Measured in the [fast lab](../../../docs/fast.md). To see it yourself:

```sh
python3 -m parallax fast prove research/patches/promised-items/change.patch
```

### On macOS

macOS 27.3: the test passes (one run, arm64).

## Not checked

The change was not tried in a Darling that was built and started. Only its own test was run here, not the rest of Darling's.

## Where it comes from

Values and behaviour come from calls that were recorded on macOS 27.3, from outside. The change, the test and this page were written with AI; no person has reviewed them line by line. No Apple program was disassembled.
