#!/usr/bin/env python3
"""upstream_cost.py OLD OURS NEW [--lay FOLDER]: what it costs to move the integrated source (OURS) from the upstream that it stands on (OLD) to a newer one (NEW). All three are folders without .git.
Only files that both sides changed since OLD can clash; git merge-file tries each. Writes upstream-cost.tsv: clashes, our changed lines, theirs, kind, piece of architecture.json, file.
kind: merges | same (both sides did the same) | words (the clashing places differ only in comments and spaces) | clash. --lay: the merged files, clashes marked."""
import collections, os, re, subprocess, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
PIECES = [("helpers-and-events", r"libkqueue|process/(fork|posix_spawn|waitid|exec)|NSThread\.m|darlingserver/src/process|NSTask|NSOperation"),
          ("threads-and-memory", r"libpthread|objc4|memory\.c|mman|NSException|NSFileHandle|NSJSONSerialization|signal/"),
          ("scenes-and-commands", r"external/swift|OpenSwiftUI|NSMenu|NSApplication|NSStatusItem"),
          ("window-content-by-choice", r"NSToolbar|NSTabView|NSSegment|NSOutline|NSTableView|NSPopover"),
          ("documents", r"NSDocument|NSSavePanel|NSFileCoordinator|NSFileManager|NSRichText|CoreData"),
          ("system-panels", r"NSColorPanel|NSFontPanel|PrintPanel|NSSpell"),
          ("keyboard-and-text-input", r"KeyBinding|NSText|NSEvent|UIFoundation|NSSearchField"),
          ("windows-by-hand", r"NSWindow|NSView|NSScroll|X11|Wayland"), ("text-shaping", r"CoreText|Font"),
          ("sound-and-pictures", r"CoreAudio|AVF|ImageIO|CoreImage|CoreMedia|Speech|Vision"), ("system-answers", r"xnu|darlingserver"), ("drawing", r"metal|QuartzCore|Onyx2D|CoreGraphics")]
def lines(p):
    try: return p.read_bytes()
    except OSError: return None
bare = lambda t: re.sub(rb"\s+", b"", re.sub(rb"/\*.*?\*/|//[^\n]*", b"", t, flags=re.S))
def changed(a, b): return sum(x[:1] in b"+-" and x[:3] not in (b"+++", b"---") for x in subprocess.run(["diff", "-u", a, b], capture_output=True).stdout.splitlines())
def files(root):
    out = set()
    for d, dirs, names in os.walk(root):
        dirs[:] = [x for x in dirs if x != ".git" and not os.path.islink(os.path.join(d, x))]
        out |= {os.path.relpath(os.path.join(d, n), root) for n in names if not os.path.islink(os.path.join(d, n))}
    return out
def main(old, ours, new, *rest):
    lay = Path(rest[1]) if rest and rest[0] == "--lay" else None
    old, ours, new = map(Path, (old, ours, new)); rows, only = [], collections.Counter()
    for f in sorted(files(new) | files(old) | files(ours)):
        o, m, t = lines(old / f), lines(ours / f), lines(new / f)
        if o == t: only["ours" if m != o else "neither"] += 1; continue
        if m == o: only["theirs"] += 1; continue
        if m == t: only["same"] += 1; continue
        piece = next((p for p, r in PIECES if re.search(r, f)), "other")
        if None in (o, m, t):
            kind = "clash" if m is not None and t is not None or m is None or t is None else "merges"; rows.append((1, 0, 0, "added twice" if o is None else "removed by one", piece, f)); continue
        r = subprocess.run(["git", "merge-file", "-p", "--diff3", ours / f, old / f, new / f], capture_output=True)
        text = r.stdout; blocks = re.findall(rb"^<{7} [^\n]*\n(.*?)^\|{7} [^\n]*\n(.*?)^={7}\n(.*?)^>{7} ", text, re.M | re.S)
        kind = "merges" if not blocks and r.returncode == 0 else "binary" if r.returncode > 127 and not blocks else "words" if all(bare(a) == bare(b) for a, _, b in blocks) else "clash"
        rows.append((len(blocks), changed(old / f, ours / f), changed(old / f, new / f), kind, piece, f))
        if lay: (lay / f).parent.mkdir(parents=True, exist_ok=True); (lay / f).write_bytes(text)
    rows.sort(key=lambda r: (-r[0], r[5]))
    (HERE / "upstream-cost.tsv").write_text("clashes\tour lines\ttheir lines\tkind\tpiece\tfile\n" + "".join("\t".join(map(str, r)) + "\n" for r in rows))
    print("changed by one side:", dict(only)); print("by both:", dict(collections.Counter(r[3] for r in rows)))
    by = collections.defaultdict(lambda: [0, 0])
    for n, _, _, k, p, f in rows:
        if k not in ("merges", "words"): by[p][0] += 1; by[p][1] += n
    for p, (a, b) in sorted(by.items(), key=lambda x: -x[1][1]): print(f"  {p}: {a} files, {b} places")
if __name__ == "__main__": main(*sys.argv[1:])
