# A text view keeps showing a text that is gone

When a layout manager is given to another text storage, its text views kept the old one, which may be freed next. Printing in the way of Apple's TextEdit sample does that, and the program crashes.

## What it changes

The text views follow the layout manager to its new text, and let go of one that was taken away.

From the top of Darling's source. It touches 2 parts that are repositories of their own or belong to Darling's main one, so it can't be one pull request: `patch -p1 < change.patch`. It is made for the version below; newer ones may need it adapted.

## Evidence

Darling `ade0a52cb` (27 December 2026) without other changes, x86-64.

| Test | without the change | with it |
|---|---|---|
| `appkit-print-with-another-text.m` | fails | passes |

Measured in the [fast lab](../../../docs/fast.md). To see it yourself:

```sh
python3 -m parallax fast prove research/patches/text-view-new-text/change.patch
```

### On macOS: the test passes

macOS 27.3, 5 of 5 runs on arm64 and as x86-64 under Rosetta. Before, it crashed, and the test was at fault: it released the view's first text itself, as Apple's old sample does. On macOS 27.3 that is once too often. Without it macOS does what the patch is for: the view shows the new text, and the first one goes once.

**One difference remains, on purpose.** With this patch Darling doesn't free the view's first text, and macOS 27.3 does. Apple's old sample frees it itself, so a Darling that did it, too, would crash with programs made from that sample. A program that doesn't free it leaks one text each time. A maintainer may decide otherwise.

macOS also answers what the patch had to guess: it does hold on to the text that is put in, after the view is gone, also for a program that doesn't retain it.

The runs are in [whole-darling/evidence](../../whole-darling/evidence).

## Not checked

**Whether it stops TextEdit from crashing at its Print panel wasn't tried.** It crashes there on today's Darling, and this is the likely cause. The change reaches into two parts of Darling. After such a print the text can stay in memory too long. The change was not tried in a Darling that was built and started. Only its own test was run here, not the rest of Darling's.

## Where it comes from

Apple's published TextEdit sample. The change, the test and this page were written with AI; no person has reviewed them line by line. No Apple program was disassembled.
