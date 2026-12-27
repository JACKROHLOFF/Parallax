# Tab doesn't reach the replace field

In the find bar over a text, Tab didn't go from the search field to the replace field.

## What it changes

The two fields follow each other.

From the top of Darling's source: `patch -p1 < change.patch`. It is made for the version below; newer ones may need it adapted.

## Evidence

Darling `ade0a52cb` (27 December 2026) without other changes, x86-64.

| Test | without the change | with it |
|---|---|---|
| `appkit-find-bar-by-keyboard.m` | fails | passes |

Measured in the [fast lab](../../../docs/fast.md). To see it yourself:

```sh
python3 -m parallax fast prove research/patches/find-bar-tab/change.patch
```

### On macOS: the test passes

macOS 27.3, 5 of 5 runs on arm64 and as x86-64 under Rosetta. Tab leads from the search field to the replace field.

An earlier version of this page said that this isn't what a Mac does. **That was wrong, and the test was at fault:** it took for granted that the search field has the keys when the bar opens. On macOS 27.3 "Find and Replace" puts them into the replace field, so the test's Tab left the bar. It now starts in the search field.

Two differences from macOS remain, which this patch doesn't touch: which field has the keys at first, and that Tab in the replace field goes on to the text there, not back to the search field.

The runs are in [whole-darling/evidence](../../whole-darling/evidence).

## Not checked

The change was not tried in a Darling that was built and started. Only its own test was run here, not the rest of Darling's.

On newer versions Undo after Replace All needs [find-bar-undo](../find-bar-undo/README.md), too.

## Where it comes from

Found by a test in which a person's keys and clicks are sent through a window. What is expected is our knowledge of the Mac, not a recording. The change, the test and this page were written with AI; no person has reviewed them line by line. No Apple program was disassembled.
