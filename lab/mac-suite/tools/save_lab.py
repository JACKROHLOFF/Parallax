"""save_lab.py RESTORED: everything in src/darling-work that the repository doesn't give back yet, as one patch
(lab/unfinished/swiftui-with-authors/lab-changes.patch). RESTORED is what "WITHOUT_LAB=1 restore_source.py RESTORED" made.
Links and file modes are kept; what only the build rewrites is left out. Apply with git apply --binary in darling-work."""
import os, re, shutil, subprocess, sys, tempfile
from pathlib import Path
LAB = Path(os.environ["LAB"]); A = Path(sys.argv[1]).resolve() / "darling-work"; B = (LAB / "src/darling-work").resolve()
OUT = LAB / "src/work/lab/unfinished/swiftui-with-authors/lab-changes.patch"
clean = lambda b: re.sub(rb"/nix/store/[^/\s\"']+(/bin)?/?", b"", re.sub(rb"\A#!.*\n", b"", b))
z = subprocess.run(["git", "diff", "--no-index", "--no-renames", "--name-status", "-z", str(A), str(B)], capture_output=True, text=True).stdout.split("\0")
names = sorted({n.replace(str(B) + "/", "").replace(str(A) + "/", "") for n in z[1::2]})
keep = []
for f in names:
    a, b = A / f, B / f
    if re.fullmatch(r"src/external/swift/libswift\w+\.dylib", f) or f.startswith("src/external/bootstrap_cmds/"): continue
    # The merged SwiftUI itself is in stack/bundles/OpenSwiftUI-with-authors.bundle.
    if f.startswith(("src/external/OpenSwiftUI/Sources/", "src/external/OpenSwiftUI/Tests/")): continue
    if a.is_file() and b.is_file() and not a.is_symlink() and not b.is_symlink() and clean(a.read_bytes()) == clean(b.read_bytes()): continue
    keep.append(f)
tmp = Path(tempfile.mkdtemp(dir=LAB / "scratch"))
for side, root in (("a", A), ("b", B)):
    (tmp / side).mkdir()
    for f in keep:
        s = root / f
        if s.is_symlink() or s.is_file(): (tmp / side / f).parent.mkdir(parents=True, exist_ok=True); shutil.copy2(s, tmp / side / f, follow_symlinks=False)
d = subprocess.run(["git", "diff", "--no-index", "--no-renames", "--binary", "--full-index", "--no-prefix", "a", "b"], cwd=tmp, capture_output=True).stdout
OUT.write_bytes(d); shutil.rmtree(tmp); print(len(keep), "files,", len(d), "bytes"); print("\n".join(keep) if "-v" in sys.argv else "")
