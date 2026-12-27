"""twin.py: the framework that the factory wrote, on genuine macOS, next to the real one. Our sources are our own, so they can be built for macOS too, every class under another name (LabCNContact beside CNContact). Both get the
same questions in the same system. What differs is the factory's mistake and nobody else's: not Darling's Foundation, not its AppKit. No Darling, no sandbox and no recording is needed for a round, so it takes seconds.

    twin.py score FRAMEWORK...|all     how many of macOS's answers the written sources give: to the questions that the rules were made from, and to the random histories (learned/fresh) that they never saw
    twin.py differs FRAMEWORK [N]      the first N differences on the random histories, by what is wrong

    twin.py write FRAMEWORK...         writes them first, here, with the rules as they are now, as if Darling had nothing of these frameworks; then like score. From a changed rule to macOS's judgement takes seconds, without any Linux

The sources come from written/FRAMEWORK.tar.xz, or from FROM=folder/FRAMEWORK. Needs the lab's macOS machine (mac-host/mac up ask; NAME=...). What it builds stays in LAB_MAC/twin."""
import collections, concurrent.futures, functools, hashlib, json, os, re, shutil, subprocess, sys, tarfile, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path[:0] = [str(HERE)]
import ask

H, L = HERE.parent.parent / "mac-host", Path(os.environ.get("LAB_MAC") or Path.home() / "Aurora/darling-lab")
PLACE, NAME, GUEST = L / "twin", os.environ.setdefault("NAME", "ask"), os.environ.get("GUEST_FOLDER") or "/tmp/twin"
SDK = subprocess.run(["xcrun", "--show-sdk-path"], capture_output=True, text=True).stdout.strip() if sys.platform == "darwin" else ""
FLAGS = ["-arch", "arm64", "-mmacosx-version-min=11.0", "-O1", "-w", "-fblocks", "-fno-objc-arc", "-isysroot", SDK]


FREE = "#include <os/availability.h>\n" + "".join(f"#undef API_{w}\n#define API_{w}(...)\n" for w in ("AVAILABLE", "UNAVAILABLE", "DEPRECATED", "DEPRECATED_WITH_REPLACEMENT", "OBSOLETED", "OBSOLETED_WITH_REPLACEMENT")) + "".join(
    f"#undef API_{w}{e}\n#define API_{w}{e}{'(...)' if e == '_BEGIN' else ''}\n" for w in ("AVAILABLE", "UNAVAILABLE", "DEPRECATED", "DEPRECATED_WITH_REPLACEMENT") for e in ("_BEGIN", "_END"))  # macOS's own headers keep back what only an iPhone has


def mac(*a, **k): return subprocess.run([str(H / "mac"), *a], **k)


@functools.lru_cache(None)
def homes():
    """{class: framework} of all public frameworks, from the SDK's lists of names"""
    got = {}
    for f in sorted(Path(SDK, "System/Library/Frameworks").glob("*.framework/*.tbd")):
        for part in re.findall(r"objc[-_]classes['\"]?:\s*\[(.*?)\]", f.read_text(errors="replace"), re.S):
            for c in re.findall(r"[\w$]+", part): got.setdefault(c, f.stem)
    return got


def home(cls): return homes().get(cls, "")


