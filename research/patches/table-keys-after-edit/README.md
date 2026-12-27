# After editing a cell a table takes no more keys

> **Its test fails on macOS.** Find out why before you adopt this patch: see *On macOS* below.

After a cell was changed, Delete and the arrows did nothing, and Escape didn't give up an edit.

## What it changes

The table has the keys again when the editing ends by a key, and Escape restores the cell.

From the top of Darling's source: `patch -p1 < change.patch`. It is made for the version below; newer ones may need it adapted.

## Evidence

Darling `ade0a52cb` (27 December 2026) without other changes, x86-64.

| Test | without the change | with it |
|---|---|---|
| `appkit-list-sort-edit-remove.m` | fails | passes |

Measured in the [fast lab](../../../docs/fast.md). To see it yourself:

```sh
python3 -m parallax fast prove research/patches/table-keys-after-edit/change.patch
```

### On macOS: the test fails

macOS 27.3, the same way each time (three runs on arm64). Two of 16 checks fail: a second click on the header doesn't turn the order round, and Escape doesn't end the editing in the way that the test looks for. That the list has the keys again after Return passes.

The reason hasn't been looked into: the test can be wrong, or the repair. The output is in [whole-darling/evidence/macos-other-20](../../whole-darling/evidence/macos-other-20).

## Not checked

The change was not tried in a Darling that was built and started. Only its own test was run here, not the rest of Darling's.

## Where it comes from

Found by a test in which a person's keys and clicks are sent through a window. What is expected is our knowledge of the Mac, not a recording. The change, the test and this page were written with AI; no person has reviewed them line by line. No Apple program was disassembled.
