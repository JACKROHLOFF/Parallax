#!/usr/bin/env python3
"""outside.py OLD NEW TREE INDEX.json FILES.json [OUT.tsv]: what do apps that nobody had read ask for, that none of the apps read before asks for? Ranked by apps, with what Darling's source has of it.

OLD, NEW: folders with needs/, and if there nibkeys/ and paths/ (read_apps.py; the packed facts of 24 December unpacked as OLD/needs and OLD/nib). TREE: Darling's source (parallel/tools/combined-tree.sh), INDEX.json: gates/index.py of it, FILES.json: darling_programs.py of it.
Kinds: library, class (linked by name), name (function or constant), message (a method that apps send), nib class, tool (a program of macOS that apps call by its path).
Darling: "" the name stands in no source file of Darling's, so it is surely missing; in name: only named somewhere (a list of exports, a comment); hollow: there, and its body does nothing; there: it is written (what it does isn't judged). Names of Swift are only counted: their form needs a built Darling (compat/scoreboard.py says them).
The survey of 24 December kept no paths, so of tools it can't be said whether they are new: all are listed.
SHOW=n rows of each kind (25). A message counts only if genuine macOS has a method of that name (factory/objc/learned, the main agents' record of the system's classes): apps send their own libraries' messages too. A message counts as asked for only if no class of any app here has a method of that name."""
import collections, concurrent.futures, json, lzma, os, re, sys
from pathlib import Path

DEV = next(p for p in Path(__file__).resolve().parents if (p / "compat/demand/needs.py").exists())
CODE = (".c", ".cc", ".cpp", ".m", ".mm", ".s", ".S", ".exp", ".swift", ".inc", ".def", ".tbd", ".txt", ".cmake", ".mig", ".defs", ".in", ".alias")
WORD = re.compile(rb"[\w$]+")
GIVEN = re.compile(rb"(?<![.>\w])([A-Za-z_][\w$]*)[ \t]*(?:\[[^\]\n]*\][ \t]*)?=(?!=)|^[ \t]*[A-Z][A-Z_0-9]*[ \t]*\([^)\n]*?([\w$]+)", re.M)  # a constant: NAME = ..., or a macro that makes one
SKIP = re.compile(r"/(?:\.git|tests?|Tests?|testing|examples?|docs?|UIKit)/")


def words(job):
    files, wanted = job
    found, given, bridged = set(), set(), set()
    for f in files:
        try:
            text = Path(f).read_bytes()
        except OSError:
            continue
        if f.endswith((".s", ".S", ".exp", ".tbd", ".txt", ".alias")):  # there a C name has its _ in front
            got = {w[1:] for w in WORD.findall(text) if w[:1] == b"_"} & wanted
            found |= got
            given |= got if b".globl" in text else set()
        if here := wanted.intersection(WORD.findall(text)):
            found |= here
            if f.endswith((".c", ".m", ".mm", ".cpp", ".cc", ".inc")):
                given |= here.intersection(x for m in GIVEN.findall(text) for x in m)
                bridged |= here.intersection(re.findall(rb'^NAME\("([\w$]+)"', text, re.M))  # written by factory/engines/bind.py: carried out by a Linux library, whatever shell of the name is left for 32 bits
    return found, given, bridged


def load(folder):
    apps = {}
    for p in sorted((folder / "needs").glob("*.json")):
        a = json.loads(p.read_text())
        ask = {"library": {l for l in a["libs"] + a["missing_ok"]}, "class": set(), "name": set(), "swift": set(), "message": set(a["sent"]), "home": {}}
        for part in ("hard", "weak"):
            for lib, names in a[part].items():
                for n in names:
                    if m := re.match(r"_OBJC_(?:META)?CLASS_\$_(\w+)$", n):
                        ask["class"].add(m[1]); ask["home"][m[1]] = lib
                    elif n.startswith(("_$s", "_$S", "_swift", "__swift", "_OBJC_")) or n.startswith("__Z") or n == "dyld_stub_binder":
                        ask["swift"].add(n)
                    else:
                        ask["name"].add(n[1:]); ask["home"][n[1:]] = lib
        own = set(a["own"])
        ask["message"] -= own
        ask["own"] = own
        t = a["token"]
        for sub in ("nibkeys", "nib"):
            if (folder / sub / f"{t}.json").exists():
                ask["nib class"] = {k for k in json.loads((folder / sub / f"{t}.json").read_text()) if re.match(r"_?(?:NS|WK|MK|AV|PDF|IK|QL|SCN|SK|CA|CI|MTK|AM|QC|IOBluetooth|SF)[A-Z]\w*$", k)}
        if (folder / "paths" / t).exists():
            ask["tool"] = {re.sub(r"\.$", "", m[1]) for m in re.finditer(r"^(/(?:usr/)?s?bin/[a-z0-9][a-z0-9_.+-]+)(?= |$)", (folder / "paths" / t).read_text(), re.M)}
        apps[t] = ask
    return apps


