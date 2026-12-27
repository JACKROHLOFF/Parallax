# Text files with a byte order mark open garbled

> **Its test fails on macOS.** Find out why before you adopt this patch: see *On macOS* below.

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

### On macOS: the test fails

macOS 27.3, the same way each time (three runs on arm64). 12 checks pass, and then the test doesn't end within 20 seconds.

The reason hasn't been looked into: the test can be wrong, or the repair. The output is in [whole-darling/evidence/macos-other-20](../../whole-darling/evidence/macos-other-20).

## Not checked

The change was not tried in a Darling that was built and started. Only its own test was run here, not the rest of Darling's.

## Where it comes from

Found by a test in which a person's keys and clicks are sent through a window. What is expected is our knowledge of the Mac, not a recording. The change, the test and this page were written with AI; no person has reviewed them line by line. No Apple program was disassembled.
