#!/usr/bin/env python3
"""shelf.py: what genuine macOS answered to our own programs (compat/asked/NAME.macos), laid beside what Darling answers to the same program.
The answers were fetched and put on a shelf: of 144 only 5 were ever compared. No app is needed for this, so what is found is wrong for apps that nobody knows as well.

  shelf.py lay OUT...       reads the output of the programs in full Darling (mactest.sh FULL=1) into shelf/NAME.darling.xz
  shelf.py rank [N]         programs by the share of macOS's lines that Darling doesn't say, with the first lines that differ
  shelf.py show NAME        every line that differs

Lines are compared after what belongs to one computer or one version is taken out: addresses, private class names, folders, the name of the system font, numbers beyond the third place.
A line that differs isn't always a fault: a program may print the version, the time, or the names of fonts. What remains is for reading or for the loop that writes repairs: the program is the test, macOS's answer the verdict."""
import difflib, lzma, os, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent; ASKED = HERE.parent.parent / "compat/asked"; SHELF = HERE / "shelf"
HEAD = re.compile(r"^(ok  |FAIL|SKIP) (\S+)-27\.0-x86_64 \((-?\d+), ([\d.]+) s\) ?(.*)")


def plain(line):
    line = re.sub(r"0x[0-9a-fA-F]{6,}", "0xN", line); line = re.sub(r"_Tt\w+|\$s\w{6,}", "_Tt", line)
    line = re.sub(r"\.SFNS(?:Text|Display)?(?:-Regular)?\b|\.AppleSystemUIFont\b|\.SF NS\b|SFNS\b", "SYSTEMFONT", line); line = re.sub(r"\.SFNS-?(\w+)", r"SYSTEMFONT-\1", line)
    line = re.sub(r"/(?:private/)?var/folders/\S+?/T/|/tmp/|TMP/", "TMP/", line); line = re.sub(r"/Users/\w+|~(?=/)", "HOME", line)
    line = re.sub(r"-?\d+\.\d{3,}", lambda m: f"{float(m[0]):.2f}".rstrip("0").rstrip("."), line); line = re.sub(r"(?<=\d)\.0\b", "", line)
    return re.sub(r"\s+", " ", line).strip()


def read(path): return lzma.open(path, "rt", errors="replace").read() if str(path).endswith(".xz") else Path(path).read_text(errors="replace")


def lay(*outs):
    SHELF.mkdir(exist_ok=True); now, n = None, 0; got = {}
    for o in outs:
        for line in Path(o).read_text(errors="replace").split("\n"):
            if m := HEAD.match(line): now = m[2]; got[now] = [f"# ended with {m[3]} after {m[4]} s", m[5]]
            elif line.startswith("NOT BUILT "): got[re.sub(r"-27\.0-x86_64$", "", line[10:])] = ["# not built"]; now = None
            elif now and line.startswith("     "): got[now].append(line[5:])
            elif now and line.strip(): now = None
    for name, lines in got.items(): (SHELF / f"{name}.darling.xz").write_bytes(lzma.compress("\n".join(lines).encode())); n += 1
    print(n, "programs laid")


def pairs():
    for d in sorted(SHELF.glob("*.darling.xz")):
        name = d.name[:-11]; m = next((ASKED / f"{name}.macos{x}" for x in ("", ".xz") if (ASKED / f"{name}.macos{x}").exists()), None)
        if m: yield name, read(m).split("\n"), read(d).split("\n")


def compare(mac, dar):
    a = [l for l in mac if l.strip() and not re.match(r"#|macOS |==== ", l)]; b = [l for l in dar if l.strip() and not l.startswith("# ")]; pa, pb = [plain(l) for l in a], [plain(l) for l in b]
    out = []; same = 0
    for op, i, j, k, l in difflib.SequenceMatcher(None, pa, pb, autojunk=False).get_opcodes():
        if op == "equal": same += j - i
        else: out.append((a[i:j], b[k:l]))
    return same, len(a), len(b), out


def rank(most=200):
    rows = []; T = S = 0
    for name, mac, dar in pairs():
        same, n, m, out = compare(mac, dar); T += n; S += same; rows.append((n - same, n, same, name, dar[0], out))
    rows.sort(key=lambda r: (-(r[0] / max(1, r[1])), -r[0])); print(f"{len(rows)} programs, {T} lines from macOS, {S} the same here ({S / max(T, 1):.0%}); all the same: {sum(r[0] == 0 for r in rows)}")
    for d, n, same, name, end, out in rows[:int(most)]:
        a, b = out[0] if out else ([], []); print(f"{d:5} of {n:5} differ  {name:40} {end[2:]:28} macOS: {(a[0] if a else '-').strip()[:70]} | here: {(b[0] if b else '-').strip()[:70]}")


def show(name):
    for n, mac, dar in pairs():
        if n == name:
            for a, b in compare(mac, dar)[3]: print("\n".join(["- " + x for x in a] + ["+ " + x for x in b]))


if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in ("lay", "rank", "show"): sys.exit(__doc__)
    globals()[sys.argv[1]](*sys.argv[2:])