def real_messages():
    """Every method name in the record of macOS's own classes"""
    found = set()
    for p in (DEV / "factory/objc/learned").rglob("*.xz"):
        found |= {m.decode() for m in re.findall(rb"[A-Za-z_][\w:]*", lzma.open(p).read())}
    return found


def main(old, new, tree, index, files_json, out=None):
    old, new, tree = load(Path(old)), load(Path(new)), Path(tree)
    index = json.loads(Path(index).read_text())
    kinds = ("library", "class", "name", "message", "nib class", "tool")
    before = {k: set().union(*(a.get(k, set()) for a in old.values())) for k in (*kinds, "swift")}
    real, darling = real_messages(), set(json.loads(Path(files_json).read_text()))
    owned = set().union(*(a["own"] for a in (*old.values(), *new.values())))
    users = {k: collections.defaultdict(set) for k in kinds}
    fresh_swift = collections.defaultdict(set)
    for t, a in new.items():
        for k in kinds:
            for n in a.get(k, set()) - before[k]:
                if k != "message" or n not in owned and n in real:
                    users[k][n].add(t)
        for n in a["swift"] - before["swift"]:
            fresh_swift[n].add(t)
    home = {n: l for a in new.values() for n, l in a["home"].items()}
    wanted = {re.sub(r"\d+$", "$0", w).encode() for w in users["name"]} | {w.encode() for k in ("class", "name", "nib class") for w in users[k]} | {p.encode() for m in users["message"] for p in m.split(":") if p} | {Path(l).stem.encode() for l in users["library"]} | {Path(t).name.encode() for t in users["tool"]}
    files = [os.path.join(d, f) for d, _, names in os.walk(tree / "src") if not SKIP.search(d + "/") for f in names if f.endswith(CODE)]
    with concurrent.futures.ProcessPoolExecutor(int(os.environ.get("JOBS", "4"))) as pool:
        parts = list(pool.map(words, [(files[i::32], wanted) for i in range(32)]))
    have, given, bridged = ({w.decode() for part in parts for w in part[i]} for i in (0, 1, 2))
    classes = set(index["methods"]) | set(index["supers"])
    shells = set(index["shells"])
    methods = collections.defaultdict(set)
    for c, some in index["methods"].items():
        for sel, (kind, *_) in some.items():
            methods[sel[1:]].add(kind.replace("generated ", ""))
    props = {n for some in index["props"].values() for one in some.values() for n in one if n}

    frameworks = {p.name.removesuffix(".framework") for r in ("src/frameworks", "src/private-frameworks") for p in (tree / r).rglob("*") if p.is_dir() and p.parent == tree / r}

    def state(kind, n):
        if kind in ("class", "nib class"):
            return "hollow" if n in shells else "there" if n in classes else "in name" if n in have else ""
        if kind == "name":
            if n in bridged or n[-1:].isdigit() and re.sub(r"\d+$", "$0", n) in have: return "there"  # $0: a family that an assembler macro writes (objc_retain_x19)
            f = index["functions"].get(n)
            return ("hollow" if f[0].replace("generated ", "") else "there") if f else "there" if n in given else "in name" if n in have else ""
        if kind == "message":
            how = methods.get(n)
            return ("there" if "" in how else "hollow") if how else "there" if n in props else ""
        if kind == "library":
            return "there" if Path(n).stem in frameworks or Path(n).stem in have else ""
        return "there" if n in darling or "/bin" + n.removeprefix("/usr/bin") in darling else ""
    rows = [(len(w), k, n, state(k, n), Path(home.get(n, "")).name, " ".join(sorted(w)[:6])) for k in kinds for n, w in users[k].items()]
    rows.sort(key=lambda r: (r[1], -r[0], r[2]))
    print(f"{len(old)} apps before, {len(new)} new ones ({len(set(old) & set(new))} in both)")
    for k in kinds:
        mine = [r for r in rows if r[1] == k]
        total = len(set().union(*(a.get(k, set()) for a in new.values())))
        print(f"\n{k}: the new apps ask for {total}, {len(mine)} of them nobody asked for before; of those, missing in Darling {sum(not r[3] for r in mine)}, only in name {sum(r[3] == 'in name' for r in mine)}, hollow {sum(r[3] == 'hollow' for r in mine)}, there {sum(r[3] == 'there' for r in mine)}")
        for r in [r for r in mine if r[3] != "there"][:int(os.environ.get("SHOW", "25"))]:
            print(f"{r[0]:4} {r[3] or 'MISSING':8} {r[2][:70]:70} {r[4][:26]:26} {r[5][:70]}")
    print(f"\nSwift names: {len(fresh_swift)} that nobody asked for before (scoreboard.py judges them)")
    if out:
        Path(out).write_text("apps\tkind\tname\tdarling\tlibrary\twho\n" + "".join("\t".join(map(str, r)) + "\n" for r in rows))


if __name__ == "__main__":
    if len(sys.argv) < 6:
        sys.exit(__doc__)
    main(*sys.argv[1:7])
