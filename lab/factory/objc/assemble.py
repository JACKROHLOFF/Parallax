#!/usr/bin/env python3
"""assemble.py FRAMEWORK...: Objective-C frameworks for Darling out of macOS's public names and macOS's recorded answers, in one go (in the lab): written (source.py, write.py), repaired until every file compiles
against Darling's own headers, linked, laid into PARTS (or LAB/parts-dev), and held against macOS: the same questions that macOS answered are put to Darling (ask.py here).

Two cases, told apart by itself:  new        Darling has nothing of it: the whole framework is written
                                  filled in  Darling has a library: only the classes, constants and functions are written that it lacks or that are empty shells, and linked together with its own objects. No name that it had may be lost
Shells that Darling has in another library than the header says (IKPictureTaker of Quartz: in ImageKit) are written into that one, as FRAMEWORK.LIBRARY.
What the compiler or the linker refuses is taken back, method by method, and stands in the report as an edge, so that the rest gets built in any case. What a person has to write goes to edges/FRAMEWORK/CLASS.m.
LAB/factory/objc/FRAMEWORK gets the folder of sources as it belongs into Darling's src/frameworks, fixes.json (what the repairs found out; FRESH=1 begins anew) and report.json.
"all" are all that macOS has a public Objective-C interface of. Several go side by side (AT_ONCE=4), each after those that its headers speak of.
assemble.py save FRAMEWORK...    puts what was written into written/FRAMEWORK.tar.xz, for the repository
assemble.py again FRAMEWORK...   builds and lays down what is saved there ("again all": everything): nothing of macOS's is needed for that, so that it works without a Mac, and with ARCH=x86_64. What Darling has got itself since then is left out
assemble.py again stale          only those that Darling's own build has laid down over ours in the meantime (cloud/lay.sh calls this), and then every library that lost its Swift half that way
assemble.py relink stale|all|X   only links again what the tools here wrote for a library, from the objects that are there
ERRORS=1 tells every error of the headers. DRY=1: up to linking, nothing is laid down; ASK=0: Darling isn't asked; JOBS=n: compilers at a time; PLAN=1 only says what would be written.
  assemble.py draft FRAMEWORK...|all     what the rules (explain.py, write.py) would write now, without building: a minute for all frameworks. For work on the rules.
  assemble.py again FRAMEWORK...|all|stale    builds what is saved in written/; save FRAMEWORK...|all saves it; relink all|stale|LIBRARY puts the parts of a library together again."""
import collections, contextlib, hashlib, io, json, lzma, multiprocessing, os, re, shlex, subprocess, sys, tarfile, time, traceback
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path[:0] = [str(HERE), str(HERE.parent)]
import halves
import names as library
import refusals
from have import All
from interface import HEADS, Interface, getter, setter
from meta import classes as tables
from source import Source
from write import NO_WRITE, OUT, Known
sys.path.append(str(HERE.parent / "swift"))
import build as swift  # its knowledge of Darling's build, and its linker (after our own modules: it has an ask.py too)

LAB, ARCH, BUILD, PARTS, SHARE = swift.LAB, swift.ARCH, swift.BUILD, swift.PARTS, HEADS.parent
WORK = LAB / "factory/objc"
JOBS, AT_ONCE = int(os.environ.get("JOBS") or min(10, os.cpu_count())), int(os.environ.get("AT_ONCE") or 4)
INCLUDE = LAB / "src/darling-work/framework-include"
MERGED = WORK / "include"  # the generated headers of every framework that is done and that Darling has nothing of, for those that come after it
WRITTEN = HERE / "written"  # what was written, as it goes into the repository
Stop = swift.Stop


@lru_cache(None)
def compile_words():
    """How the build compiles an ordinary Objective-C file of a framework"""
    text = (BUILD / "build.ninja").read_text()
    m = re.search(r"^build src/frameworks/StoreKit/CMakeFiles/StoreKit(?:_obj)?\.dir/src/SKPayment\.m\.o:[^\n]*\n((?:  [^\n]*\n)*)", text, re.M)
    values = dict(re.findall(r"^  (\w+) = (.*)$", m[1], re.M))
    if ready := re.findall(rf"^build (stub-pch/\S*{ARCH}-\w+)(?: [^:\n]*)?:", text, re.M):  # Foundation's headers, compiled beforehand: as they are now
        subprocess.run([str(swift.NINJA_PROGRAM), "-C", str(BUILD), "-f", "lab.ninja", *ready], capture_output=True)
    words = shlex.split(" ".join(values[k] for k in ("DEFINES", "INCLUDES", "FLAGS")).replace("$$", "$"))
    out, skip = [], False
    for w in words:
        if "frameworks/StoreKit" in w: continue
        out.append(w)
    return [str(BUILD.parent / "devbuild.tools/shim/clang"), *out]


@lru_cache(None)
def exports():
    """{framework or library: (install name, version, {names that macOS's library exports, classes as _OBJC_CLASS_$_X})}, out of the SDK's lists of names"""
    cache, files = WORK / f"exports-{ARCH}.json", sorted((SHARE / "tbd").glob("*.tbd"))
    stamp = [len(files), max(f.stat().st_mtime_ns for f in files)]
    if cache.exists() and (old := json.loads(cache.read_text()))["stamp"] == stamp: return {k: (a, b, set(c)) for k, (a, b, c) in old["said"].items()}
    target, out = {"arm64": "arm64e-macos", "x86_64": "x86_64-macos"}[ARCH], {}
    for f in files:
        text = f.read_text(errors="replace").split("\n--- ")[0]
        names = set()
        for part in re.split(r"\n  - targets:", text[text.index("\nexports:"):] if "\nexports:" in text else "")[1:]:
            if target not in part.split("]")[0]: continue
            for kind, block in re.findall(r"([\w-]+):\s*\[(.*?)\]", part, re.S):
                for a, b in re.findall(r"'([^']+)'|([^\s,']+)", block):
                    n = a or b
                    if kind in ("symbols", "weak-symbols"): names.add(n)
                    elif kind == "objc-classes": names |= {"_OBJC_CLASS_$_" + n, "_OBJC_METACLASS_$_" + n}
        out[f.stem] = (re.search(r"install-name:\s*'?([^'\s]+)", text)[1], (re.search(r"current-version:\s*([\d.]+)", text) or [0, "1.0.0"])[1], names)
    WORK.mkdir(parents=True, exist_ok=True)
    cache.write_text(json.dumps({"stamp": stamp, "said": {k: (a, b, sorted(c)) for k, (a, b, c) in out.items()}}))
    return out


def plain_link(install, version="1.0.0"):
    """How the build links a library, without what is in it"""
    command, skip = [], False
    # Where a framework has a Swift part, its Objective-C part is linked for each architecture first.
    target = "src/frameworks/StoreKit/StoreKit"
    if re.search(rf"^build {target}_{ARCH}[ :]", swift.NINJA, re.M): target += f"_{ARCH}"
    for w in swift.commands(target):
        if skip: skip = False
        elif w == "-o": skip = True
        elif w.startswith("-Wl,-dylib_install_name,"): command.append(f"-Wl,-dylib_install_name,{install}")
        elif w.startswith("-Wl,-current_version,"): command.append(f"-Wl,-current_version,{version}")
        elif not w.startswith("src/"): command.append(w)
    return command


def stub(install, names):
    """An empty library that has these names and stands for the one of that install path"""
    text = ".data\n" + "".join(f'.globl "{n}"\n"{n}":\n' for n in sorted(names)) + ".quad 0\n"
    at = WORK / "../stubs" / hashlib.sha1(f"{ARCH} {install} {text}".encode()).hexdigest()[:16]
    out = at.resolve().with_suffix(".dylib")
    if not out.exists():
        out.parent.mkdir(exist_ok=True); (source := out.with_suffix(f".{os.getpid()}.s")).write_text(text)
        new = out.with_suffix(f".{os.getpid()}.new")
        done = subprocess.run([*plain_link(install), str(source), "-o", str(new)], capture_output=True, text=True, cwd=BUILD)
        source.unlink()
        if done.returncode: raise Stop(f"no stand-in for {install}:\n{done.stderr[-800:]}")
        new.replace(out)
    return out


@lru_cache(None)
def everything(): return Interface()


@lru_cache(None)
def answers(): return Known(everything())


def original(home, edge):
    """The file that Darling's own sources make of a library: the build's, or the nightly's"""
    return next((p for p in ([BUILD / edge[0]] if edge else []) + [library.NIGHTLY / (home or "").lstrip("/")] if home and p.is_file()), None)


@lru_cache(None)
def defined_in(target):
    """{object of a target of Darling's build: the names it defines for others}"""
    edge = [w for w in swift.commands(target) if w.endswith((".o", ".a"))]
    swift.built(edge)
    out = {}
    with ThreadPoolExecutor(8) as pool:
        for w, names in zip(edge, pool.map(lambda w: set(library.exports(BUILD / w, ARCH)), edge)): out[w] = {n for n in names if not n.endswith(":")}
    return out


