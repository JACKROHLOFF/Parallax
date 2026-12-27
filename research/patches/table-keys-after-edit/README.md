# After editing a cell a table takes no more keys

After a cell was changed, Delete and the arrows did nothing.

## What it changes

The table has the keys again when the editing ends by Return or Tab.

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

### On macOS: one check still fails

macOS 27.3. That the list has the keys again after Return is what a Mac does. The rest was looked at in two ways:

- **Escape was wrong and is gone from this patch.** It gave the edit up and restored the cell. On macOS a table with cells asks its delegate about `cancelOperation:` and `cancel:`, and if that does nothing, the editing goes on.
- **The second click on a header** turns the order round on macOS when it is handed straight to the header (4 of 4 clicks in each of 3 runs), as the test expects. Sent through the window, as the test does it, it didn't. Why is open. The patch has nothing to do with it.

The test without Escape hasn't run on a Mac yet: it needs a window in front. Because of the header it will probably still fail there.

The runs are in [whole-darling/evidence](../../whole-darling/evidence).

## Not checked

The change was not tried in a Darling that was built and started. Only its own test was run here, not the rest of Darling's.

## Where it comes from

Found by a test in which a person's keys and clicks are sent through a window. What is expected is our knowledge of the Mac, not a recording. The change, the test and this page were written with AI; no person has reviewed them line by line. No Apple program was disassembled.
