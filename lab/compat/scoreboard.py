#!/usr/bin/env python3
"""scoreboard.py PARTS [PARTS...]: how much of what the surveyed apps (compat/demand) ask macOS's libraries for by name does a Darling have? One line for each folder of parts, so that two versions stand side by side.

  apps with everything      every name is there, also those that an app can do without
  hollow                    names that are there and do nothing: Darling's generated functions that only return NULL (each has the words "STUB: NAME called" in its library). An app gets wrong results from them without a word
  apps that can start       every name is there without which the loader or the Swift runtime stops ("hard" ones)
Below it: the libraries that stand in the way of the most apps, by the last folder. SHOW=30: how many; APP=NAME: what that app lacks; OUT=FILE: all missing names (apps, hard, weak or hollow, library, name).

A name counts as there if any library of that Darling exports it: which one is a matter of re-exports, and the loader's words in a run (farm.py) tell when that is wrong. That a name is there doesn't say what it does:
the witness (farm.py) tells that. LAB/scoreboard-ARCH.json keeps what was read of each library; only changed ones are read again."""
import collections, json, os, re, subprocess, sys, tarfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE, LAB = Path(__file__).resolve().parent, Path(os.environ.get("LAB", "/srv/lab"))
ARCH = os.environ.get("ARCH") or {"aarch64": "arm64"}.get(os.uname().machine, "x86_64")
NM, KEEP = LAB / "swift-compiler/usr/bin/llvm-nm", LAB / f"scoreboard-{ARCH}.json"
NIGHTLY = Path(os.environ.get("NIGHTLY") or LAB / "builds/official-darling/opt/libexec/darling")
MAGIC = {b"\xca\xfe\xba\xbe", b"\xcf\xfa\xed\xfe", b"\xca\xfe\xba\xbf"}


def libraries(root):
    for folder in ("usr/lib", "System/Library/Frameworks", "System/Library/PrivateFrameworks", "System/iOSSupport"):
        for here, _, files in os.walk(root / folder):
            for f in files:
                p = Path(here) / f
                if p.is_symlink() or p.suffix in (".new", ".a", ".h", ".plist", ".nib", ".png", ".tiff", ".strings", ".svg", ".car", ".metallib", ".tcl", ".py", ".rb"): continue
                try:
                    with open(p, "rb") as o:
                        if o.read(4) in MAGIC: yield p.relative_to(root), p
                except OSError: continue


def exported(files, wanted, known):
    """The wanted names among those that these files export"""
    def read(p):
        s = p.stat(); key = f"{s.st_ino}:{s.st_size}:{s.st_mtime_ns}"
        if key not in known:
            said = subprocess.run([str(NM), "--defined-only", "-g", "-j", f"--arch={ARCH}", str(p)], capture_output=True, text=True, errors="replace").stdout
            here = wanted.intersection(said.split())
            stubs = {"_" + n.decode() for n in re.findall(rb"STUB: (\w+) called", p.read_bytes())} if here else set()
            known[key] = [sorted(here - stubs), sorted(here & stubs)]
        return known[key]
    with ThreadPoolExecutor(int(os.environ.get("JOBS") or 3)) as pool: read = list(pool.map(read, files))
    real, hollow = (set().union(*(x[i] for x in read)) for i in (0, 1))
    return real | hollow, hollow - real


def needs():
    apps = {}
    with tarfile.open(sorted((HERE / "demand").glob("needs-*.tar.xz"))[-1]) as archive:
        for member in archive:
            if member.name.endswith(".json"): apps[Path(member.name).stem] = json.load(archive.extractfile(member))
    return apps


