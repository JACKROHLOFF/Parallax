# Text files with a byte order mark open garbled

UTF-16 and UTF-32 files were read as Latin-1, and a file that couldn't be read gave an empty text without an error, which an application may then save over the file.

## What it changes

A byte order mark decides, a rich text with pictures is read from its folder, and what can't be read is refused with an error.

From the top of Darling's source: `patch -p1 < change.patch`. It is made for the version below; newer ones may need it adapted.

## Evidence

Darling `ade0a52cb` (27 December 2026) without other changes, x86-64.

| Test | without the change | with it |
|---|---|---|
| `appkit-text-files-of-each-kind.m` | fails | passes |

Measured in the [fast lab](../../../docs/fast.md). To see it yourself:

```sh
python3 -m parallax fast prove research/patches/text-file-kinds/change.patch
```

### On macOS: the test passes

macOS 27.3, 5 of 5 runs on arm64 and as x86-64 under Rosetta. Before, it never ended: its web archive had no address, and macOS waits for ever for such a one. Now it has one.

The runs are in [whole-darling/evidence](../../whole-darling/evidence).

## Not checked

The change was not tried in a Darling that was built and started. Only its own test was run here, not the rest of Darling's.

## Where it comes from

Found by a test in which a person's keys and clicks are sent through a window. What is expected is our knowledge of the Mac, not a recording. The change, the test and this page were written with AI; no person has reviewed them line by line. No Apple program was disassembled.
