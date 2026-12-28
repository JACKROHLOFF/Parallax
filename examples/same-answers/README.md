# Does the fast lab answer like a complete Darling?

In 99 of 100 calls. 28 December 2026.

[The fast lab](../../docs/fast.md) runs Darling's Foundation and AppKit without the rest of Darling. So we asked both the same questions: the generated calls that macOS has answered, too ([`lab/compat/calls`](../../lab/compat/calls)).

| | Calls | The same answer |
|---|---|---|
| Foundation | 15,507 | **15,377 (99.2 %)** |
| AppKit | 17,655 | **17,468 (98.9 %)** |

Each side was asked twice. 56 calls whose answer changes by itself, such as the time, were left out. To count again from the recordings beside this page:

```sh
python3 examples/same-answers/count.py
```

## What differs

- **Dates, calendars and lists of countries.** The lab uses the language library of Ubuntu 24.04 (ICU 74), and Darling has a newer one of its own.
- **Fonts**, and with them the width of buttons, labels and menus.
- **File types.** The lab doesn't know most of them (`UTType`).
- **What belongs to a program's surroundings:** its bundles, the mouse, the pasteboard.
- **Reading beyond the end** of a text or an array, where chance decides.

In 11 calls the program ends on one side and not on the other.

## How it was measured

Darling `375a89756`, unmodified: compiled for the fast lab, and built completely for 32 and 64 bits, installed, and started in a container with a virtual screen. Both ran the same program over the same list of calls, in portions of the same size. That matters, because a few calls change what later ones in the same process answer. In a first try the portions weren't the same, and 205 answers of Foundation differed instead of 130.

## What it doesn't say

The calls ask single methods. Events, threads, drawing and services aren't among them, and there the lab lacks a lot. It is one version of Darling, on one computer.