@lru_cache(None)
def declared():
    """{name of a type, "struct X", class or protocol: the header of Darling's that declares it}. macOS declares some in other headers than Darling (CoreAudioTypes, _LocationEssentials)"""
    out, public = {}, everything().headers
    for folder in [*sorted(INCLUDE.iterdir()), *sorted(MERGED.glob("*"))]:
        for f in sorted(folder.rglob("*.h")) if folder.is_dir() else []:
            try: text = re.sub(r"//[^\n]*|/\*.*?\*/", " ", f.read_text(errors="replace"), flags=re.S)
            except OSError: continue
            name = f"{folder.name}/{f.relative_to(folder)}"
            if name not in public: continue  # macOS doesn't have this header: something of Darling's own
            found = {f"{a} {b}" for a, b in re.findall(r"\b(struct|union|enum)\s+(?:__attribute__\(\([^)]*\)\)\s*)?(\w+)\s*(?::\s*\w+\s*)?\{", text)}
            found |= set(re.findall(r"^\s*typedef\b[^;{}()]*?\b(\w+)\s*;", text, re.M)) | set(re.findall(r"\}\s*(\w+)\s*;", text)) | set(re.findall(r"\btypedef\b[^;{}]*?\(\s*[\^*]\s*(\w+)\s*\)\s*\(", text))
            found |= {b for _, b in re.findall(r"typedef\s+(?:NS|CF)_(ENUM|OPTIONS|CLOSED_ENUM|ERROR_ENUM)\s*\([^,()]+,\s*(\w+)\s*\)", text)}
            found |= {"class " + n for n in re.findall(r"^\s*@interface\s+(\w+)\s*(?:<[^>{}]*>\s*)?[:\n]", text, re.M)} | {"protocol " + n for n in re.findall(r"^\s*@protocol\s+(\w+)\s*(?:<[^;]*>)?\s*$", text, re.M)}
            for n in found:
                old = out.get(n)
                if not old or (folder.name in ("CoreFoundation", "Foundation", "AppKit"), -len(name)) > (old.split("/")[0] in ("CoreFoundation", "Foundation", "AppKit"), -len(old)): out[n] = name
    return out


