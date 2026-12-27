# Text storages and paragraph styles start with the wrong values

Text without a font didn't say which one it is drawn in, an edit beyond the end of a text ended the program, and paragraphs began left to right even in Hebrew and Arabic.

## What it changes

Text without a font is in Helvetica 12 and says so, such an edit is refused with an exception, and the writing direction is natural to begin with.

From the top of Darling's source. It touches 2 parts that are repositories of their own or belong to Darling's main one, so it can't be one pull request: `patch -p1 < change.patch`. It is made for the version below; newer ones may need it adapted.

## Evidence

Darling `ade0a52cb` (27 December 2026) without other changes, x86-64.

| Test | without the change | with it |
|---|---|---|
| `appkit-paragraph-style.m` | fails | passes |

Measured in the [fast lab](../../../docs/fast.md). To see it yourself:

```sh
python3 -m parallax fast prove research/patches/text-storage-answers/change.patch
```

## Not checked

The largest one here in what it touches: two parts of Darling, and the look of every text without a font. It should be cut into several. The test was not run on macOS, and the change was not tried alone in a Darling that was built and started. Only its own test was run here, not the rest of Darling's.

## Where it comes from

Values and behaviour come from calls that were recorded on macOS 27.3, from outside. The change, the test and this page were written with AI; no person has reviewed them line by line. No Apple program was disassembled.
