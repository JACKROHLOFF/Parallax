"""source_check.py: is every change in src/darling-work saved in this repository? Compares it with src/darling-patched, leaves out what only the build
rewrites (first lines of scripts, paths into /nix/store) and names each changed file that neither a patch, nor the merged SwiftUI, nor the engine, nor the
newer upstream parts account for. Prints one line per part, then the files that are nowhere else. Source env.sh first."""
import json, os, re, subprocess, sys
from pathlib import Path
LAB = Path(os.environ["LAB"]); REPO = LAB / "src/work/desktop-config"; OLD, NEW = LAB / "src/darling-patched", LAB / "src/darling-work"
pins = json.loads((REPO / "nixos/darling-upstream.json").read_text())
patched = set()
for p in pins["patches"]:
    t = (REPO / "nixos/darling/patches" / p["file"]).read_text()
    for f in re.findall(r"^(?:---|\+\+\+) [ab]/(.+?)(?:\t.*)?$", t, re.M): patched.add(os.path.normpath(f"{p['module']}/{f}"))
def at(repo, commit, prefix):
    """What a part's files are at an upstream commit, by path in Darling's tree."""
    got = subprocess.run(["git", "-C", str(LAB / repo), "ls-tree", "-r", commit], capture_output=True, text=True).stdout
    return {f"{prefix}/{l.split(chr(9))[1]}": (l.split()[2], repo) for l in got.splitlines()}
newer = {}
for repo, commit, prefix in (("upstream-watch/swift", "f71dff0", "src/external/swift"), ("upstream-watch/swift-atomics", "6c89474", "src/external/swift-atomics"),
                             ("stack/foundation", "75bcfe29", "src/external/foundation"), ("upstream-watch/ours", "ours", "src/external/OpenSwiftUI")): newer |= at(repo, commit, prefix)
def same(f, path):
    """The file is as upstream has it, but for what the build rewrites."""
    name, repo = newer[f]
    return blob(path) == name or clean(path.read_bytes()) == clean(subprocess.run(["git", "-C", str(LAB / repo), "cat-file", "blob", name], capture_output=True).stdout)
blob = lambda p: subprocess.run(["git", "hash-object", "--no-filters", str(p)], capture_output=True, text=True).stdout.strip()
extra = set()
for f in (REPO / "lab/unfinished/swiftui-merge").glob("*.patch"):
    where = {"foundation-on-75bcfe29": "src/external/foundation/", "swift-optimised": "src/external/swift/"}.get(f.stem, "")
    for n in re.findall(r"^(?:---|\+\+\+) [ab]/(.+?)(?:\t.*)?$", f.read_text(), re.M): extra |= {where + n, n}
engine = REPO / "lab/unfinished/attribute-engine"; gone = set((engine / "REMOVED").read_text().split())
clean = lambda b: re.sub(rb"/nix/store/[^/\s\"']+(/bin)?/?", b"", re.sub(rb"\A#!.*\n", b"", b))
count, lost = {}, []
listing = subprocess.run(["git", "diff", "--no-index", "--no-renames", "--name-status", "-z", str(OLD), str(NEW)], capture_output=True, text=True).stdout.split("\0")
for status, path in zip(listing[::2], listing[1::2]):
    f = path.replace(str(NEW) + "/", "").replace(str(OLD) + "/", ""); a, b = OLD / f, NEW / f; part = "/".join(f.split("/")[:3])
    if a.is_file() and b.is_file() and not a.is_symlink() and clean(a.read_bytes()) == clean(b.read_bytes()): kind = "build"
    elif f in patched: kind = "patch"
    elif re.fullmatch(r"src/external/swift/libswift\w+\.dylib", f): kind = "nightly"  # devconfigure.sh takes them out of Darling's own package
    elif f.startswith("src/external/bootstrap_cmds/"): kind = "build"  # each configure adds a folder to mig.sh's clean-up line
    elif f in newer and b.is_file() and same(f, b): kind = "newer"
    elif f in extra: kind = "merge patch"
    elif (s := REPO / "lab/unfinished" / b.name).is_file() and b.is_file() and s.read_bytes() == b.read_bytes(): kind = "unfinished"
    elif f.startswith("src/external/OpenAttributeGraph/") and ((s := engine / f.split("/", 3)[3]).is_file() and b.is_file() and s.read_bytes() == b.read_bytes() or f.split("/", 3)[3] in gone): kind = "engine"
    elif status == "D" and f not in newer and any(f.startswith(p) for p in ("src/external/swift/", "src/external/swift-atomics/", "src/external/foundation/", "src/external/OpenSwiftUI/")): kind = "newer"
    else: kind = "NOWHERE"; lost.append(f"{status} {f}")
    count.setdefault(part, {}); count[part][kind] = count[part].get(kind, 0) + 1
for part, kinds in sorted(count.items()):
    if set(kinds) != {"build"}: print(part, kinds)
print(f"{len(lost)} files are saved nowhere else"); print("\n".join(lost[:80]))
sys.exit(bool(lost))