class Assembly:
    def __init__(self, name, install=None, classes=()):  # with an install path: only these classes of the framework, into that library of Darling's
        self.name, self.begin, self.now, self.classes, self.apart = name, time.monotonic(), set(), list(classes), {}
        self.framework, _, self.part = name.partition(".")
        self.folder = WORK / name
        self.install, self.version, self.public = exports().get(self.framework) or (f"/System/Library/Frameworks/{name}.framework/Versions/A/{name}", "1.0.0", set())
        if install: self.install = install
        self.i = everything()
        self.report = {"framework": name, "refused": {}}

    def say(self, *w): print(f"{self.name}:", *w, flush=True)

    # ---- what there is, what is to be written

    def base(self):
        """What Darling has by itself: (the library's path in Darling, its classes, the libraries as they are now)"""
        where = library.index(ARCH)
        home = library.real(self.install, where)
        self.edge = swift.link_edge(home) if home else None
        built = self.built = original(home, self.edge)
        tabled = tables(built, ARCH) if built else {}  # as Darling's sources make it: what an earlier run laid down counts as missing
        instead = {home: tabled} if home else {}
        for f in WORK.glob(f"{self.framework}.*/about.json"):  # what an earlier run wrote into other libraries for this framework
            other = library.real(json.loads(f.read_text())["install"], where)
            if other and other != home and (b := original(other, swift.link_edge(other))): instead[other] = tables(b, ARCH)
        self.had = All(ARCH, instead)
        return home if built else None, tabled, where  # without a home: only an earlier run made it

    def plan(self):
        i = self.i
        home, tabled, where = self.base()
        there = self.had
        if self.part:
            if not home or not self.edge: raise Stop(f"Darling has {self.install}, and its build doesn't say how it is made")
            self.existing, self.exported, self.variables, self.only = True, set(), {}, [c for c in self.classes if there.empty(c)]
            self.report["before"] = {"shell": len(self.only)}
            self.say(f"{len(self.only)} empty shells of {self.framework} are here")
            return bool(self.only)
        exported = {n.removeprefix("_") for n in self.public}
        mine = [n for n, c in i.classes.items() if c["by"] == self.framework and not c.get("bad") and "adds" not in c]
        # A class can be in another library than its header says: the names tell. What another framework's list has isn't written here
        elsewhere = {n for n in mine if "OBJC_CLASS_$_" + n not in exported and any("_OBJC_CLASS_$_" + n in e[2] for k, e in exports().items() if k != self.framework and "/PrivateFrameworks/" not in e[0])}
        state = lambda c: "missing" if c not in there.home else "shell" if there.empty(c) else "real"
        self.states = {c: state(c) for c in mine if c not in elsewhere}
        for c in [c for c, s in self.states.items() if s == "shell" and there.home[c] != home and swift.link_edge(there.home[c])]:
            self.apart.setdefault(there.home[c], []).append(c); del self.states[c]
        real = [c for c, s in self.states.items() if s == "real"]
        self.existing = bool(home) and bool(self.edge)  # there can be more in it than its classes: CoreMIDI's functions
        if home and not self.edge: raise Stop(f"Darling has {home}, and its build doesn't say how it is made")
        self.only = [c for c, s in self.states.items() if s != "real"]
        names = {n for p in where.values() for n in p[1]} if self.existing else set()
        if self.existing:
            own = swift.original(home) | swift.inside(self.edge[0])
            self.exported = {n.removeprefix("_") for n in self.public if n not in own}
        else: self.exported = exported
        added = i.additions(self.framework)
        lost = [a for a in added if i.classes[a]["adds"] not in there.home]
        for a in lost: self.report["refused"][a] = f"Darling has no class {i.classes[a]['adds']}"
        for a in added: i.classes[a]["has"] = i.lacks(a, lambda sign, sel, c=i.classes[a]["adds"]: there.there(c, sign, sel))
        added = [a for a in added if a not in lost and i.classes[a]["has"]]
        lacks, idle = {}, collections.defaultdict(dict)
        def answers_(c, sign, sel):
            if not there.there(c, sign, sel): return False
            if (how := there.idles(c, sign, sel)) and not os.environ.get("NO_IDLE"): idle[c][sign + sel] = how; return False
            return True
        for c in real:  # what Darling's own classes don't answer, or only in name
            some = [m for m in i.lacks(c, lambda sign, sel, c=c: answers_(c, sign, sel)) if not NO_WRITE.match(getter(m) if m["k"] == "p" else m["n"])]
            if some: lacks[c] = some
        self.variables = {c: dict(x["has"]) for c, x in tabled.items() if x.get("has")}
        self.only += i.filled(self.framework, lacks)
        for c in lacks: i.classes[f"{c}+{self.framework}"]["idle"] = idle[c]  # Darling has these, and they do nothing: what we write must know better
        self.only += added
        count = collections.Counter(self.states.values())
        functions = [n for n, f in i.functions.items() if f["by"] == self.framework and n in self.exported]
        variables = [n for n, v in i.vars.items() if v["by"] == self.framework and n in self.exported]
        self.report["before"] = {**count, "functions": len(functions), "constants": len(variables), "methods": sum(map(len, lacks.values()))}
        self.say(f"{'filled in' if self.existing else 'new'}: {count['real']} classes are there, {count['shell']} are empty shells, {count['missing']} missing; {len(lacks)} lack {sum(map(len, lacks.values())) - sum(map(len, idle.values()))} methods or have them in name only ({sum(map(len, idle.values()))}); {len(functions)} functions and {len(variables)} constants to write; {len(added)} additions to others' classes")
        return bool(self.only or functions or variables)

    # ---- compiling, with repairs

    def run(self, words):
        return subprocess.run(words, capture_output=True, text=True, errors="replace", cwd=BUILD)

    def words(self):
        """The compiler's words; headers: this framework's own, then Darling's, then those of the frameworks that only the factory has"""
        MERGED.mkdir(parents=True, exist_ok=True)
        first, *rest = compile_words()
        if self.framework in self.STAY and "-include" in rest: k = rest.index("-include"); rest = rest[:k] + rest[k + 2:]  # its own headers aren't there beforehand
        # Foundation's header has it since December 24, 2026 (guarded, so that both agree); a lab that was built before doesn't.
        closed = MERGED.parent / "closed-enum.h"
        text = "#ifndef NS_CLOSED_ENUM\n#define NS_CLOSED_ENUM(_type, _name) enum __attribute__((enum_extensibility(closed))) _name : _type _name; enum _name : _type\n#endif\n"
        if not closed.exists() or closed.read_text() != text: closed.write_text(text)
        return [first, "-include", str(closed), "-I", str(self.folder / "include"), "-I", str(self.folder / "src"), *rest, "-idirafter", str(MERGED), *(("-idirafter", str(INCLUDE / self.framework)) if self.framework in self.STAY else ()), "-Wno-objc-property-implementation", "-Wno-incomplete-implementation", "-Wno-protocol", "-ferror-limit=0", "-fno-caret-diagnostics", "-fno-color-diagnostics"]

    def there(self, header):
        top, _, rest = header.partition("/")
        if not rest: return any((Path(w) / header).exists() for w in self.include_paths())
        return (INCLUDE / header).exists() or top != self.framework and (MERGED / header).exists() or any((Path(w) / header).exists() for w in self.include_paths())

    @staticmethod
    @lru_cache(None)
    def include_paths():
        w = compile_words()
        out = [b for a, b in zip(w, w[1:]) if a in ("-I", "-isystem", "-idirafter")] + [x[2:] for x in w if x.startswith("-I") and len(x) > 2]
        return [p if p.startswith("/") else str(BUILD / p) for p in out]

    def put(self, files):
        """Writes the files that changed, and takes away those that are no longer there"""
        for p, x in files.items():
            f = self.folder / p
            f.parent.mkdir(parents=True, exist_ok=True)
            if not f.exists() or f.read_text() != x: f.write_text(x)
        for f in [*self.folder.glob("include/**/*.h"), *self.folder.glob("src/*.[mh]")]:
            if str(f.relative_to(self.folder)) not in files: f.unlink()

    def rightly(self, path, x):
        """A method that macOS refused whatever we made up isn't one that always raises (refusals.py)"""
        if not path.endswith(".m"): return x
        x, changed = refusals.mended(x, Path(path).stem.partition("+")[0])
        for name in changed: self.report["refused"][name] = "macOS was only asked with values that it refuses"
        return x

    ERROR = re.compile(r"^([^\s:][^:\n]*):(\d+):(\d+): (?:fatal )?error: (.*)$", re.M)

    def errors(self, said): return [(os.path.normpath(BUILD / f), int(l), int(c), m) for f, l, c, m in self.ERROR.findall(said)]

    # Frameworks whose headers in Darling have what a list of declarations doesn't tell (macros, functions in headers): only what they lack is added. Foundation.h brings most of them, and is compiled beforehand
    STAY = {"Foundation", "CoreFoundation", "Security", "CFNetwork", "CoreServices", "CoreGraphics", "CoreText", "ApplicationServices", "IOKit"}

    def stay(self):
        """Which headers of Darling's stay, and what they lack: the compiler says, name by name"""
        s = self.source
        writes = set(s.only or ())
        for p in s.files:
            f = INCLUDE / p
            if not f.exists(): continue
            classes = [d["n"] for d in s.decls if d["in"] == p and d["k"] == "class"]
            if not classes or set(classes) - writes: s.stays[p] = f.read_text(errors="replace")
        lines, whose = [f"#import <{p}>" for p in s.stays], {}
        def ask(key, line): whose[len(lines) + 1] = key; lines.append(line)
        for k, d in enumerate(d for d in s.decls if d["in"] in s.stays and d["n"]):
            n = d["n"]
            if d["k"] == "class": ask(("class", n), f"@interface {n} (Asked{k}) @end")
            elif d["k"] == "protocol": ask(("protocol", n), f"@interface NSObject (Asked{k}) <{n}> @end")
            elif d["k"] in ("function", "var"): ask(("name", n), f"__typeof__({n}) *asked{k}(void);")
            elif d["k"] != "category": ask(("type", n), f"typedef {'' if n in s.i.typedefs else {'enum': 'enum '}.get(d['k'], d['k'] + ' ')}{n} Asked{k};")
        known = lambda t: f"*({s.shown(t)[0]} *)0"
        for n in (n for n in s.only or () if n.endswith("+" + self.framework) and s.i.classes[n].get("own")):  # what our methods add to a class: does its header speak of them already?
            c = s.i.classes[n]["adds"]
            for m in s.i.classes[n]["has"] if s.i.classes[n]["in"] in s.stays else ():
                call = m["n"] if not m.get("args") else " ".join(f"{p}: {known(a[0])}" for p, a in zip(m["n"].split(":"), m["args"]))
                ask(("member", c, m["k"], m["n"]), f"static void asked_{len(lines)}({c} *x) {{ {f'(void)x.{getter(m)}' if m['k'] == 'p' and 'class' not in m['is'] else f'[{c} {getter(m)}]' if m['k'] == 'p' else f'[x {call}]' if m['k'] == '-' else f'[{c} {call}]'}; }}")
        for k, x in enumerate(x for d in s.decls if d["in"] in s.stays and d["k"] == "enum" for x in d["has"]): ask(("case", x[0]), f"__typeof__({x[0]}) *askedCase{k}(void);")
        probe = self.folder / "stays.m"
        probe.write_text("\n".join(lines) + "\n")
        words = self.words()
        k = words.index(str(self.folder / "include"))
        done = self.run([*words[:k - 1], *words[k + 1:], "-Werror=objc-method-access", "-fsyntax-only", str(probe)])  # without what we wrote before
        (self.folder / "stays.txt").write_text(done.stderr)
        s.lacks = {whose[l] for f, l, c, m in self.errors(done.stderr) if f == str(probe) and l in whose}
        self.say(f"{len(s.stays)} headers stay as Darling has them; they lack {len(s.lacks)} names")

    def headers(self):
        """Compiles the headers by themselves until nothing is wrong with them"""
        s, tries, last = self.source, 0, None
        while True:
            tries += 1
            files = s.write()
            self.put(files)
            probe = self.folder / "headers.m"
            probe.write_text("".join(f"#import <{p}>\n" for p in s.files if f"include/{p}" in files))
            done = self.run([*self.words(), "-fsyntax-only", str(probe)])
            errors = self.errors(done.stderr)
            for stack in re.findall(r"((?:In file included from .*\n)+)/[^\n]*file not found", done.stderr):  # a header of somebody else that needs what isn't there: ours does without it
                for f, l in reversed(re.findall(r"from ([^:\n]+):(\d+)", stack)):
                    if f.startswith(str(self.folder / "include") + "/"): self.mend(f, int(l), 1, "it needs a header that isn't there", gently=False); break
            if not errors:
                if done.returncode: raise Stop("the compiler gave up on the headers:\n" + done.stderr[-1500:])
                return tries
            if os.environ.get("ERRORS"):
                for f, l, c, m in errors: self.say(f"{tries}: {f.split('/include/')[-1]}:{l}:{c}: {m[:200]} | {Path(f).read_text(errors='replace').split(chr(10))[l - 1].strip()[:160]}")
            before = {k: len(v) for k, v in s.fixes.items()}
            self.now = set()
            for e in errors: self.mend(*e)  # causes first: what else is wrong may only follow from them (an unknown name counts as a class from there on)
            if {k: len(v) for k, v in s.fixes.items()} == before:
                for e in errors: self.mend(*e, gently=False)  # what no rule knows goes
                if {k: len(v) for k, v in s.fixes.items()} == before: raise Stop("no idea for these errors in the headers:\n" + "\n".join(f"{Path(f).name}:{l}:{c}: {m}" for f, l, c, m in errors[:12]))
            if tries > 60: raise Stop("the headers are still wrong after 60 rounds:\n" + "\n".join(f"{Path(f).name}:{l}:{c}: {m}" for f, l, c, m in errors[:12]))

    TWICE = r"(?:redefinition of|typedef redefinition with different types \('[^']*'(?: \(aka '[^']*'\))? vs) (?:enumerator )?'(?:struct |enum |union )?(\w+)'"

    def undefine(self, name, file=None):
        """A header of Darling's does have what we wrote out: that one is brought in"""
        s, i = self.source, self.source.i
        tag = lambda n: i.real(n).removeprefix("struct ").removeprefix("union ").removeprefix("enum ")
        ours = {n for n in s.fixes["define"] if name in (n, tag(n)) or n in i.enums and any(x[0] == name for x in i.enums[n]["has"])}
        home = declared().get(name) or declared().get("struct " + name)
        if file and not home: home = next((f"{d.name}/{Path(file).name}" for d in INCLUDE.iterdir() if (d / Path(file).name).exists() and os.path.realpath(d / Path(file).name) == os.path.realpath(file)), None)
        for n in ours if home else ():
            s.fixes["define"].discard(n)
            s.fixes["bring"] |= {(p, home) for p in s.files if p.startswith(self.framework + "/") and (f := self.folder / "include" / p).exists() and re.search(rf"\b{n}\b", f.read_text())}
        return bool(ours and home)

    def leads(self, a, b):
        """Does one of our headers import another, directly or through others?"""
        s, seen, left = self.source, {a}, [a]
        while left:
            p = left.pop()
            for x in [*s.files.get(p, ()), *(h for q, h in s.fixes["bring"] if q == p)]:
                if x == b: return True
                if x in s.files and x not in seen: seen.add(x); left.append(x)
        return False

    def mend(self, file, line, column, message, gently=True):
        s = self.source
        root = str(self.folder / "include") + "/"
        if not file.startswith(root):
            if m := re.match(r"'([\w/.+-]+)' file not found", message): s.fixes["import"].add(m[1])
            if m := re.match(self.TWICE, message): self.undefine(m[1], file)
            return
        path = file.removeprefix(root)
        text = (self.folder / "include" / path).read_text().split("\n")
        owner = s.owners[path][line - 1] if line <= len(s.owners.get(path, ())) else None
        word = (re.match(r"\w+", text[line - 1][column - 1:]) or [""])[0]
        i = s.i
        def bring(home, n=None):
            if not home or home == path: return False
            if (path, home) in s.fixes["bring"]: return (path, home, "just now") in self.now
            if n and self.leads(home, path): s.fixes["early"].add((path, n)); return True  # that header needs this one
            s.fixes["bring"].add((path, home)); self.now.add((path, home, "just now")); return True
        def unknown(n):
            """Our own, in a header that isn't there yet at this point; or somebody else's: in a header of Darling's, a class to be announced, or nowhere, so that it is written out"""
            if (path, n) in self.now or n in self.now: return True  # one step a round: whether that was enough, the compiler has to say
            self.now.add((path, n))
            there, own = declared(), next((x[n] for x in (i.typedefs, i.enums, i.structs) if n in x), None)
            adopts = re.match(rf"\s*@(?:interface|protocol)\b.*<[^>]*\b{n}\b", text[line - 1])
            if own and own["by"] == self.framework:
                if (path, n) not in s.fixes["early"] and bring(own["in"], n): return True
            elif n in i.classes or n in i.protocols:
                home = there.get(("class " if n in i.classes else "protocol ") + n)
                if n not in s.fixes["ahead"] and not adopts: s.fixes["ahead"].add(n)
                elif bring(None if home and home.startswith(self.framework + "/") else home): return True
                elif adopts: s.fixes["protocol"].add(n)
                else: s.fixes["type"].add(n)
                self.now.add(n)
                return True
            else:
                home = there.get(n) or n in i.structs and there.get("struct " + n) or own and self.there(own["in"]) and own["in"]
                if not (home and home.startswith(self.framework + "/")) and bring(home): return True
                if own and n not in s.fixes["define"]: s.fixes["define"].add(n); self.now.add(n); return True
            self.now.add(n)
            if i.real(n) != n and n not in s.fixes["type"]: s.fixes["type"].add(n)
            elif not own and re.fullmatch(r"[A-Z]\w+", n) and re.search(rf"\b{n}\b ?\*|<[^>]*\b{n}\b", text[line - 1]) and n not in s.fixes["ahead"]: s.fixes["ahead"].add(n)
            else: return False
            return True
        if gently:
            if m := re.match(r"'([\w/.+-]+)' file not found", message): s.fixes["bring"] -= {(p, h) for p, h in s.fixes["bring"] if h == m[1]}; return s.fixes["import"].add(m[1])
            if m := re.match(r"property '\w+' attempting to use instance variable '(\w+)' declared in super class", message): return s.fixes["ivar"].add((Path(file).stem, m[1]))
            if m := re.match(r"duplicate member '(\w+)'", message):
                if owner and owner[0] == "class": return s.fixes["ivar"].add((owner[1], m[1]))
            if m := re.match(r"(?:unknown type name|use of undeclared identifier|no type or protocol named) '(\w+)'", message):
                if unknown(m[1]): return
            if m := re.match(r"(?:field has incomplete type|must use 'struct' tag to refer to type) '(?:struct )?(\w+)'", message):
                if unknown(m[1]): return
            if m := re.match(r"cannot find protocol declaration for '(\w+)'", message):
                home = next((h for h in (i.protocols.get(m[1], {}).get("in"), declared().get("protocol " + m[1])) if h and self.there(h) and h != path), None)
                return bring(home) or s.fixes["protocol"].add(m[1])
            if m := re.match(r"(?:cannot find interface declaration for|attempting to use the forward class|cannot define category for undefined class) '(\w+)'", message):
                home = next((h for h in (i.classes.get(m[1], {}).get("in"), declared().get("class " + m[1])) if h and (self.there(h) or h in s.files) and h != path), None)
                if home in s.files and path in s.files[home] and (home, path) not in s.fixes["late"]: return s.fixes["late"].add((home, path))
                return bring(home) or s.fixes["class"].add(m[1])
            if m := re.match(r"type arguments cannot be applied to non-parameterized class '(\w+)'", message): return s.fixes["params"].add(m[1])
            if message.startswith(("expected a type", "expected ')'")) and word and unknown(word): return
            if (m := re.match(r"typedef (?:const )?(\w+) ?\*? ?\([\^*]", text[line - 1])) and re.match(r"unexpected type name|expected identifier|expected parameter|type specifier missing|function cannot return function type|block pointer to non-function", message) and unknown(m[1]): return  # what a block gives isn't known: the compiler takes that for the new name
            if message.startswith(("unexpected type name", "expected identifier")) and (m := re.search(r"\((?:const )?(\w+)[^()]*$", text[line - 1][:column - 1])) and unknown(m[1]): return  # nor what it gets first: "(a, b)" are names then
            return
        if m := re.match(self.TWICE, message):
            if self.undefine(m[1]): return
        if owner and owner[0] == "import": s.fixes["import"].add(owner[1])
        elif owner:
            s.fixes["drop"].add(owner)
            self.report.setdefault("declarations left out", {})[" ".join(owner)] = f"{message[:200]} | {text[line - 1].strip()[:200]}"

    def refuse(self, cls, method, why):
        self.source.w.refused.setdefault((cls, method), []).append(why)
        self.report["refused"][f"{method[0]}[{cls} {method[1:]}]"] = why

    @staticmethod
    def method_at(lines, n):
        """The method that a line of a source belongs to"""
        while n >= 0 and not re.match(r"[-+] ?\(", lines[n]):
            if lines[n].startswith("}") : return None
            n -= 1
        if n < 0: return None
        line, deep, e = lines[n], 0, lines[n].index("(")
        while e < len(line):
            deep += (line[e] == "(") - (line[e] == ")"); e += 1
            if not deep: break
        rest = line[e:]
        flat, deep = "", 0
        for c in rest:
            deep += (c == "(") - (c == ")")
            if not deep and c != ")" or c == "(" and deep == 1: flat += c
        labels = re.findall(r"(\w*):\(", flat)
        return line[0] + ("".join(l + ":" for l in labels) if labels else re.match(r"\s*(\w+)", rest)[1])

    def one(self, p, x, words):
        """Compiles one source; if neither it nor a header that it reads has changed since the last time, the object of that time does"""
        out = self.folder / "objects" / (Path(p).stem + ".o"); note, reads = out.with_suffix(".from"), out.with_suffix(".d")
        def stamp(f): s = os.stat(BUILD / f); return [s.st_mtime_ns, s.st_size]
        made = hashlib.sha1("\0".join([*words, x]).encode()).hexdigest()
        try:
            said = json.loads(note.read_text())
            if out.exists() and said["of"] == made and all(stamp(f) == s for f, s in said["with"].items()): return p, subprocess.CompletedProcess([], 0, "", "")
        except (OSError, ValueError): pass
        note.unlink(missing_ok=True)
        r = self.run([*words, "-MD", "-MF", str(reads), "-c", str(self.folder / p), "-o", str(out)])
        if not r.returncode and reads.exists(): note.write_text(json.dumps({"of": made, "with": {f: stamp(f) for f in re.split(r"(?<!\\)\s+", reads.read_text().partition(":")[2].replace("\\\n", " ")) if f}}))
        reads.unlink(missing_ok=True)
        return p, r

    def compile(self):
        """Compiles all sources; what the compiler refuses is taken back"""
        s = self.source
        objects = self.folder / "objects"
        objects.mkdir(exist_ok=True)
        done_with = {}
        for n in range(12):
            files = {p: self.rightly(p, x) for p, x in s.write().items()}
            self.put(files)
            stamp = hash(tuple(sorted((p, x) for p, x in files.items() if p.endswith(".h"))))
            todo, words = [p for p in files if p.endswith(".m") and done_with.get(p) != (stamp, files[p])], self.words()
            with ThreadPoolExecutor(JOBS) as pool: got = list(pool.map(lambda p: self.one(p, files[p], words), todo))
            wrong, known = 0, len(self.report["refused"]) + sum(map(len, s.fixes.values())) + len(s.w.refused)
            for p, r in got:
                if not r.returncode:
                    done_with[p] = (stamp, files[p]); continue
                lines, cls = files[p].split("\n"), Path(p).stem
                for f, l, c, m in self.errors(r.stderr):
                    wrong += 1
                    if f != str(self.folder / p):
                        size = sum(map(len, s.fixes.values())); self.mend(f, int(l), int(c), m)
                        if sum(map(len, s.fixes.values())) == size: self.mend(f, int(l), int(c), m, gently=False)
                        continue
                    if x := re.match(r"property '\w+' attempting to use instance variable '(\w+)' declared in super class", m): s.fixes["ivar"].add((cls, x[1]))
                    elif method := self.method_at(lines, int(l) - 1): self.refuse(cls, method, m[:200])
                    elif p == f"src/{self.framework}.m": self.drop_constant(lines, int(l) - 1, m)
                    elif m.startswith("cannot find interface declaration for") and cls in (s.only or ()): s.only.remove(cls); self.report["refused"][cls] = m[:200]
                    elif x := re.match(r"@synthesize (\w+)", lines[int(l) - 1]): s.w.bare = getattr(s.w, "bare", set()) | {(cls, x[1])}; self.report["refused"][f"{cls}.{x[1]}"] = m[:200]
                    else: self.report["refused"][f"{cls} line {l}"] = m[:200]
                if not self.ERROR.search(r.stderr): raise Stop(f"the compiler gave up on {p}:\n" + r.stderr[-1500:])
            if not wrong: break
            self.say(f"round {n + 1}: {wrong} errors in {sum(bool(r.returncode) for _, r in got)} files, {len(self.report['refused'])} things taken back")
        else: raise Stop("the sources still don't compile:\n" + "\n".join(m[0] for m in self.ERROR.finditer("\n".join(r.stderr for _, r in got)))[:1500])
        self.files = files
        self.objects = [objects / (Path(p).stem + ".o") for p in files if p.endswith(".m")]
        for o in objects.glob("*.o"):
            if o not in self.objects: o.unlink(); o.with_suffix(".from").unlink(missing_ok=True)

    def drop_constant(self, lines, n, why):
        while n > 0 and not re.match(r"[A-Za-z]", lines[n]): n -= 1
        if m := re.search(r"(\w+)(?:\[\d*\])? = |\b(\w+)\(", lines[n]):
            self.source.dropped.add(m[1] or m[2]); self.report["refused"][m[1] or m[2]] = why[:200]

    # ---- linking and laying down

    def nm(self, *how): return {n for n in subprocess.run([str(library.NM), *how, "-j", *map(str, self.objects)], capture_output=True, text=True).stdout.split() if not n.endswith(":")}

    def link(self):
        for _ in range(8):
            nobody = self.once()
            if not nobody: return
            hit = 0
            for name in nobody:
                word = name.removeprefix("_").removeprefix("OBJC_CLASS_$_").removeprefix("OBJC_METACLASS_$_")
                for p, x in self.files.items():
                    if not p.endswith(".m"): continue
                    lines = x.split("\n")
                    for n, l in enumerate(lines):
                        if re.search(rf"\b{re.escape(word)}\b", l) and (m := self.method_at(lines, n)):
                            if (Path(p).stem, m) not in self.source.w.refused or len(self.source.w.refused[Path(p).stem, m]) < 2: self.refuse(Path(p).stem, m, f"needs {word}, which no library of Darling has"); hit += 1
                        elif re.search(rf"\b{re.escape(word)}\b", l) and p == f"src/{self.framework}.m" and "=" in l: self.drop_constant(lines, n, f"needs {word}"); hit += 1
                self.source.absent.add(word)
            self.say(f"{len(nobody)} names that no library of Darling has, like {', '.join(sorted(nobody)[:3])}; {hit} methods taken back")
            self.compile()
        raise Stop("needs names that no library of Darling has: " + ", ".join(sorted(nobody)[:8]))

    def once(self, deep=0):
        out = self.folder / self.name
        if deep > 6: raise Stop("Darling's own files and ours keep having the same names")
        who, where = library.owners(ARCH), library.index(ARCH)
        mates, others = halves.other(f"objc.{self.name}", self.install, ARCH)  # the framework's Swift half, and what other frameworks' headers want of this library
        nm = lambda *how: {n for n in subprocess.run([str(library.NM), *how, "-j", *mates], capture_output=True, text=True).stdout.split() if not n.endswith(":")} if mates else set()
        defined = self.nm("--defined-only")
        needed = sorted((self.nm("-u") | nm("-u")) - defined - nm("--defined-only"))
        replaced = set()
        if self.existing:
            objects = defined_in(self.edge[0])
            allowed = getattr(self, "may_replace", None)  # from a saved version: only what was an empty shell and still is
            twice = {}
            for w, names in objects.items():
                if w in others: continue
                same = {n for n in names & defined if not n.startswith(("_OBJC_IVAR_$_", "__OBJC_", "l_", "___copy_helper", "___destroy_helper", "___block_descriptor"))}  # protocols are in every file that speaks of them
                if not same: continue
                rest = {n for n in names - defined if not n.startswith(("_OBJC_IVAR_$_", "__OBJC_", "l_"))}
                if not rest and (allowed is None or allowed(same)): replaced.add(w)
                else: twice[w] = same
            if twice:  # the file has more than what we write: what it has stays
                stay = {n.split("$_")[-1] if "$_" in n else n.removeprefix("_") for same in twice.values() for n in same}
                self.say(f"{len(stay)} things stay as Darling has them, for their files have more: {', '.join(sorted(stay)[:6])}")
                if self.source is None: self.without(stay); return self.once(deep + 1)
                self.source.only = [c for c in self.source.only if c not in stay]
                self.source.exported -= stay
                self.report["stays"] = sorted(set(self.report.get("stays", [])) | stay)
                self.compile()
                return self.once(deep + 1)
            command, skip = [], False
            for w in self.edge[1]:
                if skip: skip = False
                elif w == "-o": skip = True
                elif w not in replaced and w not in others: command.append(w)
        else: command = plain_link(self.install, self.version)
        command += [*map(str, self.objects), *mates]
        basics = ("/usr/lib/libSystem.B.dylib", "/usr/lib/libobjc.A.dylib", "/System/Library/Frameworks/Foundation.framework/Versions/C/Foundation", "/System/Library/Frameworks/CoreFoundation.framework/Versions/A/CoreFoundation")
        chosen, nobody = {b for b in basics if b in where} if not self.existing else set(), []
        had = {library.real(n, where) for p in (BUILD / self.edge[0], library.NIGHTLY / library.real(self.install, where).lstrip("/")) if p.exists() for _, n in library.loads(p, ARCH)} if self.existing else set()
        ours = swift.original(self.edge[1] and library.real(self.install, where)) | swift.inside(self.edge[0]) if self.existing else ()
        generated, newer = {f.parent.name.split(".")[-1] for f in WORK.glob("*/wrote.json")}, set()
        parts = halves.every(ARCH)
        for name in needed:
            if name in ours: continue
            homes = [h for h in who.get(name, []) if h != self.install and library.real(self.install, where) != h]
            if not homes: nobody.append(name)
            elif not (chosen | had) & set(homes):
                public = [h for h in homes if "/PrivateFrameworks/" not in h and "iOSSupport" not in h]
                chosen.add(sorted(public or homes, key=len)[0])
            else: newer |= {h for h in (chosen | had) & set(homes) if (h.split("/")[-1] in generated or halves.begin(h, ARCH) in parts) and h not in chosen}
        nobody = [n for n in nobody if n not in ("dyld_stub_binder", "___dso_handle")]
        # What another library has as soon as it is linked with its own parts again (restore): until then an empty one with these names stands for it
        later, promised, home = collections.defaultdict(list), halves.promised(ARCH) if nobody else {}, library.real(self.install, where) or self.install
        for n in nobody:
            if promised.get(n, home) != home: later[promised[n]].append(n)
        nobody = [n for n in nobody if promised.get(n, home) == home]
        if nobody: return nobody
        # In an option a path gets a second slash: of a long command clang makes a list of files, and puts it where the first of them stands, even if that is an option's
        built = [f"-Wl,-upward_library,/{where[c][0]}" if self.existing and library.leads(c, library.real(self.install, where), ARCH) else str(where[c][0]) for c in sorted(chosen)]  # one that needs this one itself: loaded after it
        swift.built(command)
        for h in newer:  # the build knows these libraries as they were before the factory gave them what they lacked
            old = set(swift.edges().get(h, ()))
            command = [w[:w.rfind(",") + 1] + ("/" if "," in w else "") + str(where[h][0]) if w[w.rfind(",") + 1:].removeprefix(f"{BUILD}/") in old else w for w in command]
        if any(n.startswith("_$s") for n in nm("--defined-only")): command.append(f"-mmacosx-version-min={swift.TARGET}")  # names of Swift's libraries count from the version on where macOS has them there
        built += [f"-Wl,-upward_library,/{stub(k, names)}" for k, names in sorted(later.items())]
        built += [f"-Wl,-reexport_library,/{where[l][0]}" for l in halves.passes(library.real(self.install, where) or self.install) if l in where]
        command += [*built, "-Wl,-undefined,dynamic_lookup", "-o", str(out)]
        done = swift.Module.linker(command)
        if done.returncode: raise Stop("linking failed:\n" + "\n".join(l for l in done.stderr.splitlines() if "warning" not in l)[-2500:])
        subprocess.run([str(BUILD / "src/buildtools/adhoc-sign"), "--identifier=", str(out)], check=True)
        if self.existing and self.built:
            skip = lambda n: n.startswith(("_OBJC_IVAR_$_", "__OBJC_", "l_"))
            lost = sorted(n for n in set(library.exports(self.built, ARCH)) - set(library.exports(out, ARCH)) if not skip(n))
            if lost: raise Stop(f"{len(lost)} names that Darling's own library has would be gone: {', '.join(lost[:8])}")
        # A library that the build takes from the ready package (GSS) has no recipe, so it looks as if only an earlier run had made it
        package = LAB / "builds/all95-lab/darling/opt/libexec/darling" / self.install.lstrip("/")
        if not self.existing and package.is_file():
            lost = sorted(n for n in set(library.exports(package, ARCH)) - set(library.exports(out, ARCH)) if not n.startswith(("_OBJC_IVAR_$_", "__OBJC_", "l_")))
            if lost: raise Stop(f"Darling's package has it, and {len(lost)} names of that would be gone: {', '.join(lost[:8])}")
        if (now := PARTS / "libexec/darling" / (library.real(self.install, where) or self.install).lstrip("/")).is_file():
            lost = sorted(n for n in set(library.exports(now, ARCH)) - set(library.exports(out, ARCH)) if n.startswith("_$s"))
            if lost: raise Stop(f"the framework's Swift half would be gone ({len(lost)} names); swift/build.py {self.framework} makes it anew: {', '.join(lost[:3])}")
        self.out, self.uses, self.replaced = out, sorted(chosen), replaced
        self.report["replaced"] = sorted(replaced)

    def lay(self):
        where = library.index(ARCH)
        install = library.real(self.install, where) or self.install
        place = PARTS / "libexec/darling" / install.lstrip("/")
        place.parent.mkdir(parents=True, exist_ok=True)
        new = place.with_name(place.name + ".new")
        new.unlink(missing_ok=True)
        new.write_bytes(self.out.read_bytes()); new.chmod(0o755); new.replace(place)
        if ".framework/Versions/" in install:
            top = place.parent.parent.parent
            for link, to in ((top / "Versions/Current", place.parent.name), (top / place.name, f"Versions/Current/{place.name}")):
                if not link.is_symlink() and not link.exists(): link.symlink_to(to)

    def others_see(self, them):
        """The headers of a framework that is done count for all others"""
        if self.part: return
        at = MERGED / self.name
        if at.is_symlink(): at.unlink()
        if them and not (INCLUDE / self.name).exists(): at.parent.mkdir(parents=True, exist_ok=True); at.symlink_to(f"../{self.name}/include/{self.name}")

    # ---- all together

    def make(self):
        """All of it; what came of it is in report.json, also when it stopped"""
        (self.folder / "objects").mkdir(parents=True, exist_ok=True)
        try:
            self.all()
            for lib, classes in self.apart.items():
                part = Assembly(f"{self.framework}.{lib.split('/')[-1].split('.')[0]}", lib, classes)
                part.make()
                self.report.setdefault("apart", {})[part.name] = part.report.get("kinds", {})
            return self.report
        except Stop as e:
            self.report["stopped"] = str(e)
            raise
        finally: (self.folder / ("draft.json" if DRAFT.get("on") else "report.json")).write_text(json.dumps(self.report, indent=1))

    def all(self):
        self.others_see(False)
        if not self.plan(): self.say("nothing is lacking"); return self.report
        if os.environ.get("PLAN"): return self.report
        s = self.source = Source(self.framework, self.only, self.i, answers(), self.exported)
        s.there, s.w.there, s.w.ivars = self.there, self.had, self.variables
        if DRAFT.get("on"):
            s.w.write(self.only)
            return self.report.update(draft=s.w.report)
        fixes = self.folder / "fixes.json"
        if fixes.exists() and not os.environ.get("FRESH"):
            for k, v in json.loads(fixes.read_text()).items(): s.fixes[k] = {tuple(x) if isinstance(x, list) else x for x in v if k != "bring" or isinstance(x, list)}
        if self.framework in self.STAY: self.stay()
        tries = self.headers()
        fixes.write_text(json.dumps({k: sorted(v, key=str) for k, v in s.fixes.items()}))
        self.compile()
        fixes.write_text(json.dumps({k: sorted(v, key=str) for k, v in s.fixes.items()}))
        self.link()
        self.others_see(True)
        (self.folder / "CMakeLists.txt").write_text(s.cmake([u.split("/")[-1].removeprefix("lib").split(".")[0].replace("System", "system") for u in self.uses], self.version))
        kinds = collections.Counter(v[0] for r in s.w.report.values() for v in r.values())
        self.report |= {"kinds": dict(kinds), "classes": len(s.w.report), "constants": s.written, "functions": s.functions, "odd constants": dict(s.odd), "fixes": {k: len(v) for k, v in s.fixes.items()}, "header rounds": tries,
                        "methods": {c: {k: v for k, v in r.items() if v[0] not in ("real", "declared")} for c, r in s.w.report.items() if any(v[0] not in ("real", "declared") for v in r.values())}}
        if not os.environ.get("DRY"):
            self.lay()
            (self.folder / "about.json").write_text(json.dumps({"install": self.install, "version": self.version, "existing": self.existing, "uses": self.uses, "kinds": dict(kinds)}, indent=1))
            halves.leave(f"objc.{self.name}", self.install, ARCH, self.objects, self.replaced)
            (self.folder / "wrote.json").write_text(json.dumps(sorted(s.w.report)))
        self.report["seconds"] = round(time.monotonic() - self.begin)
        size = sum(len(x) for p, x in self.files.items())
        self.say(f"{'laid down' if not os.environ.get('DRY') else 'linked'} after {self.report['seconds']} s: {len(s.w.report)} classes, " + ", ".join(f"{v} {k}" for k, v in kinds.most_common()) + f"; {s.written} constants, {s.functions} functions that only say that they aren't written; {size // 1024} KB of sources")
        if out := self.report.get("declarations left out"): self.say(f"{len(out)} declarations are left out of the headers, like {next(iter(out.items()))}")
        return self.report


