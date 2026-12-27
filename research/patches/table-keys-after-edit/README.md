# After editing a cell a table takes no more keys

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

## Not checked

The test was not run on macOS, and the change was not tried alone in a Darling that was built and started. Only its own test was run here, not the rest of Darling's.

## Where it comes from

Found by a test in which a person's keys and clicks are sent through a window. What is expected is our knowledge of the Mac, not a recording. The change, the test and this page were written with AI; no person has reviewed them line by line. No Apple program was disassembled.
