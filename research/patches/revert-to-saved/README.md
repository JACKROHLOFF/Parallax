# Revert to Saved raises for documents of today

The command went through a method from before macOS 10.4, which raises for a document that reads with an `NSError`, as nearly all do.

## What it changes

Such a document goes through `revertToContentsOfURL:ofType:error:`, and its error is shown. The undo history is emptied.

From the top of Darling's source: `patch -p1 < change.patch`. It is made for the version below; newer ones may need it adapted.

## Evidence

Darling `ade0a52cb` (27 December 2026) without other changes, x86-64.

| Test | without the change | with it |
|---|---|---|
| `appkit-document-second-thoughts.m` | crashes | passes |

Measured in the [fast lab](../../../docs/fast.md). To see it yourself:

```sh
python3 -m parallax fast prove research/patches/revert-to-saved/change.patch
```

### On macOS

macOS 27.3: the test passes (one run, arm64).

## Not checked

The change was not tried in a Darling that was built and started. Only its own test was run here, not the rest of Darling's.

## Where it comes from

AppKit's documentation of `revertDocumentToSaved:`. That macOS empties the undo history is a guess. The change, the test and this page were written with AI; no person has reviewed them line by line. No Apple program was disassembled.