def pack(name):
    """What was written for a framework, small: written/NAME.tar.xz. The same content gives the same file"""
    folder, out = WORK / name, io.BytesIO()
    with tarfile.open(fileobj=out, mode="w", format=tarfile.GNU_FORMAT) as t:
        for f in sorted([folder / "about.json", folder / "CMakeLists.txt", *folder.glob("include/**/*.h"), *folder.glob("src/*.[mh]")]):
            x = tarfile.TarInfo(str(f.relative_to(folder))); x.size = f.stat().st_size
            with f.open("rb") as b: t.addfile(x, b)
    WRITTEN.mkdir(exist_ok=True)
    small = lzma.compress(out.getvalue(), preset=9 | lzma.PRESET_EXTREME)
    if not (WRITTEN / f"{name}.tar.xz").exists() or (WRITTEN / f"{name}.tar.xz").read_bytes() != small: (WRITTEN / f"{name}.tar.xz").write_bytes(small)
    return len(small)


def packed(name):
    with tarfile.open(WRITTEN / f"{name}.tar.xz") as t: files = {m.name: t.extractfile(m).read().decode() for m in t if m.isfile()}
    return json.loads(files.pop("about.json")), files


class Again(Assembly):
    """A framework out of the sources that an earlier run left in written/: compiled, linked, laid down. Darling may be another one than at that time: what it has by itself now is left out here"""
    def __init__(self, name):
        self.name, self.begin, self.now, self.source, self.apart = name, time.monotonic(), set(), None, {}
        self.framework, _, self.part = name.partition(".")
        self.folder = WORK / name
        self.about, self.files = packed(name)
        self.install, self.version = self.about["install"], self.about["version"]
        self.report = {"framework": name, "refused": {}}
        self.files = {p: self.rightly(p, x) for p, x in self.files.items()}

    METHOD = re.compile(r"(?:^(?://[^\n]*|/\*.*?\*/)\n)*^[-+] ?\([^\n]*\n(?:(?!^\}).*\n)*?^\}\n\n?", re.M)

    def methods(self, path):
        """[(selector with its sign, where it begins, where it ends)] of a source"""
        out, x = [], self.files[path]
        for m in self.METHOD.finditer(x):
            lines = m[0].split("\n")
            n = next(k for k, l in enumerate(lines) if re.match(r"[-+] ?\(", l))
            out.append((self.method_at(lines, n), m.start(), m.end()))
        return out

    def cut(self, path, unwanted, why):
        """Takes methods out of a source"""
        x, gone = self.files[path], []
        for sel, a, b in reversed(self.methods(path)):
            if unwanted(sel, x[a:b]): x = x[:a] + x[b:]; gone.append(sel)
        self.files[path] = x
        for sel in gone: self.report["refused"][f"{sel[0]}[{Path(path).stem} {sel[1:]}]"] = why
        return gone

    def yielded(self, errors):
        """Our headers were saved; what Darling has got since then has two declarations now: an enumerator of ours goes, and an enumeration that is empty then"""
        root, gone = str(self.folder / "include") + "/", set()
        for f, l, c, m in errors:
            if not f.startswith(root) or not (w := re.match(r"redefinition of enumerator '(\w+)'", m)): continue
            p = "include/" + f.removeprefix(root)
            if p not in self.files or (p, w[1]) in gone: continue
            x = re.sub(rf"^[ \t]*{w[1]}\b[^\n]*,[^\n]*\n", "", self.files[p], count=1, flags=re.M)
            if x == self.files[p]: continue
            self.files[p] = re.sub(r"^(?:typedef )?enum\b[^\n{;]*\{\s*\}[^\n;]*;\n", "", x, flags=re.M)
            gone.add((p, w[1])); self.report["refused"][w[1]] = "Darling has it now"
        return gone

    def without(self, names):
        """What is Darling's own now, by the names of classes, functions and constants"""
        gone = [p for p in self.files if p.endswith(".m") and Path(p).stem in names]
        for p in gone: del self.files[p]
        self.cut_names(names - {Path(p).stem for p in gone})
        self.compile()

    def cut_names(self, names):
        """Takes functions and constants out of the source"""
        main = f"src/{self.framework}.m"
        for n in names:
            if main in self.files: self.files[main] = re.sub(rf"^(?!static|typedef|extern|\s)[^\n{{}}]*\b{re.escape(n)}\b(?:[^\n]*;\n|[^\n;{{]*\n?\{{[^\n]*\n(?:(?!^\}}).*\n)*?^\}};?\n)", "", self.files[main], flags=re.M)

    SHELL = re.compile(r"^(?P<head>[A-Za-z_][^\n{}]*?\b(?P<name>\w+)\((?P<args>[^\n]*)\))\n\{\n    NSLog\(@\"Stub called: (?P=name)\"\);\n(?P<back>    return [^\n]*;\n)?\}\n", re.M)

    def hand_on(self, where):
        """An empty function of ours must not stand before one that works in another library of Darling's: 317 in Network.framework stood before those of libnetwork, nw_retain among them, and the tests, which link
        libnetwork, passed. What a library of passes.tsv has is left out here (the framework hands that library out whole); any other function is called where it is."""
        main = f"src/{self.framework}.m"
        if main not in self.files: return
        home, x = library.real(self.install, where) or self.install, self.files[main]
        shells = {m["name"] for m in self.SHELL.finditer(x)}
        given = {n[1:] for l in halves.passes(home) if l in where for n in where[l][1] if n.startswith("_")}
        defined = shells | set(re.findall(r"^(?!static|typedef|extern|\s)[^\n{}()]*?\b(\w+)(?:\[[^\n\]]*\])? = [^\n]*", x, re.M))
        if gone := defined & given: self.cut_names(gone); self.say(f"{len(gone)} names come from {', '.join(l.split('/')[-1] for l in halves.passes(home))}")
        held = {}
        def real(n):
            for h, entry in where.items():
                if h == home or "_" + n not in entry[1]: continue
                if h not in held: held[h] = Path(entry[0]).read_bytes()
                # a library that looks the name up by itself (IOKit those of SystemConfiguration) would only come back to us
                if b"Stub called: " + n.encode() + b"\0" not in held[h] and b"\0" + n.encode() + b"\0" not in held[h]: return h
        sent = collections.Counter()
        def forward(m):
            parts, depth, now = [], 0, ""
            for c in m["args"]:
                depth += (c in "([<{") - (c in ")]>}")
                if c == "," and not depth: parts.append(now); now = ""
                else: now += c
            parts = [a.strip() for a in [*parts, now] if a.strip() not in ("", "void")]
            names = [(n[1] if (n := re.search(r"\([\^*][^()]*?(\w+)\)\s*\(", a)) else n[1] if (n := re.search(r"(\w+)(?:\[[^\]]*\])*$", a)) else None) for a in parts]
            if None in names or "..." in m["args"] or not (h := real(m["name"])): return m[0]
            sent[h.split("/")[-1]] += 1; call = f"real({', '.join(names)});"
            return (f"{m['head']}\n{{\n    // Darling has it in {h.split('/')[-1]}\n    static __typeof__({m['name']}) *real;\n    if (real == NULL)\n        real = (__typeof__(real))dlsym(dlopen(\"{h}\", RTLD_LAZY), \"{m['name']}\");\n"
                    f"    {'return ' if m['back'] else ''}{call}\n}}\n")
        x = self.SHELL.sub(forward, self.files[main])
        if sent: self.files[main] = re.sub(r"^(#import <[^\n]*\n)", r"\1#include <dlfcn.h>\n", x, count=1, flags=re.M); self.say("calls " + ", ".join(f"{v} functions of {k}" for k, v in sent.items()))

    def compile(self):
        self.put(self.files)
        objects = self.folder / "objects"
        objects.mkdir(exist_ok=True)
        for n in range(8):
            todo, words = [p for p in self.files if p.endswith(".m")] if not n else [p for p, r in got if r.returncode], self.words()
            with ThreadPoolExecutor(JOBS) as pool: got = list(pool.map(lambda p: self.one(p, self.files[p], words), todo))
            wrong = [(p, self.errors(r.stderr)) for p, r in got if r.returncode]
            if not wrong: break
            if self.yielded([e for p, errors in wrong for e in errors]): self.put(self.files); continue
            for p, errors in wrong:
                lines = self.files[p].split("\n")
                bad = {self.method_at(lines, l - 1): m for f, l, c, m in errors if f == str(self.folder / p)}
                bad.pop(None, None)
                if not bad or not self.cut(p, lambda sel, x: sel in bad, "the compiler refuses it: " + "; ".join(bad.values())[:200]): raise Stop(f"{p} doesn't compile:\n" + "\n".join(f"{Path(f).name}:{l}: {m}" for f, l, c, m in errors[:6]))
            self.put(self.files)
        self.objects = [objects / (Path(p).stem + ".o") for p in self.files if p.endswith(".m")]
        for o in objects.glob("*.o"):
            if o not in self.objects: o.unlink(); o.with_suffix(".from").unlink(missing_ok=True)

    def link(self):
        for _ in range(6):
            nobody = self.once()
            if not nobody: return
            words = [n.removeprefix("_").removeprefix("OBJC_CLASS_$_").removeprefix("OBJC_METACLASS_$_") for n in nobody]
            gone = [g for p in list(self.files) if p.endswith(".m") for g in self.cut(p, lambda sel, x: any(re.search(rf"\b{re.escape(w)}\b", x) for w in words), "needs what no library of Darling has")]
            if not gone: break
            self.say(f"{len(nobody)} names that no library of Darling has, like {', '.join(sorted(nobody)[:3])}; {len(gone)} methods taken out")
            self.compile()
        raise Stop("needs names that no library of Darling has: " + ", ".join(sorted(nobody)[:8]))

    def all(self):
        self.others_see(True)
        home, tabled, where = self.base()
        self.existing = bool(home) and self.about["existing"]
        if self.existing and not self.edge: raise Stop(f"Darling has {home}, and its build doesn't say how it is made")
        own = lambda c: c in tabled and "size" in tabled[c] and not self.had.empty(c)
        self.may_replace = lambda names: not any(own(n.split("$_")[-1]) for n in names if "$_" in n)
        # What this library passes on from another one (AppKit from UIFoundation) must not be made here again: the program would have the class twice
        passed = {library.real(r, where) for r in library.reexports(self.built, ARCH)} - {home, None} if self.built else set()
        for p in [p for p in self.files if p.endswith(".m")]:
            cls, plus, _ = Path(p).stem.partition("+")
            self.cut(p, lambda sel, x: (cls, sel) in OUT, "makes a test of Darling's fail")
            if plus:
                if gone := self.cut(p, lambda sel, x: cls in tabled and self.had.there(cls, sel[0], sel[1:]) and not self.had.idles(cls, sel[0], sel[1:]), "Darling has it now"): self.say(f"{cls}: Darling has {len(gone)} of the methods now")
            elif cls != self.framework and own(cls): del self.files[p]; self.say(f"{cls}: Darling has it now")
            elif self.had.home.get(cls) in passed and not self.had.empty(cls): del self.files[p]; self.say(f"{cls}: Darling has it now, in {self.had.home[cls].split('/')[-1]}")
        self.hand_on(where)
        self.compile()
        self.link()
        self.lay()
        halves.leave(f"objc.{self.name}", self.install, ARCH, self.objects, self.replaced)
        (self.folder / "wrote.json").write_text(json.dumps(sorted(Path(p).stem for p in self.files if p.endswith(".m") and Path(p).stem != self.framework)))
        self.say(f"laid down after {time.monotonic() - self.begin:.0f} s: {len(self.objects)} files, as they were saved")
        return self.report


