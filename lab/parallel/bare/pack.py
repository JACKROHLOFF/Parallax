"""pack.py OUT.tar.xz: what bare needs of Darling's source and build description in one file, for a machine that has neither the tree nor cmake: all headers, the whole source of the libraries that world.py links, their data and tests, and the lists of flags and data files.
unpack.sh lays it down again. The main agents, who have the tree, don't need it."""
import json, os, re, subprocess, sys, tempfile
import functools, world

folder_of = functools.lru_cache(None)(os.path.realpath)

TREE, WORK = os.environ["TREE"], os.environ["WORK"]; whole = ["src/external/" + x for x in "cocotron foundation corefoundation cfnetwork objc4 libclosure libdispatch libxpc commoncrypto fmdb".split()] + ["src/external/libcxx/include", "src/external/libcxxabi/include", "src/frameworks", "src/private-frameworks", "src/native", "tests"]
whole += [w for w in ["src/libdarlingservices", "src/CoreAudio", "tests/src", *("src/frameworks/" + x for x in "Contacts EventKit NaturalLanguage CoreWLAN AVFAudio".split())] if os.path.isdir(f"{TREE}/{w}")]  # (once ../merge.sh has been over the tree)
index = json.load(open(f"{WORK}/index.json")); targets = [t for n in world.WORLD for t in world.WORLD[n][1]]; keep = set()
targets += [t for t in index if t not in targets and index[t] and all(any(x[0].startswith(f"{TREE}/{w}/") for w in whole) for x in index[t])]  # the further frameworks that a program may name
for t in targets:
    for source, *_ in index[t]: keep.add(os.path.relpath(source, TREE))
    folder = f"{WORK}/obj/{t}"
    for d in os.listdir(folder) if os.path.isdir(folder) else []:
        if d.endswith(".d"): keep |= {os.path.relpath(os.path.join(folder_of(os.path.dirname(x)), os.path.basename(x)), TREE) for x in open(f"{folder}/{d}").read().replace("\\\n", " ").split()[1:] if x.startswith(TREE)}
for base, folders, files in os.walk(TREE):
    short = os.path.relpath(base, TREE); folders[:] = [f for f in folders if f != ".git"]
    inside = any(short == w or short.startswith(w + "/") for w in whole)
    for f in files + folders:
        p = f"{base}/{f}"; name = os.path.normpath(f"{short}/{f}")
        if os.path.islink(p) or (os.path.isfile(p) and (f.endswith((".h", ".hh", ".hpp", ".inc", ".modulemap", ".tbd")) or (inside and os.path.getsize(p) < 6_000_000))): keep.add(name)
listed = []
for line in open(f"{WORK}/cfg/lay.txt") if os.path.exists(f"{WORK}/cfg/lay.txt") else []:
    source = line.rstrip("\n").split("\t")[0]; keep.add(os.path.relpath(source, TREE))
made = {l.split("\t")[0] for l in open(f"{WORK}/cfg/lay.txt")} if os.path.exists(f"{WORK}/cfg/lay.txt") else set()  # what the build description writes and Darling installs: SystemVersion.plist, the frameworks' Info.plist
real = {}  # a file that was reached through a linked folder is packed at its own place, beside the link
def place(k):
    d = os.path.dirname(k)
    if d not in real: real[d] = os.path.relpath(os.path.realpath(f"{TREE}/{d}"), TREE)
    return os.path.normpath(f"{real[d]}/{os.path.basename(k)}")
TREE = os.path.realpath(TREE); keep = {place(k) for k in keep if not k.startswith("..")}
keep = sorted(k for k in keep if not (os.path.islink(f"{TREE}/{k}") and not os.path.normpath(os.path.join(TREE, os.path.dirname(k), os.readlink(f"{TREE}/{k}"))).startswith(TREE + "/")) and not k.startswith("..") and os.path.lexists(f"{TREE}/{k}"))
open(f"{WORK}/pack.files", "w").write("\n".join(keep) + "\n")  # (ready.sh)
with tempfile.TemporaryDirectory() as t:
    hide = lambda s: functools.reduce(lambda s, x: s.replace(*x), sorted([(os.path.dirname(os.path.abspath(__file__)), "@BARE@"), (TREE, "@TREE@"), (WORK, "@WORK@")], key=lambda x: -len(x[0])), s)  # the longest first: one folder may begin with the name of another
    open(f"{t}/index.json", "w").write(hide(json.dumps({k: v for k, v in index.items() if k in targets}))); open(f"{t}/lay.txt", "w").write(hide(open(f"{WORK}/cfg/lay.txt").read())); open(f"{t}/files", "w").write("\n".join(keep) + "\n")
    for base, _, files in os.walk(f"{WORK}/cfg"):  # headers that the build description itself writes
        for f in files:
            if (f.endswith((".h", ".inc", ".pch", ".hpp")) or f"{base}/{f}" in made) and os.path.exists(f"{base}/{f}"): to = f"{t}/{os.path.relpath(base, WORK)}"; os.makedirs(to, exist_ok=True); open(f"{to}/{f}", "w").write(hide(open(f"{base}/{f}", errors="replace").read()))
    subprocess.run(["tar", "--no-recursion", "--hard-dereference", "-cf", f"{t}/all.tar", "-C", TREE, "--transform", "s,^,tree/,S", "-T", f"{t}/files"], check=True); subprocess.run(["tar", "-rf", f"{t}/all.tar", "-C", t, "index.json", "lay.txt", "cfg"], check=True)
    subprocess.run(f"xz -T0 -6 < {t}/all.tar > {sys.argv[1]}", shell=True, check=True)
print(len(keep), "files,", os.path.getsize(sys.argv[1]) >> 20, "MB")
