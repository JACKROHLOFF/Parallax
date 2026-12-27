#!/usr/bin/env python3
"""tables.py PARTS [all]: which of a Darling's Swift protocol tables would crash an app that uses them the way Apple's compiler does?

A witness table says how a type fulfils a protocol. Where a base protocol or an associated type comes from elsewhere, the compiler leaves its place empty and fills it in a copy when the
runtime is asked for the table. An app that imports the table itself (a name ending in WP) was told by Apple's interface that nothing is left to fill: it reads the place and calls into nothing.
Lists the tables with empty places that a surveyed app (compat/demand) imports by name; "all": also how many there are in each library. Found through CaskHub, which ended at
ToolbarSpacer : CustomizableToolbarContent. No Mac needed. The repair is cocotron's or OpenSwiftUI's: see WitnessTableRepair there."""
import bisect, collections, json, os, re, struct, subprocess, sys, tarfile
from pathlib import Path
HERE = Path(__file__).resolve().parent.parent; LAB = Path(os.environ["LAB"])
NM = os.environ.get("NM") or next(iter(sorted(Path("/nix/store").glob("*-llvm-21*/bin/llvm-nm"))), "llvm-nm")


def slice_of(b, cpu=0x01000007):
    if b[:4] == b"\xca\xfe\xba\xbe":
        for i in range(struct.unpack(">I", b[4:8])[0]):
            kind, _, start, size, _ = struct.unpack(">IIIII", b[8 + 20 * i:28 + 20 * i])
            if kind == cpu: return b[start:start + size]
        return None
    return b if b[:4] == b"\xcf\xfa\xed\xfe" else None


def tables(file):
    """{name: places that are empty} of the witness tables that a library exports"""
    if (b := slice_of(Path(file).read_bytes())) is None or b"WP\0" not in b: return {}
    parts, at = [], 32
    for _ in range(struct.unpack("<I", b[16:20])[0]):
        kind, size = struct.unpack("<II", b[at:at + 8])
        if kind == 0x19: parts.append(struct.unpack("<QQQQ", b[at + 24:at + 56]))
        at += size
    def word(a):
        for start, _, offset, length in parts:
            if start <= a < start + length: return struct.unpack("<Q", b[offset + a - start:offset + a - start + 8])[0]
    said = subprocess.run([str(NM), "-arch", "x86_64", "--defined-only", str(file)], capture_output=True, text=True).stdout
    names = [(int(p[0], 16), p[1], p[2]) for p in (l.split() for l in said.splitlines()) if len(p) == 3 and re.fullmatch("[0-9a-f]+", p[0])]
    places, out = sorted({a for a, _, _ in names}), {}
    for a, kind, name in names:
        if name.endswith("WP") and kind in "DS":
            i = bisect.bisect_right(places, a); end = min(places[i] if i < len(places) else a + 16, a + 320)
            out[name] = [k for k, x in enumerate(range(a, end, 8)) if word(x) == 0]
    return out


def main(parts, everything=False):
    asked = collections.defaultdict(set)
    with tarfile.open(sorted((HERE / "demand").glob("needs-*.tar.xz"))[-1]) as archive:
        for m in archive:
            if m.name.endswith(".json"):
                app = json.load(archive.extractfile(m))
                for part in ("hard", "weak"):
                    for names in app.get(part, {}).values():
                        for n in names:
                            if n.endswith("WP"): asked[n].add(Path(m.name).stem)
    found, total = [], 0
    for file in sorted((Path(parts) / "libexec/darling").rglob("*")):
        if file.is_symlink() or not file.is_file() or file.stat().st_size < 4096: continue
        t = tables(file); empty = {n: e for n, e in t.items() if e}; total += len(t)
        if everything and empty: print(f"{file.name}: {len(empty)} of {len(t)} tables have empty places")
        found += [(len(asked[n]), n, e, file.name) for n, e in empty.items() if n in asked]
    said = subprocess.run([str(LAB / "swift-compiler/usr/bin/swift-demangle"), "--compact"], input="\n".join(n[1:] for _, n, _, _ in found), capture_output=True, text=True).stdout.splitlines()
    print(f"{len(asked)} tables are imported by apps, {total} are here; {len(found)} of the imported ones have empty places")
    for (count, name, e, library), text in sorted(zip(found, said), key=lambda x: (-x[0][0], x[1])):
        print(f"{count:4} apps  {library:18} {e}  {text.replace('protocol witness table for ', '')}  {' '.join(sorted(asked[name])[:4])}")


if __name__ == "__main__": main(sys.argv[1], "all" in sys.argv[2:]) if len(sys.argv) > 1 else sys.exit(__doc__)
