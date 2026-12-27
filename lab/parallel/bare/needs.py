#!/usr/bin/env python3
"""needs.py [OUT.tsv]: which names of macOS real apps ask for and nobody has here, those first that most apps ask for: the work list for running finished apps with app.py. Reads the name lists of the 893 surveyed apps (corpus/needs-*.tar.xz),
starts nothing. Only what lies compiled in WORK/obj counts, so compile first what apps use (cc.py Security_obj IOKit CoreAudio ...). A missing function ends nothing before it is called. In env.sh's setting, 30 seconds."""
import collections, ctypes, glob, json, os, re, subprocess, sys, tarfile
from pathlib import Path

HERE, WORK, TREE = Path(__file__).resolve().parent, os.environ["WORK"], os.environ["TREE"]; X = TREE + "/src/external"; have = {"___CFConstantStringClassReference", "dyld_stub_binder", "__tlv_bootstrap"}
objects = [str(p) for p in Path(WORK, "obj").rglob("*.o")] + [WORK + "/objects.o"]
for i in range(0, len(objects), 500): have.update(subprocess.run(["llvm-nm", "-g", "--defined-only", "--no-sort", "-j", *objects[i:i + 500]], capture_output=True, text=True, errors="replace").stdout.split("\n"))
for table in (f"{X}/corefoundation/SymbolAliases", f"{X}/libclosure/Blocks.alias"): have.update(w for l in open(table) for w in l.split("#")[0].split())
have.update(x.decode() for x in re.findall(rb"_[A-Za-z_$][\w$.]*", Path(WORK, "bare").read_bytes()))  # the names in shim.c
libs = [ctypes.CDLL(l) for l in re.findall(r'"(lib[\w+.-]+\.so[\w.]*)"', (HERE / "bare.cpp").read_text()) if os.path.exists("/usr/lib/x86_64-linux-gnu/" + l)] + [ctypes.CDLL(None)]; asked = {}


def there(n):
    n = re.sub(r"\$(NOCANCEL|DARWIN_EXTSN|1050|INODE64)$", "", n)
    if n not in asked: asked[n] = n in have or any(hasattr(l, n[1:]) or hasattr(l, n[1:] + "_74") for l in libs)
    return asked[n]


apps, wanted, per = [], collections.Counter(), []
for pack in glob.glob(str(HERE.parent / "corpus/needs-*.tar.xz")):
    t = tarfile.open(pack)
    for m in t.getmembers():
        if m.isfile() and m.name.endswith(".json") and "hard" in (d := json.load(t.extractfile(m))):
            lack = [(re.sub(r".*/([\w.+-]+)\.framework/.*", r"\1", l) if ".framework" in l else os.path.basename(l), n) for l, ns in d["hard"].items() if "swift" not in l.lower() for n in ns if not there(n)]
            wanted.update(lack); per.append((m.name, len(lack), "x86_64" in d.get("archs", []), any("swift" in l.lower() for l in d["hard"])))
for what, some in (("all", per), ("without Swift", [p for p in per if not p[3]])): print(f"{what}: {len(some)} apps; lack nothing {sum(not p[1] for p in some)}, up to 5 names {sum(p[1] <= 5 for p in some)}, up to 20 {sum(p[1] <= 20 for p in some)}")
by = collections.Counter(); [by.update({l: c}) for (l, n), c in wanted.items()]
if len(sys.argv) > 1: Path(sys.argv[1]).write_text("# apps\tlibrary\tname (needs.py; of 893 apps)\n" + "".join(f"{c}\t{l}\t{n}\n" for (l, n), c in wanted.most_common() if c >= 20))
print(len(wanted), "names are missing;", ", ".join(f"{l} {sum(1 for (x, _) in wanted if x == l)}" for l, _ in by.most_common(12)))