class Twin:
    def __init__(self, framework, source=None):
        self.name, self.to = framework, PLACE / framework
        self.source = Path(source or self.to / "source")
        self.trouble, self.cuts = "", {}

    def unpack(self):
        shutil.rmtree(self.source, ignore_errors=True); self.source.mkdir(parents=True)
        with tarfile.open(HERE / f"written/{self.name}.tar.xz") as t: t.extractall(self.source, filter="data")

    def build(self):
        """The dynamic library with all classes that are the framework's own, renamed. A file that macOS's headers don't let through is left out, with its classes"""
        self.to.mkdir(parents=True, exist_ok=True)
        files = sorted((self.source / "src").glob("*.m"))
        self.classes = sorted({c for f in files for c in re.findall(r"^@implementation (\w+)\s*$", f.read_text(), re.M)})
        names = self.to / "names.h"
        same = set(re.findall(r"^- \([^\n]*\)set(\w+):\(", "\n".join(f.read_text() for f in files), re.M)) & set(self.classes)  # a property called like a class: PDFThumbnailView's PDFView
        self.sets = {f"set{c}": f"setLab{c}" for c in same}
        text = FREE if (self.source / "src/Kept.h").exists() else ""
        text += "".join(f"#define {c} Lab{c}\n" for c in self.classes) + "".join(f"#define {a} {b}\n" for a, b in self.sets.items())
        if not names.exists() or names.read_text() != text: names.write_text(text)
        out = self.to / "o"; out.mkdir(exist_ok=True)
        flags = [*FLAGS, "-I", str(self.source / "include"), "-I", str(self.source / "src"), "-include", str(names)]
        head = hashlib.sha256((text + "".join(f.read_text() for f in sorted(self.source.rglob("*.h")))).encode()).hexdigest()
        def one(f):
            o, mark = out / f"{f.stem}.o", out / f"{f.stem}.mark"
            for _ in range(5):
                want = head + hashlib.sha256(f.read_bytes()).hexdigest()
                if o.exists() and mark.exists() and mark.read_text() == want: return f, ""
                r = subprocess.run(["clang", *flags, "-c", str(f), "-o", str(o)], capture_output=True, text=True)
                if not r.returncode: mark.write_text(want); return f, ""
                o.unlink(missing_ok=True)
                if not self.cut(f, r.stderr): break
            return f, r.stderr
        with concurrent.futures.ThreadPoolExecutor(int(os.environ.get("JOBS") or 8)) as pool: got = list(pool.map(one, files))
        bad = {f: e for f, e in got if e}
        self.trouble = "\n".join(next((l for l in e.splitlines() if "error:" in l), "?")[:300] for e in bad.values())
        lost = {c for f in bad for c in re.findall(r"^@implementation (\w+)\s*$", f.read_text(), re.M)}
        self.classes = [c for c in self.classes if c not in lost]
        frameworks = sorted({m for f in files for m in re.findall(r"#import <(\w+)/", f.read_text())} | {m for f in self.source.rglob("*.h") for m in re.findall(r"#import <(\w+)/", f.read_text())} | {"Foundation", "AppKit", "CoreFoundation"})
        half = json.loads((self.source / "about.json").read_text()).get("existing") if (self.source / "about.json").exists() else False  # Darling has the rest: then macOS's own classes stand beside ours
        link = [x for w in frameworks + [self.name] * bool(half) if (half or w != self.name) and Path(SDK, f"System/Library/Frameworks/{w}.framework").exists() for x in ("-framework", w)]
        self.library = self.to / f"Lab{self.name}.dylib"
        link += [x for w in self.others({f for f, e in got if not e}, out) if w not in link for x in ("-framework", w)]
        r = subprocess.run(["clang", *FLAGS, "-dynamiclib", "-install_name", f"{GUEST}/Lab{self.name}.dylib", "-Wl,-undefined,dynamic_lookup", *link, *(str(out / f"{f.stem}.o") for f, e in got if not e), "-lobjc", "-o", str(self.library)], capture_output=True, text=True)
        if r.returncode: self.trouble += "\n" + r.stderr[-1500:]
        return not r.returncode

    def cut(self, f, said):
        """Takes the methods out that macOS's compiler refuses; False if the trouble is elsewhere"""
        lines, gone = f.read_text().split("\n"), set()
        for m in re.finditer(rf"^{re.escape(str(f))}:(\d+):\d+: error: (.*)$", said, re.M):
            n = min(int(m[1]) - 1, len(lines) - 1)
            top = next((k for k in range(n, -1, -1) if re.match(r"[-+] ?\(", lines[k])), None)
            end = next((k for k in range(top, len(lines)) if lines[k] == "}"), None) if top is not None else None
            if end is None or end < n: return False
            gone |= set(range(top, end + 1)); self.cuts[lines[top][:120]] = m[2]
        if gone: f.write_text("\n".join(l for k, l in enumerate(lines) if k not in gone))
        return bool(gone)

    def write(self, i, known):
        """The sources of all of the framework's classes, by the rules as they are now"""
        import source
        s = source.Source(self.name, None, i, known)
        s.there = lambda header: Path(SDK, "System/Library/Frameworks", header.replace("/", ".framework/Headers/", 1)).exists() or Path(SDK, "usr/include", header).exists()
        s.w.bare = {(c, m["n"]) for c, x in i.classes.items() if x["by"] == self.name for m in x["has"] if m["k"] == "p" and "weak" in m["is"]}  # the compiler makes no weak ones without ARC
        files = {p: x for p, x in s.write().items() if p.startswith("src/")}
        # The headers are macOS's own here; where the objects keep things is said in one of ours, which every source reads after them
        params = {d["n"]: [y.split(":")[0].split()[-1] for y in d["params"]] for d in s.decls if d["k"] == "class" and isinstance(d.get("params"), list)}
        order, kept = [], []
        def put(c):
            if c in order or c not in s.kept: return
            if (up := i.classes[c].get("up")): put(up)
            order.append(c)
        for c in s.kept: put(c)
        for c in order:
            bare = lambda t: re.sub(r"\b(" + "|".join(params.get(c) or ["-"]) + r")\b", "id", s.fixed(t))
            if "adds" not in i.classes[c]: kept += [f"@interface {c} () {{", "@protected", *(f"    {source.declare(bare(t), v)};" for t, v, f in s.kept[c]), "}", "@end", ""]
        for p, x in files.items():
            if not p.endswith(".m"): continue
            for name in params.get(Path(p).stem, ()): x = re.sub(rf"\b{name}\b", "id", x)
            files[p] = re.sub(r"((?:^#(?:import|include) .*\n)+)", lambda m: m[1] + '#import "Kept.h"\n', x, count=1, flags=re.M)
        files.pop(f"src/{self.name}.m", None)  # constants and functions: macOS's own
        files["about.json"] = json.dumps({"existing": True})
        files["src/Kept.h"] = "\n".join([f"#import <{s.umbrella()}>", "", *kept])
        for p in [p for d in ("src", "include") for p in (self.source / d).rglob("*") if p.is_file()]:
            if str(p.relative_to(self.source)) not in files: p.unlink()
        for p, x in files.items():
            to = self.source / p; to.parent.mkdir(parents=True, exist_ok=True)
            if not to.exists() or to.read_text() != x: to.write_text(x)
        (self.source / "report.json").write_text(json.dumps(s.w.report, indent=1))
        return collections.Counter(v[0] for r in s.w.report.values() for v in r.values())

    def others(self, files, out):
        """The frameworks of the classes that our sources name without importing them"""
        want = {n for f in files for n in subprocess.run(["nm", "-u", "-j", str(out / f"{f.stem}.o")], capture_output=True, text=True).stdout.split() if n.startswith("_OBJC_CLASS_$_") and not n.startswith("_OBJC_CLASS_$_Lab")}
        return sorted({home(n[14:]) for n in want} - {"", None})

    def ours(self, text):
        """The questions with our names in them"""
        some = set(self.classes)
        text = re.sub(r'"(\w+)"', lambda m: f'"Lab{m[1]}"' if m[1] in some else m[0], text)
        for a, b in self.sets.items(): text = text.replace(f'"{a}:"', f'"{b}:"')
        return text

    def theirs(self, text): return re.sub(r"\bLab(?=(?:" + "|".join(sorted(self.classes, key=len, reverse=True)) + r")\b)", "", text) if self.classes else text

    def questions(self, head, sessions, to):
        """Written down for probe.m, all for classes that we have; gives the sessions"""
        some = [s for s in sessions if s["q"] != "const" and (s["c"].split("+")[0] in self.classes)]
        head = {**head, "load": [x for x in head["load"] if not x.endswith("/" + self.name)] + [f"{GUEST}/Lab{self.name}.dylib"]}
        ask.write(to, head, some)
        to.write_text(self.ours(to.read_text()))
        return some


