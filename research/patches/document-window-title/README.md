# A document window made in code has no title

A window from a nib got its document's name. One that was made in code was there before its controller got the document, and kept its old title.

## What it changes

`-[NSWindowController setDocument:]` brings the title up to date.

From the top of Darling's source: `patch -p1 < change.patch`. It is made for the version below; newer ones may need it adapted.

## Evidence

Darling `ade0a52cb` (27 December 2026) without other changes, x86-64.

| Test | without the change | with it |
|---|---|---|
| `appkit-document-window-in-code-title.m` | fails | passes |

Measured in the [fast lab](../../../docs/fast.md). To see it yourself:

```sh
python3 -m parallax fast prove research/patches/document-window-title/change.patch
```

### On macOS

macOS 27.3: the test passes (one run, arm64).

## Not checked

The change was not tried in a Darling that was built and started. Only its own test was run here, not the rest of Darling's.

## Where it comes from

A guess from the documentation of `synchronizeWindowTitleWithDocumentName`. The change, the test and this page were written with AI; no person has reviewed them line by line. No Apple program was disassembled.
