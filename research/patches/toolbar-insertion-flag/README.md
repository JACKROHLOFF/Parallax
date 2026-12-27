# A toolbar tells its delegate the wrong thing

A toolbar asks its delegate for items and says whether each will be inserted. It said NO, "only for the palette", for all of them, and applications then take another path.

## What it changes

It says YES when the toolbar is filled.

From the top of Darling's source: `patch -p1 < change.patch`. It is made for the version below; newer ones may need it adapted.

## Evidence

Darling `ade0a52cb` (27 December 2026) without other changes, x86-64.

| Test | without the change | with it |
|---|---|---|
| `appkit-toolbar-will-be-inserted.m` | fails | passes |

Measured in the [fast lab](../../../docs/fast.md). To see it yourself:

```sh
python3 -m parallax fast prove research/patches/toolbar-insertion-flag/change.patch
```

### On macOS

macOS 27.3: the test passes (one run, arm64).

## Not checked

The change was not tried in a Darling that was built and started. Only its own test was run here, not the rest of Darling's.

## Where it comes from

YES in every such call of 37 applications that were recorded on macOS 27.3. The change, the test and this page were written with AI; no person has reviewed them line by line. No Apple program was disassembled.
