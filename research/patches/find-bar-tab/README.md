# Tab doesn't reach the replace field

> **Its test fails on macOS.** Find out why before you adopt this patch: see *On macOS* below.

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

### On macOS: the test fails

macOS 27.3, the same way each time (three runs on arm64). Three checks fail. After Tab, what is typed goes into the text and not into the replace field, and no button for all is found. **So the central claim of this patch, that Tab leads to the replace field, isn't what this Mac does.** Whether a setting for the keyboard plays a part wasn't looked at. (The test had one more check then, which passed.)

The reason hasn't been looked into: the test can be wrong, or the repair. The output is in [whole-darling/evidence/macos-other-20](../../whole-darling/evidence/macos-other-20).

## Not checked

The change was not tried in a Darling that was built and started. Only its own test was run here, not the rest of Darling's.

On newer versions Undo after Replace All needs [find-bar-undo](../find-bar-undo/README.md), too.

## Where it comes from

Found by a test in which a person's keys and clicks are sent through a window. What is expected is our knowledge of the Mac, not a recording. The change, the test and this page were written with AI; no person has reviewed them line by line. No Apple program was disassembled.