def run(files):
    """[(questions, answers, twin)]: puts our questions to our classes in the macOS machine"""
    probe = PLACE / "probe"
    if not probe.exists() or probe.stat().st_mtime < (HERE / "probe.m").stat().st_mtime:
        subprocess.run(["clang", *FLAGS, "-framework", "Foundation", "-framework", "CoreFoundation", "-o", str(probe), str(HERE / "probe.m")], check=True)
    there = PLACE / "there"
    there.write_text(f"#!/bin/bash\nexec python3 {H}/macos/ask.py {L}/macos/{NAME}/line \"cd /; exec $(printf '%q ' \"$@\") 2>/dev/null\"\n"); there.chmod(0o755)
    mac("sh", f"rm -rf {GUEST}; mkdir -p {GUEST}", check=True)
    mac("put", "-C", str(PLACE), "probe", GUEST, check=True, stdout=subprocess.DEVNULL)
    loads = PLACE / "loads"
    if not loads.exists():
        (PLACE / "loads.c").write_text('#include <dlfcn.h>\n#include <stdio.h>\nint main(int c, char **v) { for (int i = 1; i < c; i++) if (!dlopen(v[i], RTLD_NOW)) printf("%s\\n", dlerror()); return 0; }\n')
        subprocess.run(["clang", *FLAGS[:3], "-o", str(loads), str(PLACE / "loads.c")], check=True)
    mac("put", "-C", str(PLACE), "loads", GUEST, check=True, stdout=subprocess.DEVNULL)
    for t in {id(t): t for _, _, t in files}.values():
        mac("put", "-C", str(t.to), t.library.name, GUEST, check=True, stdout=subprocess.DEVNULL)
        said = mac("sh", f"{GUEST}/loads {GUEST}/{t.library.name}", capture_output=True, text=True).stdout.strip()
        if said: print(f"{t.name}: macOS can't load ours: {said[:400]}", flush=True)
    for q, a, t in files:
        mac("put", "-C", str(q.parent), q.name, GUEST, check=True, stdout=subprocess.DEVNULL)
        subprocess.run([sys.executable, "-B", str(HERE / "drive.py"), f"{GUEST}/probe", str(q), str(a), str(there)], env={**os.environ, "GUEST_FILE": f"{GUEST}/{q.name}", "PARTS": os.environ.get("SIDE_BY_SIDE") or "6"}, stdout=subprocess.DEVNULL)
        if a.exists(): a.write_text(t.theirs(a.read_text()))


