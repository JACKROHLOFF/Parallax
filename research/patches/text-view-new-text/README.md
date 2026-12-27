# A text view keeps showing a text that is gone

When a layout manager is given to another text storage, its text views kept the old one, which may be freed next. Printing in the way of Apple's TextEdit sample does that, and the program crashes.

## What it changes

The text views follow the layout manager to its new text, and let go of one that was taken away.

From the top of Darling's source. It touches 2 parts that are repositories of their own or belong to Darling's main one, so it can't be one pull request: `patch -p1 < change.patch`. It is made for the version below; newer ones may need it adapted.

## Evidence

Darling `ade0a52cb` (27 December 2026) without other changes, x86-64.

| Test | without the change | with it |
|---|---|---|
| `appkit-print-with-another-text.m` | crashes | passes |

Measured in the [fast lab](../../../docs/fast.md). To see it yourself:

```sh
python3 -m parallax fast prove research/patches/text-view-new-text/change.patch
```

## Not checked

**Whether it stops TextEdit from crashing at its Print panel wasn't tried.** It crashes there on today's Darling, and this is the likely cause. The change reaches into two parts of Darling, and it is a guess whether macOS retains the text for a program that doesn't. After such a print the text can stay in memory too long. The test was not run on macOS, and the change was not tried alone in a Darling that was built and started. Only its own test was run here, not the rest of Darling's.

## Where it comes from

Apple's published TextEdit sample. The change, the test and this page were written with AI; no person has reviewed them line by line. No Apple program was disassembled.