# Script engines and what belongs to a kernel: nobody writes these again out of names and answers
NOT_OURS = {"Ruby", "Tcl", "Tk", "Python", "Perl", "DriverKit", "Matter", "System", "JavaScriptCore", "WebKit", "Kernel", "IOKit", "OpenCL",
            "_LocationEssentials"}  # Darling has all of it, and declares it in CoreLocation's headers


class Relink(Assembly):
    """A library of Darling's with everything that the tools here wrote for it, linked again: Darling's build has laid its own version over it, or what it needs came later"""
    def __init__(self, install):
        self.install, self.name, self.framework, self.source, self.objects, self.about = install, "relink", install.split("/")[-1], None, [], {}
        self.folder = WORK / "../relink" / halves.begin(install, ARCH).rstrip("."); self.folder.mkdir(parents=True, exist_ok=True)
        self.report, self.begin = {}, time.monotonic()
    def say(self, *w): print(f"{self.framework}:", *w, flush=True)
    def nm(self, *how): return set()
    def make(self):
        where = library.index(ARCH)
        home = library.real(self.install, where)
        self.edge = swift.link_edge(home) if home else None
        self.built, self.existing = original(home, self.edge), bool(self.edge)
        if not self.edge:  # only the factory has it
            made = next((json.loads(f.read_text()) for f in WORK.glob("*/about.json") if json.loads(f.read_text())["install"] == self.install), None)
            if not made: raise Stop("nobody knows how it is linked")
            self.version = made["version"]
        if nobody := self.once(): raise Stop("needs names that no library of Darling has: " + ", ".join(sorted(nobody)[:8]))
        self.lay()
        self.say("linked with its parts again")


