# Views that answer accessibility the old way aren't heard

A view that only has the accessibility methods from before macOS 10.10, as Qt's does, had nothing in it for a screen reader or a test tool that asks with today's methods.

## What it changes

`-accessibilityChildren` asks such a view's own `-accessibilityAttributeValue:`.

From the top of Darling's source: `patch -p1 < change.patch`. It is made for the version below; newer ones may need it adapted.

## Evidence

Darling `ade0a52cb` (27 December 2026) without other changes, x86-64.

| Test | without the change | with it |
|---|---|---|
| `appkit-accessibility-old-answers.m` | fails | passes |

Measured in the [fast lab](../../../docs/fast.md). To see it yourself:

```sh
python3 -m parallax fast prove research/patches/old-accessibility-answers/change.patch
```

### On macOS

macOS 27.3: the test passes (one run, arm64).

## Not checked

The guard against asking in circles belongs to one view, not to one thread. The change was not tried in a Darling that was built and started. Only its own test was run here, not the rest of Darling's.

## Where it comes from

Recordings of Qt programs on macOS 27.3 show their elements. The cases that end in `super` are our reading of the documentation. The change, the test and this page were written with AI; no person has reviewed them line by line. No Apple program was disassembled.
