"""c, what every detector gets: the source, the apps' needs and the recordings, each read once and only when somebody asks"""
import collections, functools, json, os, pickle, re, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
os.environ.setdefault("LAB", "/nonexistent")
import common, waits, fixed_answers
import seam
import source


def supers_of(job):
    r = seam.Record(job[2]); out = set()
    for c in r.calls:
        if c.kind == "m" and c.who.lstrip("+").startswith("super ") and c.back is not None: out.add((c.who.replace("super ", "").lstrip("+"), ("+" if c.who.startswith("+") else "-") + c.name, tuple(r.chain(c.who.lstrip("+").removeprefix("super ")))))
    return out


class Context:
    def __init__(self, tree, written, cache="/tmp/detect-cache"):
        self.src, self.use, self.hand, self.seen_flags, self.table = source.Source(tree, written, cache), source.Use(), {}, set(), None
        self.cache = Path(cache); self.paths = collections.defaultdict(lambda: ([], []))
        self.of = collections.defaultdict(list)  # class: its methods
        for m in self.src.live: self.paths[m.path][0].append(m); self.of[m.cls].append(m)
        for f in self.src.functions: self.paths[f.path][1].append(f)

    def src_methods(self, path): return self.paths[path][0] if path in self.paths else []
    def src_functions(self, path): return self.paths[path][1] if path in self.paths else []

    def kept(self, name, make):
        """The recordings take half a minute: keep what they gave for this source and these tools"""
        tools = "".join(str(int(p.stat().st_mtime)) for p in (HERE.parent / "waits.py", HERE.parent / "fixed_answers.py", HERE.parent / "common.py")); jobs = len(common.seams())
        f = self.cache / f"{self.src.sign}-{name}-{jobs}-{abs(hash_of(tools))}.json"
        if not f.exists(): f.write_text(json.dumps(make()))
        return json.loads(f.read_text())

    @functools.cached_property
    def box(self):
        """waits.py and fixed_answers.py want tree/ and written/ side by side"""
        d = Path(tempfile.mkdtemp()); (d / "tree").symlink_to(self.src.tree); (d / "written").symlink_to(self.src.written) if self.src.written else (d / "written").mkdir(); return d

    @functools.cached_property
    def waits(self): return self.kept("waits", lambda: waits.measure(self.box, {"above": self.src.above, "methods": {f"{n[0]}[{c} {n[1:]}]": 1 for c, n in self.src.by}}))

    @functools.cached_property
    def fixed(self): return self.kept("fixed", lambda: fixed_answers.measure(self.box, {"above": self.src.above}))

    @functools.cached_property
    def plists(self): return "\n".join(p.read_text(errors="replace") for p in (self.src.tree / "src").glob("*/*/*.plist*") if p.is_file()) + "\n".join(p.read_text(errors="replace") for p in (self.src.tree / "src/frameworks").rglob("*.plist*") if p.is_file())

    @functools.cached_property
    def quoted(self):
        """How often each text stands between quotes in the source"""
        n = collections.Counter()
        for part in common.spread(_quotes, sorted({m.path for m in self.src.methods} | {f.path for f in self.src.functions} | {p for v in self.src.named.values() for p in v}), _at, (str(self.src.tree), str(self.src.written.parent if self.src.written else ""))): n.update(part)
        return n

    @functools.cached_property
    def supers(self):
        def make():
            out = collections.defaultdict(set); jobs = common.seams()
            for (_, app, _), got in zip(jobs, common.spread(supers_of, jobs)):
                for cls, name, chain in got:
                    known = next((k for k in (cls,) + chain if re.match(r"_?(?:NS|UI|CA|WK|AV|SK|PDF|QL|IK|MTK)[A-Z]", k)), None)
                    if known in self.src.above and not self.src.answers(known, name) and not self.src.answers(known, "+" + name[1:]) and (name[1:] in self.src.sent or name[1] != "_"): out[known, name].add(app)
            return [[k[0], k[1], sorted(v)] for k, v in sorted(out.items())]
        return {(a, b): v for a, b, v in self.kept("supers", make)}

    def text(self, path):
        root = self.src.tree if path.startswith("src/") else self.src.written.parent; return (root / path).read_text(errors="replace")

    def headers(self):
        """xnu's own headers for programs"""
        x = self.src.tree / "src/external/xnu"; got = sorted(str(p.relative_to(self.src.tree)) for d in ("bsd/sys", "bsd/netinet", "bsd/netinet6", "osfmk/mach") for p in (x / d).glob("*.h"))
        return [p for p in got if not re.search(r"(?:_internal|_private|_var|kdebug|codesign|dtrace)\w*\.h$", p)]

    def syscalls(self):
        """[(name, number)] of syscalls.master that Darling's table leaves out"""
        x = self.src.tree / "src/external/xnu"; master = x / "bsd/kern/syscalls.master"; table = next(iter(x.glob("darling/src/libsystem_kernel/emulation/**/bsd_syscall_table.c")), None)
        if not master.exists() or not table: return []
        self.table = str(table.relative_to(self.src.tree)); there = {int(n) for n in re.findall(r"\[\s*(\d+)\s*\]\s*=\s*(?!NULL|0\b)", table.read_text(errors="replace"))}; out = {}
        for m in re.finditer(r"^(\d+)\s+\w+\s+\w+\s+\{\s*[\w ]+?[\s*]+(\w+)\s*\(([^\n]*)", master.read_text(errors="replace"), re.M):
            if int(m[1]) not in there and m[2] not in ("nosys", "enosys", "invalid") and "NO_SYSCALL_STUB" not in m[3]: out[int(m[1])] = m[2]
        return [(n, k) for k, n in sorted(out.items())]


def hash_of(s): return int.from_bytes(__import__("hashlib").sha256(s.encode()).digest()[:6], "big")


ROOTS = []
def _at(*roots): ROOTS[:] = roots
def _quotes(path): return collections.Counter(re.findall(r'"([^"\\\n]{3,80})"', (Path(ROOTS[0] if path.startswith("src/") else ROOTS[1]) / path).read_text(errors="replace")))
