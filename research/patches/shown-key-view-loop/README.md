# A shown window doesn't link its fields for Tab

`autorecalculatesKeyViewLoop` makes a window work out itself in which order Tab goes through its fields. If the fields were there before it was turned on, and the window is shown without becoming the key window (`orderFront:`), Darling never links them: `nextKeyView` stays nil. macOS links them when the window is shown. Darling's own test `appkit-window-set-key-view-loop-needs-recalc.m` fails for this reason.

## What it changes

One condition in `-[NSWindow _willOrderOnScreen:]`: a window that recalculates its loop automatically and has none yet schedules the recalculation that is already there.

From the top of Darling's source: `patch -p1 < change.patch`. It is made for the version below; newer ones may need it adapted.

## Evidence

Darling `7dad90bb` (27 December 2026) without other changes, x86-64, in the [fast lab](../../../docs/fast.md):

| Test | without the change | with it |
|---|---|---|
| `appkit-window-shown-key-view-loop.m` (new, in the patch) | fails | passes |
| `appkit-window-set-key-view-loop-needs-recalc.m` (Darling's own) | fails 3 of 3 | passes 3 of 3 |

```sh
python3 -m parallax fast prove research/patches/shown-key-view-loop/change.patch
```

All of Darling's other tests that run in the lab, and the recorded answers of macOS: nothing lost.

**In a Darling that was built and started** (`375a89756`), together with a second repair in Foundation: Darling's own test fails 5 of 5 without and passes 5 of 5 with them. Of 445 tests around windows, keys and bundles, none got worse. [The recordings](../../../examples/exam/README.md#in-a-whole-darling).

### On macOS

macOS 27.3: the new test passes 5 of 5, on arm64 and as x86-64 under Rosetta.

## Not checked

**macOS does more than this patch**, measured with [a small program](../../../examples/exam/macos-key-view-loop.m) on macOS 27.3:

| Window, shown with `orderFront:` | macOS | Darling with this patch |
|---|---|---|
| automatic, no order yet | links the fields | the same |
| not automatic, no order yet | links the fields, too | leaves them unlinked |
| automatic, order set by hand before it is shown, whole or in part | replaces it | keeps it |

The right-hand column was measured with the same program in the fast lab. No application is known that this helps, and nobody pressed Tab in one.

## Where it comes from

A language model (Claude Opus 5.6) wrote the change by itself, in [an exam](../../../examples/exam/README.md) without Darling's history or a network, from Darling's failing test. The new test, the comparison with macOS and this page were written with AI afterwards. No person has reviewed them line by line. No Apple program was disassembled.