def parted(only=None):
    """The libraries that have parts from here; only: those that are Darling's own again, for its build laid them down after us"""
    where = library.index(ARCH); known = {halves.begin(k, ARCH): k for k in where}
    some = [known[k] for k, parts in halves.every(ARCH).items() if k in known and any(Path(o).exists() for _, x in parts for o in x["objects"])]
    hands = [k for k, libs in halves.passes().items() if k in where and any(l in where and l not in library.reexports(where[k][0], ARCH) for l in libs)]
    return [*[k for k in some if not only or untouched(k)], *[k for k in hands if k not in some or only and not untouched(k)]]


def relink(installs, at_once):
    """Links these again"""
    if not installs: return True
    library.hold(ARCH); halves.promised.cache_clear(); halves.promised(ARCH); compile_words()
    with multiprocessing.get_context("fork").Pool(min(at_once, len(installs)), maxtasksperchild=1) as pool:
        got = []
        for _, said, fine in pool.imap_unordered(relinked, installs, chunksize=1): print(said, end="", flush=True); got.append(fine)
    library.HELD.clear()
    return all(got)


def relinked(install): return one(install, Relink)


def waves(names, saved=False):
    """The frameworks in an order in which each comes after those that its headers speak of (or that its saved version is linked to): [[all that can go side by side]...]"""
    left, out = list(dict.fromkeys(names)), []
    if saved: uses = {n: {u.split("/")[-1] for u in packed(n)[0]["uses"]} - {n} for n in left}
    else: files = everything().files; uses = {n: {x.split("/")[0] for paths in (files.get(n) or {}).values() for x in paths} - {n} for n in left}
    while left:
        ready = [n for n in left if not uses[n] & set(left)] or left  # what is left needs each other
        out.append(ready); left = [n for n in left if n not in ready]
    return out