# $LEGACYMAC: Apple's published Security has these names in the arm64 library only, and the apps' lists hold the needs of both processors.
def main(*folders):
    apps = needs(); system = lambda home: home.startswith(("/System/", "/usr/lib/"))
    ask = {a: {part: {(n, h) for h, names in app.get(part, {}).items() if system(h) for n in names if ARCH != "x86_64" or not n.endswith("$LEGACYMAC")} for part in ("hard", "weak")} for a, app in apps.items()}
    wanted = {n for a in ask.values() for part in a.values() for n, _ in part}
    kept = json.loads(KEEP.read_text()) if KEEP.exists() else {}
    known = kept.get("known", {}) if kept.get("wanted") == len(wanted) and kept.get("form") == 2 else {}
    for folder in folders:
        root = Path(folder) / "libexec/darling"; files = dict(libraries(NIGHTLY)); files.update(libraries(root))
        have, hollow = exported(files.values(), wanted, known)
        lack = {a: {part: {x for x in some if x[0] not in have} for part, some in parts.items()} for a, parts in ask.items()}
        whole, start = [a for a in lack if not any(lack[a].values())], [a for a in lack if not lack[a]["hard"]]
        print(f"{Path(folder).name:16} {len(whole):4} of {len(apps)} apps with everything, {len(start):4} that can start; {len(wanted & have)} of {len(wanted)} names ({100 * len(wanted & have) / len(wanted):.1f} %), {len(hollow)} of them hollow", flush=True)
    KEEP.write_text(json.dumps({"wanted": len(wanted), "form": 2, "known": known}))
    if app := os.environ.get("APP"):
        for part in ("hard", "weak"): print("\n".join(f"  {part}  {h.rsplit('/', 1)[-1]:28} {n}" for n, h in sorted(lack[app][part], key=lambda x: (x[1], x[0]))))
        return
    if out := os.environ.get("OUT"):
        count = collections.defaultdict(set)
        for a, parts in lack.items():
            for part, some in parts.items():
                for n, h in some: count[(part, h, n)].add(a)
            for n, h in ask[a]["hard"] | ask[a]["weak"]:
                if n in hollow: count[("hollow", h, n)].add(a)
        Path(out).write_text("".join(f"{len(v)}\t{k[0]}\t{k[1]}\t{k[2]}\t{' '.join(sorted(v))}\n" for k, v in sorted(count.items(), key=lambda x: (-len(x[1]), x[0]))))
    block, names, alone = collections.defaultdict(lambda: [set(), set()]), collections.defaultdict(set), collections.Counter()
    for a, parts in lack.items():
        for i, part in enumerate(("hard", "weak")):
            for n, h in parts[part]: block[h.rsplit("/", 1)[-1]][i].add(a); names[h.rsplit("/", 1)[-1]].add(n)
        homes = {h.rsplit("/", 1)[-1] for part in parts.values() for _, h in part}
        if len(homes) == 1: alone[homes.pop()] += 1
    print(f"\n{'library':36} {'stops':>6} {'lacks':>6} {'alone':>6} {'names':>6}   (apps that can't start, apps that lack something, apps that lack nothing else)")
    for lib, (hard, weak) in sorted(block.items(), key=lambda x: (-len(x[1][0]), -len(x[1][1])))[:int(os.environ.get("SHOW") or 30)]:
        print(f"{lib:36} {len(hard):6} {len(hard | weak):6} {alone[lib]:6} {len(names[lib]):6}   {' '.join(sorted(hard or weak))[:90]}")
    empty = collections.defaultdict(lambda: collections.defaultdict(set))
    for a, parts in ask.items():
        for n, h in parts["hard"] | parts["weak"]:
            if n in hollow: empty[h.rsplit("/", 1)[-1]][n].add(a)
    print(f"\n{'hollow in':36} {'apps':>6} {'names':>6}")
    for lib, some in sorted(empty.items(), key=lambda x: -len(set().union(*x[1].values()))):
        print(f"{lib:36} {len(set().union(*some.values())):6} {len(some):6}   {' '.join(f'{n[1:]}({len(v)})' for n, v in sorted(some.items(), key=lambda x: -len(x[1])))}")


if __name__ == "__main__":
    if len(sys.argv) < 2: sys.exit(__doc__)
    main(*sys.argv[1:])