def causes_of(sessions, got, fixed):
    """(right, all, {(class, what): [(session, step, macOS, ours)]})"""
    causes = collections.OrderedDict()
    def each(s, k, said, ours, wrong):
        for c, at, x, y in {(c or s["c"], at or s["m"], json.dumps(x, sort_keys=True), json.dumps(y, sort_keys=True)) for c, at, x, y in wrong}: causes.setdefault((c, at), []).append((s, k, x, y))
    return *ask.score(sessions, got, each, fixed), causes


def compare(names, recordings=("learned", "learned/fresh"), new=False):
    fixed, files, asked = ask.immutable(), [], {}
    if new:
        from interface import Interface
        from write import Known
        i = Interface(); known = Known(i)
    for w in names:
        t = Twin(w, os.environ.get("FROM") and Path(os.environ["FROM"], w) or new and PLACE / w / "new")
        if new:
            begin, kinds = time.monotonic(), t.write(i, known)
            print(f"{w}: written in {time.monotonic() - begin:.0f} s: " + ", ".join(f"{v} {k}" for k, v in kinds.most_common()), flush=True)
        elif not os.environ.get("FROM"):
            if not (HERE / f"written/{w}.tar.xz").exists(): print(f"{w}: nothing was written"); continue
            t.unpack()
        if not t.build(): print(f"{w}: doesn't link on macOS: {t.trouble[-600:]}"); continue
        for m, why in list(t.cuts.items())[:6]: print(f"{w}: macOS's compiler refuses {m}: {why[:160]}")
        if t.trouble: print(f"{w}: left out: {len(t.trouble.splitlines())} files, e.g. {t.trouble.splitlines()[0][:200]}")
        if not t.classes: print(f"{w}: no classes of its own"); continue
        for r in recordings:
            if not (HERE / r / f"{w}.jsonl.xz").exists(): continue
            head, sessions = ask.read(HERE / r / f"{w}.jsonl.xz")
            head = {**head, "public": PUBLIC}
            q = t.to / f"{w}.{r.replace('/', '-')}.asked"
            asked[w, r] = t.questions(head, sessions, q), q.with_suffix(".said")
            files.append((q, q.with_suffix(".said"), t))
    run(files)
    total, everything = collections.defaultdict(lambda: [0, 0]), {}
    for (w, r), (sessions, said) in asked.items():
        same, of, causes = causes_of(sessions, ask.heard(said), fixed)
        total[r][0] += same; total[r][1] += of; everything[w, r] = causes
        print(f"{w:28} {r:14} {same:6} of {of:6} answers are macOS's ({100 * same / max(of, 1):5.1f} %), {len(causes)} things are wrong", flush=True)
    for r, (same, of) in total.items(): print(f"{'all':28} {r:14} {same:6} of {of:6} ({100 * same / max(of, 1):.1f} %)")
    return everything


if __name__ == "__main__":
    import lzma
    PUBLIC = lzma.decompress((HERE / "learned/public.txt.xz").read_bytes()).decode().split("\n")
    what, *names = sys.argv[1:] or sys.exit(__doc__)
    if names == ["all"]: names = sorted(f.name.split(".")[0] for f in (HERE / "written").glob("*.tar.xz"))
    begin = time.monotonic()
    if what in ("score", "write"): compare(names, new=what == "write"); print(f"{time.monotonic() - begin:.0f} s")
    elif what == "differs":
        most = int(names[1]) if len(names) > 1 else 20
        for (w, r), causes in compare(names[:1], ("learned/fresh",), bool(os.environ.get("NEW"))).items():
            for (c, at), some in sorted(causes.items(), key=lambda x: -len(x[1]))[:most]:
                s, k, x, y = some[0]
                print(f"{len(some):5} {c} {at}: macOS {x[:150]} | ours {y[:150]}\n        step {k} of {' ; '.join((a.get('sel') or a['do']) + ' ' + json.dumps(a.get('args', ''))[:70] for a in s['steps'][:k + 1])[:330]}")
    else: sys.exit(__doc__)