def one(name, how=None):
    """(name, what was said, did it work)"""
    said, good = io.StringIO(), False
    with contextlib.redirect_stdout(said):
        try: (how or Assembly)(name).make(); good = True
        except Stop as e: print(f"{name}: STOPPED: {e}")
        except Exception: print(f"{name}: STOPPED by a fault of the tool:\n{traceback.format_exc()[-1500:]}")
    return name, said.getvalue(), good


def again(name): return one(name, Again)


def every(names, at_once, saved=False):
    """Wave by wave, some at a time, each in a process of its own that has all names and answers loaded already"""
    ok = []
    for wave in waves(names, saved):
        declared.cache_clear()
        library.hold(ARCH); compile_words()
        if not saved: everything(); answers(); exports(); declared()
        with multiprocessing.get_context("fork").Pool(at_once, maxtasksperchild=1) as pool:
            for name, said, good in pool.imap_unordered(again if saved else one, wave, chunksize=1):
                print(said, end="", flush=True)
                if good: ok.append(name)
    return ok


DRAFT = {}


def draft(names):
    """What the rules would write now, without building anything: how many methods of which kind, what changed since the last draft, and the most common reasons why something is not written. For work on the rules themselves"""
    DRAFT["on"], kinds, was, why, changed = True, collections.Counter(), collections.Counter(), collections.Counter(), collections.Counter()
    files = lambda: {f.parent.name: json.loads(f.read_text()).get("draft", {}) for f in WORK.glob("*/draft.json") if names == ["all"] or f.parent.name.split(".")[0] in names}
    old = files()
    some = [n for n in (everything().files if names == ["all"] else names) if n not in NOT_OURS]
    every(some, AT_ONCE)
    for n, r in files().items():
        for c, ms in r.items():
            for m, (kind, reason) in ms.items():
                before = old.get(n, {}).get(c, {}).get(m, ["", ""])[0]
                kinds[kind] += 1; was[before] += 1
                if before and before != kind: changed[f"{before} -> {kind}"] += 1
                if kind in ("open", "unseen", "fails"): why[re.sub(r"[+-]\[[^\]]+\]", "[X m]", re.sub(r"\b[A-Z]\w*[A-Z]\w*\b", "X", reason))[:100]] += 1
    print("; ".join(f"{v} {k}" for k, v in kinds.most_common()))
    if changed: print("since the last draft:", "; ".join(f"{v} {k}" for k, v in changed.most_common(14)))
    for k, v in why.most_common(int(os.environ.get("TOP") or 20)): print(f"{v:6} {k}")


