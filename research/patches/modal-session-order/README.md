# Ending a modal session below the top raises

`-endModalSession:` raised when the session wasn't the last one begun. Qt lets no exception through its event loop, so a Qt program ended there.

## What it changes

That session ends and those above it go on.

From the top of Darling's source: `patch -p1 < change.patch`. It is made for the version below; newer ones may need it adapted.

## Evidence

Darling `ade0a52cb` (27 December 2026) without other changes, x86-64.

| Test | without the change | with it |
|---|---|---|
| `appkit-modal-session-order.m` | fails | passes |

Measured in the [fast lab](../../../docs/fast.md). To see it yourself:

```sh
python3 -m parallax fast prove research/patches/modal-session-order/change.patch
```

### On macOS

macOS 27.3: the test passes (one run, arm64).

## Not checked

That macOS ends only the named one is a guess. The change was not tried in a Darling that was built and started. Only its own test was run here, not the rest of Darling's.

## Where it comes from

Found with a Qt program. None of 556 applications whose messages were recorded on macOS 27.3 has this exception. The change, the test and this page were written with AI; no person has reviewed them line by line. No Apple program was disassembled.
