# NSDocument goes on with a freed document

`-init` may return another object than the one it was sent to. Three initializers of NSDocument ignored that, went on with the old one, which can be freed by then, and returned it. When reading failed they called `-dealloc` directly, which also destroys a document that somebody else still holds.

## What it changes

The three go on with what `-init` returned, and give up a document that can't be read with `-release`.

In `src/external/cocotron` of Darling's source: `patch -p1 < change.patch`. It is made for the version below; newer ones may need it adapted.

## Evidence

Darling `ade0a52cb` (27 December 2026) without other changes, x86-64.

| Test | without the change | with it |
|---|---|---|
| `appkit-document-init-other-object.m` | crashes | passes |

Measured in the [fast lab](../../../docs/fast.md). To see it yourself:

```sh
python3 -m parallax fast prove research/patches/document-init/change.patch
```

## Not checked

The test was not run on macOS. In a Darling that was built and started, 213 related tests ended the same way with and without this change (together with four others): 197 pass and 16 fail in both.

## Where it comes from

"Object Initialization" in Apple's "Concepts in Objective-C Programming". Found with an application whose document was freed this way. The change, the test and this page were written with AI; no person has reviewed them line by line. No Apple program was disassembled.
