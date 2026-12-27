#!/usr/bin/env python3
"""make_patches.py CLEAN EDITED: writes patches/ from two AppKit folders, one patch for each cause, in the order in which they go on. The build list (CMakeLists.txt) grows with each patch."""
import difflib, re, sys
from pathlib import Path

clean, edited = map(Path, sys.argv[1:3]); out = Path(__file__).resolve().parent / "patches"; AT = "src/external/cocotron/AppKit/"
GROUPS = [
    ("0001-panel-builder", "One builder makes the views of macOS's own panels from a generated table", ["NSSystemPanelParts.h", "NSSystemPanelParts.m", "NSSystemPanelParts.inc"], ["NSSystemPanelParts.m"], []),
    ("0002-spelling-and-substitutions", "Spelling and Substitutions panels as on macOS, and the spell checker behind them", ["NSSpellingPanel.h", "NSSpellingPanel.m", "NSSpellChecker.m", "NSTextView.subproj/NSTextViewCommands.m"], ["NSSpellingPanel.m"], ["NSSpellingViewController.m"]),
    ("0003-colour-panel", "Colour panel with its five pickers, palettes that are kept, opacity and swatches", ["NSColorPickers.h", "NSColorPickers.m", "NSColorPanel.m", "NSColorList.m", "NSColorPicker.subproj/NSColorPicker.m"], ["NSColorPickers.m"], [f"NSColorPicker.subproj/{n}.m" for n in ("NSColorPickerWheelView", "NSBrowserCellColorList", "NSColorPickerWheel", "NSColorPickerSliders", "NSColorPickerColorList")]),
    ("0004-about-panel", "Standard About panel with macOS's words, order and size", ["NSSystemInfoPanel/NSSystemInfoPanel.h", "NSSystemInfoPanel/NSSystemInfoPanel.m"], [], []),
    ("0005-font-panel", "Fonts panel with collections, typefaces, favourites and the Typography panel, no longer from a nib", ["NSFontPanel.m", "NSFontManager.m", "include/AppKit/NSFontPanel.h"], [], []),
    ("0006-show-and-hide-in-the-menu", "\"Show Fonts\", \"Show Colors\" and \"Show Spelling and Grammar\" read \"Hide\" while the panel is open, and close it", ["NSApplication.m", "NSMenu.subproj/NSMenu.m", "NSTextView.subproj/NSTextView.m"], [], []),
]


def one(name, a, b):
    if a == b: return ""
    d = list(difflib.unified_diff(a.splitlines(True), b.splitlines(True), "a/" + AT + name if a else "/dev/null", "b/" + AT + name))
    d = [x if x.endswith("\n") else x + "\n\\ No newline at end of file\n" for x in d]
    return f"diff --git a/{AT}{name} b/{AT}{name}\n" + ("new file mode 100644\n" if not a else "") + "".join(d)


out.mkdir(exist_ok=True); lines = (clean / "CMakeLists.txt").read_text(); last = (edited / "CMakeLists.txt").read_text(); seen = {"CMakeLists.txt"}
for file, title, names, plus, minus in GROUPS:
    was = lines
    for m in minus: lines = lines.replace(f"\t{m}\n", "", 1)
    for p in plus:  # where the edited list has it: after the line that stands before it there and is here already
        order = last.splitlines(); i = order.index("\t" + p); before = next(x for x in reversed(order[:i]) if x + "\n" in lines and x.strip()); lines = lines.replace(before + "\n", before + "\n\t" + p + "\n", 1)
    text = "".join(one(n, (clean / n).read_text() if (clean / n).exists() else "", (edited / n).read_text()) for n in names) + one("CMakeLists.txt", was, lines)
    (out / f"{file}.patch").write_text(f"{title}\n\n{text}"); seen |= set(names)
    print(f"{file}: {len(names)} files, +{len(re.findall('^[+](?![+][+])', text, re.M))} -{len(re.findall('^-(?!--)', text, re.M))}")
if lines != last: sys.exit("the build list doesn't come out as edited")
if left := {str(p.relative_to(edited)) for p in edited.rglob("*") if p.is_file()} - seen: sys.exit(f"in no patch: {left}")