def with_parts(names, files, name):
    """The frameworks that were asked for (or all), each with what it has in other libraries (Quartz.ImageKit); "stale": those whose library is Darling's own again, for its build laid it down after us"""
    there = sorted(map(name, files))
    return [n for n in there if stale(n)] if names == ["stale"] else there if names == ["all"] else [x for n in names for x in there if x == n or x.startswith(n + ".")]


def stale(name):
    home = library.real(packed(name)[0]["install"], library.index(ARCH))
    return not home or untouched(home)


@lru_cache(None)
def untouched(home):
    """Is a library what Darling's own build makes?"""
    where = library.index(ARCH)
    own, there = original(home, (swift.made_as(home),) if swift.made_as(home) else None), where[home][0]
    if not own: return False
    joined = own.with_name(own.name.removesuffix(f"_{ARCH}"))  # AppKit_arm64 is one half of what the build joins into AppKit: that is what is laid down
    return any(p.is_file() and (there.samefile(p) or there.stat().st_size == p.stat().st_size and there.read_bytes() == p.read_bytes()) for p in {own, joined})


if __name__ == "__main__":
    if sys.argv[1:2] == ["save"]:
        print(sum(map(pack, with_parts(sys.argv[2:], WORK.glob("*/about.json"), lambda f: f.parent.name))) // 1024, "KB"); sys.exit()
    if sys.argv[1:2] == ["draft"]: draft(sys.argv[2:]); sys.exit()
    if sys.argv[1:2] == ["again"]:
        library.hold(ARCH)
        names = with_parts(sys.argv[2:], WRITTEN.glob("*.tar.xz"), lambda f: f.name.removesuffix(".tar.xz"))
        ok = len(every(names, AT_ONCE, True)) == len(names) if names else True
        library.hold(ARCH); untouched.cache_clear()  # as they are now, read once: asked anew for each of 236 libraries, this took 90 seconds of every build
        sys.exit(0 if relink(parted("stale"), AT_ONCE) and ok else 1)
    if sys.argv[1:2] == ["relink"]: library.hold(ARCH); sys.exit(0 if relink([k for k in parted(sys.argv[2:] == ["stale"]) if sys.argv[2:] in (["stale"], ["all"]) or k.split("/")[-1] in sys.argv[2:]], AT_ONCE) else 1)
    names = [n for n in (everything().files if sys.argv[1:] == ["all"] else sys.argv[1:]) if sys.argv[1:] != ["all"] or n not in NOT_OURS]
    if len(names) > 1: library.hold(ARCH); relink(parted("stale"), AT_ONCE); library.HELD.clear()  # others need the names of their Swift halves
    ok = every(names, AT_ONCE) if len(names) > 1 else [n for n, said, good in map(one, names) if print(said, end="", flush=True) or good]
    if ok and os.environ.get("ASK", "1") != "0" and not os.environ.get("DRY") and not os.environ.get("PLAN"):
        there = [n for n in ok if (HERE / f"learned/{n}.jsonl.xz").exists()]
        if there: subprocess.run([sys.executable, "-B", str(HERE / "ask.py"), "here", *there])
