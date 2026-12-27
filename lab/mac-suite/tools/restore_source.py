"""restore_source.py TO: the source trees that the lab works with, made anew from this repository and the public ones:
TO/darling-patched (the pinned Darling with our first patches, the base of mkpatches.py) and TO/darling-work (what is built).
Needs Nix for the pinned Darling (PINNED=folder uses one that is there already) and clones in stack/ and upstream-watch/ (new_lab.sh makes them).
Source env.sh first. To see that nothing is missing: restore_source.py scratch/restored; restore_source.py --compare scratch/restored"""
import json, os, re, shutil, subprocess, sys
from pathlib import Path
LAB = Path(os.environ["LAB"]); REPO = LAB / "src/work/desktop-config"; PATCHES = REPO / "nixos/darling/patches"; MERGE = REPO / "lab/unfinished/swiftui-merge"
pins = json.loads((REPO / "nixos/darling-upstream.json").read_text())
later = set(re.findall(r'^    \("([\w-]+)", ', (REPO / "lab/mac-suite/mkpatches.py").read_text(), re.M))
on_top = [p for p in pins["patches"] if p.get("on_top")]; later |= {p["file"][:-6] for p in on_top}  # cut.py's; newer-foundation is what NEWER brings
# Parts that are newer in our tree than in the pinned Darling: clone, commit, and our patches on them.
NEWER = {"src/external/swift": ("upstream-watch/swift", "f71dff0", [MERGE / "swift-optimised.patch"]),
         "src/external/swift-atomics": ("upstream-watch/swift-atomics", "6c89474", []),
         "src/external/foundation": ("stack/foundation", "75bcfe29", [MERGE / "foundation-on-75bcfe29.patch", PATCHES / "text-attribute-walk.patch", PATCHES / "date-formatter-settings.patch"]),
         "src/external/OpenSwiftUI": ("upstream-watch/ours", "ours", [])}
clean = lambda b: re.sub(rb"/nix/store/[^/\s\"']+(/bin)?/?", b"", re.sub(rb"\A#!.*\n", b"", b))

def patch(where, file):
    r = subprocess.run(["patch", "-p1", "--no-backup-if-mismatch", "-s", "-d", str(where), "-i", str(file)], capture_output=True, text=True)
    if r.returncode: print(f"DOES NOT APPLY: {file.name} on {where}\n{r.stdout[:600]}")
    return r.returncode == 0

def make(to):
    to.mkdir(parents=True); pinned = os.environ.get("PINNED")
    if not pinned:
        nixpkgs = os.environ.get("MACLAB_NIXPKGS") or json.load(open("/etc/maclab-store/runtime.json"))["pinned_nixpkgs"]
        expr = f'(import {nixpkgs} {{ }}).callPackage {REPO}/nixos/darling/source.nix {{ source = builtins.fromJSON (builtins.readFile {REPO}/nixos/darling-upstream.json); }}'
        pinned = subprocess.run(["nix", "build", "--impure", "--no-link", "--print-out-paths", "--expr", expr], capture_output=True, text=True, check=True).stdout.strip()
    old, new = to / "darling-patched", to / "darling-work"
    subprocess.run(["cp", "-a", "--reflink=auto", pinned, str(old)], check=True); subprocess.run(["chmod", "-R", "u+w", str(old)], check=True)
    good = all([patch(old / p["module"], PATCHES / p["file"]) for p in pins["patches"] if p["file"][:-6] not in later])
    subprocess.run(["cp", "-a", "--reflink=auto", str(old), str(new)], check=True)
    for part, (clone, commit, ours) in NEWER.items():
        shutil.rmtree(new / part, ignore_errors=True); (new / part).mkdir()
        files = subprocess.Popen(["git", "-C", str(LAB / clone), "archive", commit], stdout=subprocess.PIPE)
        subprocess.run(["tar", "-x", "-C", str(new / part)], stdin=files.stdout, check=True)
        for line in subprocess.run(["git", "-C", str(LAB / clone), "ls-tree", "-r", commit], capture_output=True, text=True).stdout.splitlines():
            if line.startswith("160000 ") and (kept := old / part / line.split("\t")[1]).is_dir():  # a repository inside this one: as pinned
                shutil.copytree(kept, new / part / line.split("\t")[1], symlinks=True, dirs_exist_ok=True)
        good &= all([patch(new / part, f) for f in ours])
    for p in pins["patches"]:
        if p["file"][:-6] in later and p["module"] not in NEWER and p not in on_top: good &= patch(new / p["module"], PATCHES / p["file"])
    for p in on_top if not os.environ.get("WITHOUT_ON_TOP") else ():
        if p["file"] != "newer-foundation.patch": good &= patch(new / p["module"], PATCHES / p["file"])
    graph, engine = new / "src/external/OpenAttributeGraph", REPO / "lab/unfinished/attribute-engine"
    for f in (engine / "REMOVED").read_text().split(): (graph / f).unlink()
    for f in [*engine.glob("Sources/**/*"), *engine.glob("Tests/**/*")]:
        if f.is_file(): (at := graph / f.relative_to(engine)).parent.mkdir(parents=True, exist_ok=True); shutil.copy2(f, at)
    lab = REPO / "lab/unfinished/swiftui-with-authors/lab-changes.patch"  # work that is in no patch yet (save_lab.py); WITHOUT_LAB=1 leaves it out
    if lab.is_file() and not os.environ.get("WITHOUT_LAB"):
        r = subprocess.run(["git", "apply", "--binary", "--whitespace=nowarn", str(lab.resolve())], cwd=new, capture_output=True, text=True, env={**os.environ, "GIT_CEILING_DIRECTORIES": str(new.resolve().parent)})
        if r.returncode: print(f"DOES NOT APPLY: {lab.name}\n{r.stderr[:600]}"); good = False
    print("made" if good else "made, but not everything applied"); return good

def compare(to):
    bad = 0
    for name in ("darling-patched", "darling-work"):
        a, b = (LAB / "src" / name).resolve(), (to / name).resolve()  # git compares a link itself, not the folder behind it
        out = subprocess.run(["git", "diff", "--no-index", "--no-renames", "--name-status", "-z", str(a), str(b)], capture_output=True, text=True).stdout.split("\0")
        left = []
        for status, path in zip(out[::2], out[1::2]):
            f = path.replace(str(b) + "/", "").replace(str(a) + "/", ""); x, y = a / f, b / f
            if x.is_file() and y.is_file() and clean(x.read_bytes()) == clean(y.read_bytes()): continue
            if re.fullmatch(r"src/external/swift/libswift\w+\.dylib", f) or f.startswith("src/external/bootstrap_cmds/"): continue  # the build's own doing
            if (REPO / "lab/unfinished" / x.name).is_file(): continue  # a test that belongs to no patch yet
            left.append(f"{status} {f}")
        print(f"{name}: {len(left)} files differ from the lab's"); print("\n".join("  " + l for l in left[:60])); bad += len(left)
    return bad == 0

sys.exit(not (compare(Path(sys.argv[2])) if sys.argv[1] == "--compare" else make(Path(sys.argv[1]))))
