"""halves.py: a framework of macOS is one library, with a Swift and an Objective-C half. Here each half has a tool of its own (swift/build.py, objc/assemble.py), and a library can also get classes that the headers
of another framework declare; this is how they all put theirs into the one library.

Whoever links leaves behind which objects it brought ("swift", "objc.FRAMEWORK"), and which of Darling's own objects they take the place of; the others take them along when they link."""
import functools, json, os, subprocess, threading
from pathlib import Path

LAB = Path(os.environ.get("LAB", "/srv/lab"))
PLACE = LAB / "factory/halves"


def begin(install, arch): return f"{install.strip('/').replace('/', '_')}.{arch}."


def leave(kind, install, arch, objects, replaced=()):
    PLACE.mkdir(parents=True, exist_ok=True)
    at = PLACE / f"{begin(install, arch)}{kind}.json"; new = at.with_name(f".{at.name}.{os.getpid()}.{threading.get_ident()}")  # others read these files while several libraries are made at once
    new.write_text(json.dumps({"install": install, "objects": [str(o) for o in objects], "replaced": sorted(replaced)})); new.replace(at)


def other(kind, install, arch):
    """(objects of the others, Darling's own objects that they replace); nothing if there is no other or its objects are gone"""
    objects, replaced = [], set()
    for f in sorted(PLACE.glob(f"{begin(install, arch)}*.json")):
        said = json.loads(f.read_text())
        if f.name == f"{begin(install, arch)}{kind}.json" or not all(Path(o).exists() for o in said["objects"]): continue
        objects += said["objects"]; replaced |= set(said["replaced"])
    return objects, replaced


def passes(install=None):
    """The libraries that this one hands out besides its own names (passes.tsv); without a name: {framework: [libraries]}"""
    out = {}
    for l in (Path(__file__).with_name("passes.tsv")).read_text().splitlines():
        if l and l[0] != "#": out.setdefault(l.split("\t")[0], []).append(l.split("\t")[1])
    return out.get(install, []) if install else out


def every(arch):
    """{begin of the name: [(kind, what it brought)]} of all libraries that have something from here"""
    out = {}
    for f in sorted(PLACE.glob(f"*.{arch}.*.json")):
        first, _, kind = f.name.removesuffix(".json").partition(f".{arch}.")
        out.setdefault(f"{first}.{arch}.", []).append((kind, json.loads(f.read_text())))
    return out


@functools.lru_cache(None)
def promised(arch):
    """{name: install path} of all that the objects of all makers define for others: what a library has as soon as it is linked with its parts again, even if it was laid down without them just now"""
    from names import index
    known, out = {begin(k, arch): k for k in index(arch)}, {}
    nm = next(iter(sorted((LAB / "swift-compiler/usr/bin").glob("llvm-nm"))), Path("nm"))
    for first, some in every(arch).items():
        install = known.get(first) or next((said["install"] for _, said in some if said.get("install")), None)
        objects = [o for _, said in some for o in said["objects"] if Path(o).exists()]
        if install and objects: out.update(dict.fromkeys(subprocess.run([str(nm), "--defined-only", "-g", "-j", *objects], capture_output=True, text=True).stdout.split(), install))
    return out
