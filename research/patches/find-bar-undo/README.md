# Undo doesn't bring back what Replace All changed

> **No longer needed.** Darling repaired this itself in darling-cocotron [`8861570db`](https://github.com/darlinghq/darling-cocotron/commit/8861570db) on 27 December 2026. With that version this patch does harm: its test passes without it and fails with it. The page stays as a record.

On 27 December 2026 Darling learned that a text view records no undo for changes that the application makes (darling-cocotron `4f43d7d`), as on macOS. The find bar replaces text with the method that is meant for applications, so since then neither Replace nor Replace All in the find bar can be undone.

## What it changes

To a text view the find bar's replacing is the person's own edit, and goes through the method that typing uses. Other clients of `NSTextFinder` get the public method as before.

From the top of Darling's source: `patch -p1 < change.patch`. It is made for the version below; newer ones may need it adapted.

## Evidence

Darling `ade0a52cb` (27 December 2026) with `4f43d7d` added and nothing else, x86-64.

| Test | without the change | with it |
|---|---|---|
| `appkit-find-bar-replace-undo.m` | fails | passes |

On `ade0a52cb` itself, before that commit, the test passes without the change. Measured in the [fast lab](../../../docs/fast.md). To see it yourself, with a Darling from after that commit:

```sh
python3 -m parallax fast prove research/patches/find-bar-undo/change.patch
```

### On macOS

macOS 27.3 (26C62): the test passes 3 of 3 times on arm64 and 3 of 3 as x86-64 under Rosetta. So Undo and Redo after Replace All do there what the test expects. The test replaces what is in the Mac's shared Find field.

## Not checked

The change was not tried in a Darling that was built and started. The older find panel, and replacing in text with several fonts, weren't looked at.

## Where it comes from

Found when the check of this folder on the newest Darling ran on that day's Darling: the test of another patch, [find-bar-tab](../find-bar-tab/README.md), failed at its Undo. That check now lives here. What is expected was our knowledge of the Mac at first, and was confirmed there. The change, the test and this page were written with AI; no person has reviewed them line by line. No Apple program was disassembled.
