# After Return a text field takes no more keys

A person who types in a field, presses Return and types on lost the second text.

## What it changes

After Return the text of the field is selected and the next keys go into it, unless the action moved on.

From the top of Darling's source: `patch -p1 < change.patch`. It is made for the version below; newer ones may need it adapted.

## Evidence

Darling `ade0a52cb` (27 December 2026) without other changes, x86-64.

| Test | without the change | with it |
|---|---|---|
| `appkit-field-type-return-type.m` | fails | passes |

Measured in the [fast lab](../../../docs/fast.md). To see it yourself:

```sh
python3 -m parallax fast prove research/patches/field-after-return/change.patch
```

### On macOS

macOS 27.3: the test passes (one run, arm64).

## Not checked

The change was not tried in a Darling that was built and started. Only its own test was run here, not the rest of Darling's.

## Where it comes from

Found by a test in which a person's keys and clicks are sent through a window. What is expected is our knowledge of the Mac, not a recording. The change, the test and this page were written with AI; no person has reviewed them line by line. No Apple program was disassembled.
