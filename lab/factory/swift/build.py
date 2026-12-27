#!/usr/bin/env python3
"""build.py MODULE...: Swift frameworks for Darling out of macOS's public interface, in one go (in the lab): written (make.py), typed against Darling's own modules, repaired until it compiles, linked, laid into
PARTS (or LAB/parts-dev), and measured: which of the names that macOS's framework exports are there, and which of those that the surveyed apps ask for.

Four cases, told apart by itself:  new       Darling has nothing of it
                                   added to  Darling has a Swift part: only what it lacks is written, beside its sources, and compiled together with them
                                   joined    Darling has the Objective-C half of the framework: the Swift half is linked to it, one library as in macOS
                                   instead   Darling has a library that was only copied (an overlay of an old Swift): the new one takes its place
FACES (default /share/faces, made by faces.sh on a Mac): MODULE.swiftinterface; beside it tbd/MODULE.tbd, the lists of exported names, and demand/, the surveyed apps.
LAB/factory/MODULE gets the sources, state.json (what the repairs found out; FRESH=1 begins anew) and report.json. LAB/factory/modules: the compiled interfaces, for the next module.
KEEP=1 copies the finished sources to the overlays of Darling's source (src/external/swift/overlays/generated/MODULE) with the lines for its build file. Modules that this one needs and that aren't there come first.
ROUNDS=60: how many repairs at most; SHOW=8, EXAMPLES=0: how many kinds of errors are shown, with how many examples; DRY=1: up to linking, nothing is laid down; JOBS=1: how many modules at a time."""
import json, os, re, shlex, subprocess, sys, threading, time, traceback
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from pathlib import Path

here = Path(__file__).resolve().parent
sys.path[:0] = [str(here), str(here.parent)]
import halves
import names as library  # noqa: E402
from face import bare, parse, signature  # noqa: E402
from faces import IN, SHARE, face  # noqa: E402
from learned import learned  # noqa: E402
from make import Maker, clause  # noqa: E402
from alive import alive

LAB = Path(os.environ.get("LAB", "/srv/lab"))
BUILD = LAB / "devbuild"
SOURCE = LAB / "src/darling-work"
ARCH = os.environ.get("ARCH") or {"aarch64": "arm64"}.get(os.uname().machine, "x86_64")
PARTS = Path(os.environ.get("PARTS") or LAB / "parts-dev")
FACTORY = LAB / "factory"
MODULES = BUILD / "swift-overlay-modules" / ARCH
OURS = FACTORY / "modules" / ARCH
SDK = SOURCE / "Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk/System/Library/Frameworks"
MAPS = FACTORY / "maps"
DONORS = FACTORY / "donors"
for d in (OURS, MAPS):
    d.mkdir(parents=True, exist_ok=True)
SHOW, EXAMPLES = int(os.environ.get("SHOW") or 8), int(os.environ.get("EXAMPLES") or 0)
# CMake puts a command that gets too long for one line into a script of its own (SwiftUI's is one, depending on the length of the paths)
STAMPS = {n: (BUILD / n).stat().st_mtime_ns for n in ("build.ninja", "lab.ninja", "lab-build.ninja") if (BUILD / n).exists()}  # from before it is read: what follows from an old description mustn't pass for new
NINJA = re.sub(r"(?m)^(  COMMAND = )/bin/sh (\S+/CMakeFiles/\S+\.sh)\b.*$", lambda m: m[1] + " && ".join(l for l in (BUILD / m[2]).read_text().splitlines() if l and l != "set -e"), (BUILD / "lab-build.ninja").read_text())
SKIP = ["-experimental-skip-non-inlinable-function-bodies-without-types"]  # where only declarations are asked for: a tenth of the memory
TARGET = re.search(rf"-target {ARCH}-apple-macosx([\d.]+)", NINJA)[1]  # the version that Darling's Swift modules are built for


# Modules that macOS split off, under the names that Darling has their types in. All of these types come from C or Objective-C, whose module isn't part of a symbol's name
SAME = {"_LocationEssentials": "CoreLocation", "CoreAudioTypes": "CoreAudio"}


class Stop(Exception):
    pass


# What the build knows

@lru_cache(None)
def compile_words(module):
    """How the build compiles a Swift module: the words of its command for the compiler proper (-frontend), without output and sources; its sources; its folder. None if it doesn't have the module"""
    line = next((l for l in NINJA.splitlines() if l.startswith("  COMMAND = ") and "swiftc" in l and "-compile-module-from-interface" not in l and f"-target {ARCH}-apple" in l and f"-module-name {module} " in l.replace('"', "")), None)
    if not line:
        return None
    folder = Path(m[1]) if (m := re.search(r"COMMAND = cd (\S+) &&", line)) else BUILD
    words = shlex.split(next(p for p in line.split("COMMAND = ", 1)[1].replace("$$", "$").split(" && ") if "swiftc" in p))
    out, sources, skip = [], [], None
    for w in words:
        if skip:
            skip = None
        elif w in ("-o", "-emit-module-path", "-emit-module-interface-path", "-output-file-map", "-j", "-num-threads", "-emit-dependencies-path"):
            skip = w
        elif w.startswith("@") and w.endswith(".rsp"):
            sources += [x for x in shlex.split((folder / w[1:]).read_text()) if x.endswith(".swift")]
        elif w.endswith(".swift"):
            sources.append(w)
        elif w == "-Xfrontend":  # what follows is said to the compiler proper anyway
            pass
        elif w not in ("-c", "-emit-module", "-emit-object", "-frontend", "-no-whole-module-optimization", "-whole-module-optimization", "-wmo", "-enable-batch-mode"):
            out.append(w)
    return [out[0], "-frontend", *out[1:]], sources, folder


@lru_cache(None)
def every_map():
    """Descriptions of C parts that some Swift module of the build needs: whoever imports that module needs it too"""
    return sorted(w for w in set(re.findall(r"-Xcc (-fmodule-map-file=\S+)", NINJA)) if "openswiftui" not in w and "$" not in w and Path(w.split("=", 1)[1]).exists())


@lru_cache(None)
def folders():
    """Where a module that uses SwiftUI looks for C parts: modules of Darling's that don't use it themselves don't say so"""
    words, out = compile_words("TipKit")[0], []
    for a, b in zip(words, words[1:]):
        if a == "-Xcc" and re.match(r"-(?:I|F|isystem)", b):
            out.append((a, b))
        elif a in ("-I", "-F", "-Fsystem"):
            out.append((a, b))
        elif re.match(r"-I\S", b) and a != "-Xcc":
            out.append((b,))
    return out


@lru_cache(None)
def low():
    """The modules that Darling's Foundation is built on"""
    seen, todo = {"XPC", "System", "IOKit"}, ["Foundation"]  # these come in through its Objective-C headers
    while todo:
        words = compile_words(todo.pop())
        for s in words[1] if words else ():
            for n in re.findall(r"^[ \t]*(?:@\w+(?:\([^)]*\))?[ \t]+|public[ \t]+|internal[ \t]+|private[ \t]+)*import[ \t]+(?:(?:struct|class|enum|protocol|func|var|let|typealias)[ \t]+)?(\w+)", (words[2] / s).read_text(errors="replace"), re.M):
                if n not in seen and n != "Foundation":
                    seen.add(n)
                    todo.append(n)
    return seen


def maps():
    """Descriptions for Swift of the frameworks whose Objective-C headers have none, as files that only this compiler sees (a virtual file system)"""
    files = sorted(MAPS.glob("*.modulemap"))
    text = {"version": 0, "case-sensitive": "true", "roots": [{"type": "directory", "name": str(SDK / f"{f.stem}.framework/Modules"), "contents": [{"type": "file", "name": "module.modulemap", "external-contents": str(f)}]} for f in files]}
    text["roots"] += [{"type": "directory", "name": str(SDK / f"{f.parent.name}.framework/Headers"), "contents": [{"type": "file", "name": h.name, "external-contents": str(h)} for h in sorted(f.iterdir())]} for f in sorted(DONORS.glob("*/*/Headers"))]
    to = MAPS / f"all-{os.getpid()}.yaml"
    for old in MAPS.glob("all-*.yaml"):
        if old != to and not Path(f"/proc/{old.stem[4:]}").exists():
            old.unlink(missing_ok=True)
    new = to.with_name(f"{to.stem}-{threading.get_ident()}.new")  # several modules are built at once: none may find it half written
    new.write_text(json.dumps(text))
    new.replace(to)
    return ["-vfsoverlay", str(to)]


@lru_cache(None)
def donors(name):
    """Open-source versions of the framework's Swift part, whose bodies are better than neutral ones (donors.sh fetches them): [(source text, credit)]"""
    out = []
    for f in sorted(DONORS.glob(f"*/{name}/*.swift")) if DONORS.exists() else []:
        out.append((f.read_text(errors="replace"), (DONORS / f.parts[-3] / "CREDIT").read_text().strip()))
    return out


def describe(name):
    """Gives a framework of Darling's SDK that only has headers a description; False if it has no headers, or has one"""
    f = MAPS / f"{name}.modulemap"
    if f.exists() or (SDK / f"{name}.framework/Modules/module.modulemap").exists() or f"{name}.h" not in {h.name for h in headers(name)}:  # (a donor's, where the SDK's point to a submodule that isn't there)
        return False
    f.write_text(f'framework module {name} [extern_c] [system] {{\n  umbrella header "{name}.h"\n  export *\n  module * {{ export * }}\n}}\n')
    return True


def described_with(name):
    """The frameworks described by describe() whose headers have this class, protocol or type"""
    return [f.stem for f in MAPS.glob("*.modulemap") if any(re.search(rf"^(?:@interface|@protocol|typedef\b.*)\s+{name}\b", h.read_text(errors="replace"), re.M) for h in headers(f.stem))]


def headers(name):
    """The public headers of a framework: open source's where a donor has them, for Darling's SDK may only have a stand-in"""
    given = next(iter(sorted(DONORS.glob(f"*/{name}/Headers"))), None)
    return sorted((given or SDK / f"{name}.framework/Headers").glob("*.h"))


@lru_cache(None)
def below(name):
    """All modules that a module imports, directly or through others"""
    seen, todo = set(), [name]
    while todo:
        for i in imports(todo.pop()):
            if i not in seen and i != name:
                seen.add(i)
                todo.append(i)
    return seen


@lru_cache(None)
def edges():
    """{install name: [targets]} of all libraries that Darling's build links, out of what CMake wrote (the lab's own file only copies most of them out of the nightly)"""
    cache, file = FACTORY / f"edges-{ARCH}.json", BUILD / "build.ninja"
    stamp = file.stat().st_mtime_ns
    if cache.exists() and (old := json.loads(cache.read_text()))["stamp"] == stamp:
        return old["edges"]
    out, target = {}, None
    with file.open(errors="replace") as lines:
        for line in lines:
            if line.startswith("build "):
                target = line[6:].split(":")[0].split(" | ")[0].split()[0]
            elif line.startswith("  LINK_FLAGS") and (m := re.search(r"-dylib_install_name,([^\s\"]+)", line)) and f"-arch {ARCH}" in line + f" -arch {ARCH}":
                if not (target.endswith(("_x86_64", "_arm64")) and not target.endswith(ARCH) or "stub" in target):
                    out.setdefault(m[1], []).append(target)
    cache.write_text(json.dumps({"stamp": stamp, "edges": out}))
    return out


@lru_cache(None)
def link_edge(install):
    """(target, words of the command) that links the library with this install name in the build, or None"""
    target = made_as(install)
    return (target, commands(target)) if target else None


def made_as(install):
    """The target of the build that is the library with this install name, or None"""
    return next(iter(sorted(edges().get(install, ()), key=lambda t: "_firstpass" in t)), None)  # libraries that need each other are linked twice: first without them


@lru_cache(None)
def usable(install):
    """Can our part be linked to Darling's library of this name? Not if what the nightly has there is another library than what the build makes (WebKit: the nightly has the real one, ready-made)"""
    ready, edge = library.NIGHTLY / install.lstrip("/"), link_edge(install)
    if not ready.exists():
        return True
    names = set(library.exports(ready, ARCH))
    if edge is None:
        return sum("$s" not in n and "__swift_" not in n for n in names) < 20
    made = BUILD / edge[0]
    if not made.exists():
        built(edge[1])  # as Darling's sources have it: is it the same library?
        return len(names) < 20000
    return len(names - set(library.exports(made, ARCH))) < max(50, len(names) // 5)


def swift_part(install, module):
    """Is Darling's Swift part of the module linked into this library?"""
    edge = link_edge(install)
    return edge is not None and any(re.search(rf"(swift{module}\b|/{module}[^/]*\.swift\.o|{module}\.dir/.*\.swift\.o|\.swift\.o)", w) for w in edge[1] if w.endswith(".o"))


NINJA_PROGRAM = next(iter(sorted(Path("/nix/store").glob("*-ninja-*/bin/ninja"))))
LOCK = threading.Lock()


@lru_cache(None)
def commands(target):
    """The words of the command that links a target. A target that the lab only copies out of the nightly is looked up in what CMake wrote."""
    copied = re.search(rf"^build {re.escape(target)}(?: [^:\n]*)?: TAKE ", NINJA, re.M)
    cache = FACTORY / "links" / (target.replace("/", "_") + ".json")
    stamp = [STAMPS.get(n) for n in (("build.ninja",) if copied else ("build.ninja", "lab.ninja", "lab-build.ninja"))]
    if cache.exists() and (old := json.loads(cache.read_text()))["stamp"] == stamp:
        return old["words"]
    text = subprocess.run([str(NINJA_PROGRAM), "-C", str(BUILD), "-f", "build.ninja" if copied else "lab.ninja", "-t", "commands", "-s", target], capture_output=True, text=True, check=True).stdout.strip().splitlines()[-1]
    out = []
    for w in shlex.split(next(p for p in text.split(" && ") if "-dylib_install_name" in p)):
        if w.startswith("@") and w.endswith(".rsp"):  # the list of objects, which the build only writes while it links: "$in_newline $LINK_PATH $LINK_LIBRARIES"
            m = re.search(rf"^build {re.escape(target)}(?: [^:\n]*)?: \S+([^\n]*)\n((?:  [^\n]*\n)*)", (BUILD / "build.ninja").read_text() if copied else NINJA, re.M)
            values = dict(re.findall(r"^  (\w+) = (.*)$", m[2], re.M))
            out += m[1].split(" || ")[0].split(" | ")[0].split() + shlex.split(values.get("LINK_PATH", "").replace("$$", "$")) + shlex.split(values.get("LINK_LIBRARIES", "").replace("$$", "$"))
        else:
            out.append(w)
    cache.parent.mkdir(exist_ok=True)
    new = cache.with_suffix(f".{os.getpid()}.new")
    new.write_text(json.dumps({"stamp": stamp, "words": out}))
    new.replace(cache)
    return out


@lru_cache(None)
def inside(target):
    """The names that the objects define which the build links into a library: ours are linked to them, so that names count too that the library keeps to itself"""
    objects = [w for w in commands(target) if w.endswith((".o", ".a")) and (BUILD / w).exists()]
    out = set()
    for i in range(0, len(objects), 200):
        out |= {n for n in subprocess.run([str(library.NM), "--defined-only", "-g", "-j", f"--arch={ARCH}", *[str(BUILD / w) for w in objects[i:i + 200]]], capture_output=True, text=True).stdout.split() if not n.endswith(":")}
    return frozenset(out)


def built(words):
    """Builds what a link command reads and isn't there yet: the objects of libraries that the lab only copies"""
    words = [m[1].removeprefix(f"{BUILD}/") if (m := re.match(r"-Wl,-\w+_library,(.*)$", w)) else w for w in words]  # also libraries that are passed on: -Wl,-reexport_library,...
    lacking = [w for w in dict.fromkeys(words) if w.startswith("src/") and (w.endswith((".o", ".a", ".dylib")) or "." not in w.split("/")[-1]) and not (BUILD / w).exists()]
    if lacking:
        import fcntl
        with LOCK, open(LAB / "scratch/dev.lock", "w") as lock:  # in the build's own surroundings (it knows where the host's headers are), and one build at a time, also with cloud/dev.sh
            fcntl.flock(lock, fcntl.LOCK_EX)
            done = subprocess.run([str(LAB / "devbuild.sh"), "build", "-k", "0", *lacking], capture_output=True, text=True, errors="replace", env={**os.environ, "JOBS": os.environ.get("JOBS") or "6"})
        if done.returncode:
            raise Stop("Darling's own part doesn't build here:\n" + "\n".join(l[:300] for l in (done.stdout + done.stderr).splitlines() if " error: " in l or l.startswith("ninja: ") or "rror:" in l[:40])[:1500])


# A program that uses the modules (ask.py)

def client(name="Program"):
    """The words for the compiler proper for a small program that uses the factory's and Darling's modules"""
    words, out, skip = compile_words("TipKit")[0], [], False
    for w in words:
        if skip:
            skip = False
        elif w in ("-module-name", "-module-link-name", "-package-name"):
            skip = True
        elif w not in ("-enable-library-evolution", "-parse-as-library", "-autolink-force-load", "-O"):
            out.append(w)
    extra = [x for w in every_map() if w not in out for x in ("-Xcc", w)]
    return [*out[:2], "-module-name", name, "-Onone", "-I", str(OURS), *out[2:], "-I", str(MODULES), *extra, *maps(), "-diagnostic-style=llvm"]


def program(objects, out):
    """Links a program to those of Darling's libraries that have what it needs. Returns the names that none has (the program ends where it uses one)"""
    nm = lambda *how: {n for o in objects for n in subprocess.run([str(library.NM), *how, "-j", str(o)], capture_output=True, text=True).stdout.split() if not n.endswith(":")}
    who, where = library.owners(ARCH), library.index(ARCH)
    chosen, nobody = {"/usr/lib/libSystem.B.dylib", "/usr/lib/libobjc.A.dylib", "/usr/lib/swift/libswiftCore.dylib", "/System/Library/Frameworks/Foundation.framework/Versions/C/Foundation"}, []
    for name in sorted(nm("-u") - nm("--defined-only")):
        homes = who.get(name, [])
        if not homes:
            nobody.append(name)
        elif not chosen & set(homes):
            chosen.add(sorted([h for h in homes if "/PrivateFrameworks/" not in h and "iOSSupport" not in h] or homes, key=len)[0])
    lld = sorted(Path("/nix/store").glob("*-lld-2*/bin/ld64.lld"))[-1]
    roots = [str(PARTS / "libexec/darling"), str(library.NIGHTLY)]
    done = subprocess.run([str(lld), "-w", "-arch", ARCH, "-platform_version", "macos", "26.0", "26.0", *[x for r in roots for x in ("-syslibroot", r)], "-undefined", "dynamic_lookup", *[str(where[c][0]) for c in sorted(chosen) if c in where], *map(str, objects), "-o", str(out)], capture_output=True, text=True)
    if done.returncode:
        raise Stop("the program can't be linked: " + done.stderr[-1500:])
    return nobody


# One module

class Module:
    def __init__(self, name, above=()):
        self.name, self.above, self.begin = name, (*above, name), time.time()
        self.folder = FACTORY / name
        self.folder.mkdir(parents=True, exist_ok=True)
        self.face = face(name)
        if not self.face:
            raise Stop(f"macOS has no public Swift interface {name}")
        # Its homes in macOS: the framework and the overlay library; the code goes into the one where Darling has its Swift part, or where macOS has more of the names, and the other passes it on
        tbd, homes = SHARE.parent / "tbd", []
        mine = re.compile(rf"^_\$s(?:{len(name)}{name}|.*{len(name)}{name}E)")
        for t in (tbd / f"{name}.tbd", tbd / f"libswift{name}.tbd"):
            if t.exists():
                homes.append((re.search(r"install-name:\s*'?([^'\n]+)", t.read_text())[1], sum(bool(mine.match(n)) for n in exported(t)), t))
        homes = list({h[0]: h for h in sorted(homes, key=lambda h: h[1])}.values())  # both lists can be those of one library
        if (old := f"/usr/lib/swift/libswift{name}.dylib") not in {h[0] for h in homes} and link_edge(old):
            homes.append((old, 0, None))  # Darling keeps its Swift part where macOS had it before
        elif (tbd / f"libswift{name}.tbd").exists() and old not in {h[0] for h in homes}:
            homes.append((old, -1, None))  # programs built for an older macOS look for it there
        homes = [h for h in homes if usable(h[0])] or homes
        homes.sort(key=lambda h: (compile_words(name) is not None and link_edge(h[0]) is not None and swift_part(h[0], name), h[1]), reverse=True)
        self.homes = [h for h in homes if h[1] or h is homes[0]] or homes[:1] or [(f"/System/Library/Frameworks/{name}.framework/Versions/A/{name}", 0, None)]
        self.install, _, self.tbd = self.homes[0]
        self.own = compile_words(name)
        self.edge = link_edge(self.install)
        if self.own and not self.edge:  # built into another place than in macOS
            pass
        self.objc = SDK / f"{name}.framework"
        under = re.search(rf"^@_exported (?:public )?import {name}$", self.face, re.M)
        self.under = bool(under and self.objc.exists() and (list(self.objc.glob("Modules/module.modulemap")) or list(self.objc.glob("Headers/*.h"))))
        if self.under:
            describe(name)
        self.kind = "added to" if self.own else "joined" if self.edge else "instead" if self.install in library.index(ARCH) else "new"
        self.level, self.without, self.missing, self.rules, self.stand_in, self.also, self.moved = {}, defaultdict(set), set(), {}, defaultdict(set), set(), set()
        self.state = self.folder / "state.json"
        if self.state.exists() and not os.environ.get("FRESH"):  # goes on from what was found out before
            s = json.loads(self.state.read_text())
            self.level = {tuple(k): v for k, v in s["level"]}
            self.without.update({tuple(k): set(v) for k, v in s["without"]})
            self.rules = {tuple(k): v for k, v in s["rules"]}
            self.stand_in.update({k: set(v) for k, v in s.get("stand_in", {}).items()})
            self.also, self.moved = set(s.get("also", ())), set(s.get("moved", ()))
        self.edges = [*sorted((here / "edges").glob(f"{name}.swift")), *sorted((here / "edges").glob(f"{name}+*.swift"))]
        self.learned = learned(name, self.face) if not os.environ.get("UNLEARNED") else None
        self.donors = donors(name) if not os.environ.get("NODONORS") else []
        self.elsewhere = [f.read_text() for n in sorted(below(name)) if (f := FACTORY / n / "there.swiftinterface").exists()]
        self.beside = set()  # modules that Darling's own sources of this one see without importing them
        self.there = self.interface() if self.own or self.edges else ""

    def say(self, *w):
        print(f"{self.name} {time.time() - self.begin:3.0f} s", *w, flush=True)

    def words(self):
        if self.own:
            out = list(self.own[0])
            if self.under and "-import-underlying-module" not in out:
                out.append("-import-underlying-module")
        else:
            out = [w if w != "TipKit" else self.name for w in compile_words("TipKit")[0]]
            out = [w.replace("swiftTipKit", f"swift{self.name}") for w in out] + (["-import-underlying-module"] if self.under else [])
        have = {w for w in out if w.startswith("-fmodule-map-file=")}
        out += [x for n in sorted(self.beside) for x in ("-import-module", n)]
        extra = [x for w in every_map() if w not in have and not w.endswith(f"/{self.name}.modulemap") for x in ("-Xcc", w)]
        extra += [x for f in folders() if self.own and f[-1] not in out for x in f]
        # Every other overlay that is imported would be asked for a name of its own, only so that it is loaded: what is really used of it is linked anyway
        return [*out[:2], "-disable-force-load-symbols", "-I", str(OURS), *out[2:], "-I", str(MODULES), *extra, *maps(), "-diagnostic-style=llvm"]  # ours come before the build's

    def interface(self):
        """What Darling's own sources of the module and the hand-written ones declare, in the words of the compiler: only the rest is generated"""
        to = self.folder / "there.swiftinterface"
        _, sources, folder = self.own or (None, [], BUILD)
        kept = [self.folder / n for n in self.kept()] if self.edges else []
        for k in kept:
            k.write_text((here / k.name).read_text())
        words, sources = self.words(), [*sources, *map(str, kept), *map(str, self.edges)]
        stamp = json.dumps([[s, (folder / s).stat().st_mtime_ns] for s in sources])
        if to.exists() and (self.folder / "there.stamp").exists() and (self.folder / "there.stamp").read_text() == stamp:
            return to.read_text()
        for _ in range(6):
            done = subprocess.run([*words, "-no-verify-emitted-module-interface", *SKIP, "-typecheck", "-emit-module-interface-path", str(to), *sources], capture_output=True, text=True, errors="replace", cwd=folder)
            lost = set(re.findall(r"(?:no such module|missing required module) '(\w+)'", done.stderr))
            described = [describe(x) for x in lost]
            if not lost and done.returncode:  # a class came in with somebody's headers, until its framework got a description of its own
                beside = {m for t in set(re.findall(r"cannot find type '(\w+)' in scope", done.stderr)) for m in described_with(t)} - self.beside - {self.name}
                self.beside |= beside
                described = beside
            if not lost and self.under and re.search(r"error: .* from module '[\w.]+' is not present in definition of", done.stderr):  # Darling's sources bring their own words for the C half
                self.under, described = False, [True]
            if not any(described):
                break
            words = self.words()
        if done.returncode or not to.exists():
            raise Stop("Darling's own sources or the hand-written ones don't compile here:\n" + "\n".join(l for l in done.stderr.splitlines() if "error:" in l)[:1500])
        (self.folder / "there.stamp").write_text(stamp)
        return to.read_text()

    # Written and repaired

    def kept(self):
        return "Kept.swift", "KeptLow.swift" if self.name in low() else "KeptFoundation.swift"

    def compile(self):
        self.file = file = self.folder / f"{self.name}Written.swift"
        kept = [self.folder / n for n in self.kept()]
        for k in kept:
            k.write_text((here / k.name).read_text())
        folder = self.own[2] if self.own else BUILD
        # Darling's own sources of the module are read, not compiled again: ours become objects of their own that are linked to what the build made
        ours, beside = [str(file), *map(str, kept), *map(str, self.edges)], [str((folder / s).resolve()) for s in self.own[1]] if self.own else []
        self.objects = [self.folder / f"{Path(f).stem}.{ARCH}.o" for f in ours]
        primary = [x for f in ours for x in ("-primary-file", f)]
        said = 0
        for n in range(int(os.environ.get("ROUNDS") or 60)):
            self.maker = maker = Maker(self.name, self.face, self.learned, [p.read_text() for p in self.edges], self.level, self.without, self.missing, self.stand_in, self.there, self.also, low() | {"Foundation"} if self.name == "Foundation" else low(), self.donors, self.elsewhere)
            maker.rules = self.rules
            maker.notices = [f"Some bodies are those of {c}." for c in sorted({c for _, c in self.donors})]
            text = maker.write()
            if self.under:
                text = text.replace("\npublic import ", f"\n@_exported public import {self.name}\npublic import ", 1)
            for x in self.moved:
                text = re.sub(rf"\b{re.escape(x)}\b", x.split(".")[1], text)
            for x, y in SAME.items():
                if self.name != y or x != y:
                    text = re.sub(rf"(?<![\w.]){x}\.(?=[A-Z])|(?<=import ){x}$", lambda m: y + m[0][len(x):], text, flags=re.M)
            file.write_text(alive(text))
            self.offset = len(text.split("\n")) - len(maker.lines) - 1
            words = self.words()
            module = OURS / f"{self.name}.swiftmodule"
            for step in (["-typecheck", *primary, *beside], ["-c", *primary, *beside, *[x for o in self.objects for x in ("-o", str(o))]], ["-emit-module", *SKIP, "-emit-module-path", str(module), "-o", str(module), *ours, *beside]):
                done = subprocess.run([*words, *step], capture_output=True, text=True, errors="replace", cwd=folder)
                found = re.findall(r"^(\S+?):(\d+):(\d+): error: (.*)$", done.stderr, re.M)
                if found or done.returncode:
                    break
            if not found:
                if done.returncode:
                    raise Stop("the compiler gave up:\n" + done.stderr[-3000:])
                self.say(f"round {n + 1}: everything that is left compiles")
                self.save()
                return
            if filled := self.fill(done.stderr):
                self.say(f"round {n + 1}: {len(found)} errors; {filled} requirements get a stand-in")
                continue
            before = json.dumps([sorted(map(str, self.level.items())), sorted(map(str, self.without.items())), sorted(self.missing), sorted(self.also), sorted(self.moved)])
            self.repair(found, n, done.stderr)
            self.save()
            if before == json.dumps([sorted(map(str, self.level.items())), sorted(map(str, self.without.items())), sorted(self.missing), sorted(self.also), sorted(self.moved)]) and not self.built:
                raise Stop("no more ideas")
        raise Stop("still errors after the last round")

    def save(self):
        self.state.write_text(json.dumps({"level": [[list(k), v] for k, v in self.level.items()], "without": [[list(k), sorted(v)] for k, v in self.without.items()], "rules": [[list(k), v] for k, v in self.rules.items()],
                                          "stand_in": {k: sorted(v) for k, v in self.stand_in.items()}, "also": sorted(self.also), "moved": sorted(self.moved)}))

    def fill(self, stderr):
        """What a protocol asks for and a type doesn't show: the compiler says it in notes. A stand-in for all types is better than losing the conformance."""
        asked_for = {m[1].strip() for m in re.finditer(r"^\S+?:\d+:\d+: note: protocol requires (?:function|property|initializer|subscript|static method|operator function|getter)[^']*'([^'(]+)[^']*'", stderr, re.M)}
        filled = 0
        for path, i in self.maker.infos.items():
            if i.kind == "protocol":
                for x in i.decl.body:
                    name = x.name.strip("`")
                    if name in asked_for and name not in self.stand_in[path]:
                        self.stand_in[path].add(name)
                        filled += 1
        return filled

    @staticmethod
    def rank(message):
        """What comes first: errors that others follow from. The others are looked at when these are gone."""
        if re.match(r"no such module|missing required module", message): return 0
        if re.search(r"expected|consecutive|attribute|cannot declare|reserved|must be declared|keyword|cannot be applied|unable to resolve type for _opaque|result builder must", message): return 1
        if re.search(r"cannot find type|no type named|is not a member type|inheritance from|has no member type", message): return 2
        if re.search(r"does not conform to protocol|does not imply conformance|redundant conformance|invalid redeclaration", message): return 3
        return 4

    def needs(self, name):
        """A module that isn't there"""
        if describe(name):
            self.built = True
            return self.say(f"{name}: only has headers, described for Swift")
        if face(name) and name not in self.above and not (OURS / f"{name}.swiftmodule").exists():
            self.say(f"{name} isn't there yet and comes first")
            if make(name, self.above):
                self.built = True
                return
        self.missing.add(name)

    def repair(self, found, n, stderr):
        maker, level, without, rules = self.maker, self.level, self.without, self.rules
        kinds, changed, foreign, examples, seen, self.built = Counter(), 0, [], defaultdict(list), set(), False
        first = min(self.rank(e[3]) for e in found)
        by = {(d.line, d.name): d for d in every(maker.tops)}
        for file, line, col, message in found:
            if self.rank(message) > first:
                continue
            if m := re.match(r"(?:no such module|missing required module) '(\w+)'", message):
                self.needs(m[1])
                changed += 1
                continue
            at = int(line) - 1 - self.offset
            if Path(file) == self.file and 0 <= at < len(maker.lines) and (m := re.match(r"(?:@_exported )?(?:public )?import (\w+)$", maker.lines[at][0])) and m[1] != self.name:
                self.missing.add(m[1])
                changed += 1
                continue
            if Path(file) != self.file or not 0 <= at < len(maker.lines) or not maker.lines[at][1]:
                foreign.append(f"{Path(file).name}:{line}: {message}")
                continue
            text, at = maker.lines[at]
            number, name, part = at
            if (m := re.match(r"no type named '(\w+)' in module '(\w+)'", message)) and m[2] != self.name and f"{m[2]}.{m[1]}" not in self.moved:  # Darling has it in another module
                self.moved.add(f"{m[2]}.{m[1]}")
                changed += 1
                continue
            if (m := re.match(r"no type named '(\w+)' in module '(\w+)'", message)) and f"{m[2]}.{m[1]}" in self.moved and f"{m[2]}.{m[1]}" in text:  # the same in this round
                changed += 1
                continue
            kind = re.sub(r"'[^']*'", "'…'", message)[:110]
            kinds[kind] += 1
            if kinds[kind] <= EXAMPLES:
                examples[kind].append(f"{message[:230]}\n              {text.strip()[:330]}")
            rules[(number, name)] = message
            if part == "head":
                d = by.get((number, name))
                if d is not None and d.kind != "extension" and re.search(r"invalid redeclaration|is ambiguous for type lookup", message) and "path" in d.more:
                    self.also.add(d.more["path"])  # there under another kind of declaration: a typealias, or from another file
                    changed += 1
                    continue
                m = re.search(r"does not conform to (?:protocol|inherited protocol) '([^']+)'|(?:cannot find type|no type named) '([^']+)'|'([^']+)' is not a member type of|inheritance from non-(?:named|protocol) type '([^']+)'|reference to generic type '([^']+)'|conformance of '[^']*' to protocol '([^']+)'|protocol '([^']+)'|type '[^']+' does not conform to '([^']+)'", message)
                culprit = next((g for g in m.groups() if g), None) if m else None
                above = clause(text.split("{")[0].strip())[1]
                named = [a for a in above if culprit and re.search(rf"\b{re.escape(culprit.split('.')[-1].split('<')[0])}\b", a)]
                if named:
                    for a in named:
                        without[(number, name)].add(re.sub(r"@\w+\s+", "", a).strip())
                    changed += 1
                    continue
            if at in seen:
                continue
            seen.add(at)
            hopeless = re.search(r"cannot find type|no type named|is not a member type|invalid redeclaration|ambiguous|does not conform to protocol|requires that|no 'async'|cannot be constructed", message)
            if part == "body" and re.search(r"(?:->|:)\s*some ", text.split("{")[0]):
                level[at] = 1000 if self.rank(message) < 3 else level.get(at, 0) + 10
            else:
                level[at] = 1000 if hopeless and part == "body" else level.get(at, 0) + 1
            changed += 1
        self.say(f"round {n + 1}: {len(found)} errors, {changed} repairs of the {('missing modules', 'wording', 'unknown types', 'conformances', 'rest')[first]}" + (f"; without {', '.join(sorted(self.missing))}" if self.missing else ""))
        for k, v in kinds.most_common(SHOW):
            print("        ", v, k)
            for e in examples[k]:
                print("            ", e)
        for l in foreign[:3]:
            print("         elsewhere:", l[:300])
        if foreign and not changed:  # an addition of ours is in the way of Darling's own sources: the one that has to do with what the message names
            names = {x.split(".")[-1].split("<")[0] for l in foreign for x in re.findall(r"'([^']+)'", l)}
            blamed = 0
            for block in re.split(r"^(?=\S+?:\d+:\d+: (?:error|warning): )", stderr, flags=re.M):
                if re.match(r"\S+?:\d+:\d+: error: ", block):
                    for file, line in re.findall(r"^(\S+?):(\d+):\d+: note: (?:found this candidate|candidate|'[^']+' previously declared here)", block, re.M):
                        at = int(line) - 1 - self.offset
                        if Path(file) == self.file and 0 <= at < len(maker.lines) and maker.lines[at][1] and level.get(maker.lines[at][1], 0) < 2:
                            level[maker.lines[at][1]] = 2
                            rules[maker.lines[at][1][:2]] = "in the way of Darling's own: " + block.split("\n")[0][:200]
                            blamed += 1
            twice = library.demangled({"_" + x for l in foreign for x in re.findall(r"multiple definitions of symbol '(\$s[^']+)'", l)})
            for text in twice.values():
                blamed += self.blame(text, "in the way of Darling's own: " + text[:200], 2)
            if blamed:
                return
            for text, at in maker.lines:
                if at and at[2] in ("head", "default", "body") and level.get(at, 0) < 2 and re.match(r"\s*(?:@\w+\s+)*extension ", text) and any(re.search(rf"\b{re.escape(x)}\b", text.split("{")[0]) for x in names):
                    level[at] = 2
                    rules[(at[0], at[1])] = "in the way of Darling's own: " + foreign[0][:200]
                    return
            for text, at in maker.lines:
                if at and level.get(at, 0) < 2 and any(re.search(rf"\b(?:func|var|init|subscript|static func|static var)\s+{re.escape(x)}\b", text) for x in names):
                    level[at] = 2
                    rules[(at[0], at[1])] = "in the way of Darling's own: " + foreign[0][:200]

    def blame(self, text, why, to=None):
        """Takes back what we wrote for a (demangled) name: first to a body that only says that it is missing, then altogether. How many declarations it hit."""
        written = {l[1][:2] for l in self.maker.lines if l[1]}
        by = {(d.line, d.name): d for d in every(self.maker.tops) if (d.line, d.name) in written}
        plain = lambda n: re.sub(r"^NS(?=[A-Z])", "", re.sub(r"<.*", "", n).strip("`"))
        if m := re.search(r"(?:protocol conformance descriptor for|protocol witness table for|protocol witness table accessor for|associated type witness table accessor for \S+ : \S+ in|protocol witness for .* in conformance|and conformance) (.+?) : ([\w.]+)", text):
            path, protocol, hit = library.entity(m[1])[0], m[2], 0
            also = {d.name.strip("`") for d in every(self.maker.tops) if d.kind == "typealias" and re.search(rf"=\s*(?:[\w.]+\.)?{re.escape(protocol.split('.')[-1])}\s*$", d.head)}  # other names of the protocol
            for k, d in by.items():
                if d.kind in ("struct", "class", "enum", "actor", "extension") and path and plain(d.more.get("path", "").split(".")[-1]) == plain(path[-1]):
                    for a in clause(d.head)[1]:
                        if a.split(".")[-1].split("<")[0] in {protocol.split(".")[-1], *also}:
                            self.without[k].add(re.sub(r"@\w+\s+", "", a).strip())
                            self.rules[k] = why
                            hit += 1
            if hit:
                return hit
        path, labels = library.entity(text)
        if not path:
            return 0
        def fits(d, whole):
            if d.name.strip("`") != path[-1] or labels is not None and d.kind in ("func", "init", "subscript") and tuple(p.label for p in signature(d).params) != labels:
                return False
            up = self.maker.full(d).split(".")[:-1]
            return not whole or [plain(x) for x in up[-1:]] == [plain(x) for x in path[-2:-1]]
        found = [k for k, d in by.items() if d.kind != "extension" and fits(d, True)] or [k for k, d in by.items() if d.kind != "extension" and len(path) > 1 and fits(d, False)]
        if "variable initialization expression" in text and len(path) > 1:  # a stored property of a type of Darling's: our initializers of the type can't begin with its value
            found = [k for k, d in by.items() if d.kind == "init" and plain(self.maker.full(d).split(".")[-2]) == plain(path[-2])]
        for k in found:
            part = "head" if by[k].kind in ("struct", "class", "enum", "actor", "protocol") else "body"
            self.level[(*k, part)] = max(to or 0, self.level.get((*k, part), 0) + 1) if self.level.get((*k, part), 0) < 10 else 1000
            self.rules[k] = why
        return len(found)

    def blame_type(self, name, why, kind=None):
        """Takes back what we wrote that speaks of a type"""
        written, hit = {l[1][:2] for l in self.maker.lines if l[1]}, 0
        for d in every(self.maker.tops):
            k = (d.line, d.name)
            if k in written and re.search(rf"\b{re.escape(name)}\b", d.head) and (kind is None or d.kind == kind and d.name != name):
                part = "head" if d.kind in ("struct", "class", "enum", "actor", "protocol") else "body"
                if d.kind == "extension":
                    self.without[k] |= {re.sub(r"@\w+\s+", "", a).strip() for a in clause(d.head)[1] if re.search(rf"\b{re.escape(name)}\b", a)}
                    if not re.search(rf"\b{re.escape(name)}\b", clause(d.head)[0] + clause(d.head)[2]):
                        hit += 1
                        continue
                    part = "head"
                self.level[(*k, part)] = 1000 if self.level.get((*k, part), 0) else 1 if part == "body" else 1000
                self.rules[k] = why
                hit += 1
        return hit

    # Linked

    def link(self):
        """Links, and takes back what needs a name that no library of Darling has, until nothing does: a library that asks for a name that isn't there would end every application that loads it"""
        for n in range(8):
            nobody = self.once()
            if not nobody:
                return
            who, hit = defaultdict(set), 0
            for o in self.objects:
                for name, users in library.users(o, nobody).items():
                    who[name] |= users
            texts = library.demangled({u for v in who.values() for u in v} | set(nobody))
            for name in nobody:
                said = texts.get(name, name)
                why = f"needs {said[:160]}, which Darling doesn't have"
                hits = self.blame(said, why) if "variable initialization expression" in said else sum(self.blame(texts[u], why) for u in who[name] if u in texts)
                if not hits and (m := re.match(r"_OBJC_(?:META)?CLASS_\$_(\w+)$", name) or re.match(r"(?:nominal type|protocol) descriptor for (?:\w+\.)*(\w+)$", said) or re.match(r"type metadata(?: accessor)? for (?:\w+\.)*(\w+)$", said)):
                    hits = self.blame_type(m[1], why)  # only the compiler's own helpers use it: whatever speaks of that type
                if not hits and (path := library.entity(said)[0]) and len(path) > 1:  # a class of Darling's that others can't be built on
                    hits = self.blame_type(path[-2], why, "class")
                hit += hits
            self.say(f"{len(nobody)} names that no library of Darling has: {', '.join(texts.get(x, x)[:110] for x in nobody[:3])}; {hit} declarations taken back")
            if not hit:
                raise Stop("needs names that no library of Darling has: " + ", ".join(f"{x} (in {', '.join(sorted(texts.get(u, u)[:80] for u in who[x])[:3])})" for x in nobody[:8]))
            self.save()
            self.compile()
        raise Stop("still needs names that no library of Darling has")

    @staticmethod
    def linker(command):
        """Runs the link; libraries that others pass on are looked up in Darling's folders"""
        where = library.index(ARCH)
        for _ in range(60):
            done = subprocess.run(command, capture_output=True, text=True, errors="replace", cwd=BUILD)
            lost = [m for m in set(re.findall(r"file not found: (/\S+) for architecture", done.stderr)) if library.real(m, where)] if done.returncode else []
            if not lost:
                return done
            if any(m.startswith("/usr/lib/system/") for m in lost):  # the linker names one after another
                lost = sorted(m for m in where if m.startswith("/usr/lib/system/"))
            command = [*command, *[f"-Wl,-dylib_file,{m}:{where[library.real(m, where)][0]}" for m in lost]]
        return done

    def once(self):
        out = self.folder / self.install.split("/")[-1]
        who, where = library.owners(ARCH), library.index(ARCH)
        mates, replaced = halves.other("swift", self.install, ARCH)  # the framework's Objective-C half, if objc/assemble.py has made one
        nm = lambda *how: {n for o in [*self.objects, *mates] for n in subprocess.run([str(library.NM), *how, "-j", str(o)], capture_output=True, text=True).stdout.split() if not n.endswith(":")}
        needed = sorted(nm("-u") - nm("--defined-only"))
        words = self.edge[1] if self.edge else commands("src/external/swift/TipKit.framework/Versions/A/TipKit")
        built(words)
        command, skip = [], False
        for w in words:
            if skip:
                skip = False
            elif w == "-o":
                skip = True
            elif w in replaced:
                continue
            elif self.edge:
                command.append(w)
            elif w.startswith("-Wl,-dylib_install_name,"):
                command.append(f"-Wl,-dylib_install_name,{self.install}")
            elif not (w.startswith("src/") and not w.endswith(".a")) and not w.endswith(("libswift_Concurrency.dylib", "libswiftCore.dylib", f"swiftTipKit.{ARCH}.swift.o")):
                command.append(w)
        command += [*map(str, self.objects), *mates]
        # Whoever uses the module asks for this name, so that the library is loaded (-autolink-force-load)
        force = f"__swift_FORCE_LOAD_$_swift{self.name}"
        if force not in nm("--defined-only") and force not in (original(self.install) if self.edge else ()):
            (self.folder / "force.c").write_text(f'extern const char force __asm__("{force}"); __attribute__((visibility("default"))) const char force = 0;\n')
            subprocess.run([str(LAB / "swift-compiler/usr/bin/clang"), "-target", f"{ARCH}-apple-macosx{TARGET}", "-c", str(self.folder / "force.c"), "-o", str(self.folder / f"force.{ARCH}.o")], check=True)
            command.append(str(self.folder / f"force.{ARCH}.o"))
        # Only what is needed: every name that the object lacks, looked up in all of Darling's libraries
        basics = ("/usr/lib/libSystem.B.dylib", "/usr/lib/libobjc.A.dylib", "/usr/lib/swift/libswiftCore.dylib", "/System/Library/Frameworks/Foundation.framework/Versions/C/Foundation", "/System/Library/Frameworks/CoreFoundation.framework/Versions/A/CoreFoundation")
        chosen, nobody = {b for b in basics if b in where}, []
        ours = original(self.install) | inside(self.edge[0]) if self.edge else ()
        for name in needed:
            homes = [h for h in who.get(name, []) if h != self.install]
            if name in ours:
                continue
            if not homes:
                nobody.append(name)
            elif not chosen & set(homes):
                public = [h for h in homes if "/PrivateFrameworks/" not in h and "iOSSupport" not in h]
                chosen.add(sorted(public or homes, key=len)[0])
        nobody = [n for n in nobody if n not in ("dyld_stub_binder", "___dso_handle", force)]
        (self.folder / "nobody.txt").write_text("".join(n + "\n" for n in nobody))
        if nobody:
            return nobody
        command += [*[str(where[c][0]) for c in sorted(chosen)], f"-mmacosx-version-min={TARGET}", "-Wl,-undefined,dynamic_lookup", "-o", str(out)]
        done = self.linker(command)
        if twice := set(re.findall(r"^duplicate symbol '([^']+)'", done.stderr, re.M)) if done.returncode else ():
            texts = library.demangled(twice)
            hit = sum(self.blame(texts.get(n, n), "Darling has it already: " + texts.get(n, n)[:160], 2) for n in sorted(twice))
            self.say(f"{len(twice)} names that are there twice, like {', '.join(texts.get(n, n)[:80] for n in sorted(twice)[:2])}; {hit} declarations taken back")
            if hit:
                self.save()
                self.compile()
                return self.once()
        if done.returncode:
            raise Stop("linking failed:\n" + "\n".join(l for l in done.stderr.splitlines() if "warning" not in l)[-3000:])
        if second := self.second_names(out):
            listed = self.folder / "second-names.txt"
            listed.write_text("".join(f"{ours} {theirs}\n" for theirs, ours in sorted(second.items())))
            done = self.linker([*command, f"-Wl,-alias_list,{listed}"])
            if done.returncode:
                raise Stop("linking with second names failed:\n" + "\n".join(l for l in done.stderr.splitlines() if "warning" not in l)[-2000:])
            self.say(f"{len(second)} names of macOS's are there under a second name")
        subprocess.run([str(BUILD / "src/buildtools/adhoc-sign"), "--identifier=", str(out)], check=True)
        self.out = out

    def second_names(self, out):
        """{macOS's name: ours} for what is there but for the mark of an extension: macOS made one module of two (SwiftUI's core), so what the outer half adds to a type of the inner
        is marked "extension in", and in Darling, where both are one from the start, it isn't. The kind, the type and the arguments are the same, so the name is all that differs."""
        have = set(library.exports(out, ARCH))
        lists = {t for _, _, t in self.homes if t} | {t for t in [SHARE.parent / "tbd" / f"{self.name}Core.tbd"] if t.exists()}  # and what the inner half exports
        wanted = set().union(*map(exported, lists)) - have
        plain = lambda text: re.sub(rf"\(extension in {self.name}(?:Core)?\):", "", text)
        ours = defaultdict(list)
        for n, text in library.demangled(sorted(have)).items():
            ours[plain(text)].append(n)
        # the last letters are the kind of thing a name stands for: these must agree too
        return {n: hits[0] for n, text in library.demangled(sorted(wanted)).items() if "extension in" in text and len(hits := ours.get(plain(text), [])) == 1 and hits[0][-2:] == n[-2:]}

    def lay(self):
        root = PARTS / "libexec/darling"
        place = root / self.install.lstrip("/")
        place.parent.mkdir(parents=True, exist_ok=True)
        new = place.with_name(place.name + ".new")
        new.unlink(missing_ok=True)
        new.write_bytes(self.out.read_bytes())
        new.chmod(0o755)
        new.replace(place)
        if ".framework/Versions/" in self.install:
            top = place.parent.parent.parent
            for link, to in ((top / "Versions/Current", place.parent.name), (top / place.name, f"Versions/Current/{place.name}")):
                if not link.is_symlink() and not link.exists():
                    link.symlink_to(to)
        halves.leave("swift", self.install, ARCH, [*self.objects, *[f for f in [self.folder / f"force.{ARCH}.o"] if f.exists()]])
        self.say("laid into", place.relative_to(root))
        for other, count, _ in self.homes[1:]:
            self.pass_on(other)

    def pass_on(self, other):
        """The module's second home hands out what is in the first"""
        where = library.index(ARCH)
        at = PARTS / "libexec/darling" / other.lstrip("/")
        if library.real(other, where) == self.install:  # a link
            return
        if other in where and self.install in library.reexports(where[other][0], ARCH):
            return
        edge = link_edge(other)
        command, skip = [], False
        for w in edge[1] if edge else commands("src/external/swift/TipKit.framework/Versions/A/TipKit"):
            if skip:
                skip = False
            elif w == "-o":
                skip = True
            elif edge:
                command.append(w)
            elif w.startswith("-Wl,-dylib_install_name,"):
                command.append(f"-Wl,-dylib_install_name,{other}")
            elif not w.startswith("src/") and not w.endswith((".dylib", ".o")):
                command.append(w)
        if edge:
            built(edge[1])
        out = self.folder / ("second-" + other.split("/")[-1])
        done = self.linker([*command, f"-mmacosx-version-min={TARGET}", "-Wl,-reexport_library," + str(self.out), str(where["/usr/lib/libSystem.B.dylib"][0]), "-o", str(out)])
        if done.returncode:
            raise Stop(f"{other} can't pass it on:\n" + "\n".join(l for l in done.stderr.splitlines() if "warning" not in l)[-1500:])
        subprocess.run([str(BUILD / "src/buildtools/adhoc-sign"), "--identifier=", str(out)], check=True)
        at.parent.mkdir(parents=True, exist_ok=True)
        new = at.with_name(at.name + ".new")
        new.unlink(missing_ok=True)
        new.write_bytes(out.read_bytes())
        new.chmod(0o755)
        new.replace(at)
        self.say("handed out by", other, "too")

    # How much of it is there

    def measure(self, before):
        have = set(library.exports(self.out, ARCH))
        whole = set(have)
        for r in library.reexports(self.out, ARCH):
            whole |= library.whole(r, library.index(ARCH), ARCH) or set()
        report = {"module": self.name, "kind": self.kind, "seconds": round(time.time() - self.begin), "lines": len(self.maker.lines), "left": self.maker.left, "grafted": sorted(self.maker.grafted), "how": self.maker.finished()}
        if gone := sorted(before - have):
            self.say(f"CAREFUL: {len(gone)} names that were there before are gone: " + ", ".join(gone[:5]))
            (self.folder / "gone.txt").write_text("\n".join(gone) + "\n")
        report["gone"] = len(gone)
        if self.tbd:
            wanted = set().union(*(exported(t) for _, _, t in self.homes if t))
            report["names"] = [len(wanted & have), len(wanted)]
            (self.folder / "lacking.txt").write_text("\n".join(sorted(wanted - have)) + "\n")
        asked = {}
        for home, _, _ in self.homes:
            for n, apps in asked_of(home).items():
                if home == self.install or re.match(r"_\$s", n):
                    asked.setdefault(n, set()).update(apps)
        if asked:
            lost = {k: v for k, v in asked.items() if k not in whole}
            apps, short = set().union(*asked.values()), set().union(*lost.values()) if lost else set()
            report |= {"asked": [len(asked) - len(lost), len(asked)], "apps": [len(apps) - len(short), len(apps)]}
            self.say(f"{len(apps)} surveyed apps ask for {len(asked)} names of it, {len(lost)} are not here; {len(apps - short)} apps find all")
            (self.folder / "asked-lacking.txt").write_text("".join(f"{len(v)}\t{k}\t{' '.join(sorted(v))}\n" for k, v in sorted(lost.items(), key=lambda x: -len(x[1]))))
            for k, v in sorted(lost.items(), key=lambda x: -len(x[1]))[:SHOW]:
                print("        ", len(v), k)
        left = [l for l in self.maker.left if not l["clients"]]
        (self.folder / "report.json").write_text(json.dumps(report, indent=1))
        every_one = sum(d.kind not in ("import",) for d in every(self.maker.tops))
        self.say(f"{self.kind}: {every_one - len(left)} of macOS's {every_one} public declarations, {len(self.maker.lines)} lines written{f", {len(self.maker.grafted)} bodies from open source" if self.maker.grafted else ""}; left out: {len(left)}" + (": " + ", ".join(l["name"] for l in left[:8]) if left else ""))
        return report


def every(decls):
    for d in decls:
        yield d
        if isinstance(d.body, list):
            yield from every(d.body)


@lru_cache(None)
def exported(tbd):
    text = tbd.read_text()
    target, wanted = {"arm64": "arm64e-macos", "x86_64": "x86_64-macos"}[ARCH], set()
    for part in re.split(r"\n  - targets:", text[text.index("exports:"):] if "exports:" in text else "")[1:]:
        if target in part.split("]")[0]:
            for block in re.findall(r"(?<!weak-)symbols:\s*\[(.*?)\]", part, re.S):
                wanted |= {a or b for a, b in re.findall(r"'([^']+)'|([^\s,']+)", block)}
    return wanted


@lru_cache(None)
def survey():
    out = defaultdict(lambda: defaultdict(set))
    for f in (SHARE.parent / "demand").rglob("*.json"):
        d = json.loads(f.read_text())
        for hard in ("hard", "weak"):
            for lib, names in (d.get(hard) or {}).items():
                for n in names:
                    out[lib][n].add(f.stem)
    return out


@lru_cache(None)
def original(install):
    """The names that Darling's own library has, without what the factory laid down: from what the build made, or the nightly"""
    out, edge = set(), link_edge(install)
    for p in ([BUILD / edge[0]] if edge else []) + [library.NIGHTLY / install.lstrip("/")]:
        if p.exists() and not (out and edge):
            out |= set(library.exports(p, ARCH))
    return frozenset(out)


def asked_of(install):
    return survey().get(install, {})


@lru_cache(None)
def imports(name):
    return list(dict.fromkeys(re.findall(r"^(?:@\w+ )*(?:public )?import (?:\w+ )?(\w+)", face(name), re.M)))


# Swift's own libraries, which are open source and come with the compiler
NEVER = {"Swift", "Builtin", "Darwin", "RealityFoundation", "_Concurrency", "_StringProcessing", "SwiftOnoneSupport", "_SwiftConcurrencyShims", "Synchronization", "_Builtin_float", "RegexBuilder", "Distributed", "Cxx", "CxxStdlib", "Observation"}


def order(wanted):
    """What to make in which sequence: whatever a module imports comes before it, as far as the factory can write it and hasn't yet. [(name, {names it waits for})]"""
    out, state = [], {}
    def visit(name):
        state[name], waits = 1, set()
        for i in sorted(imports(name)):
            if i == name or i in NEVER or not face(i):
                continue
            if i not in state and not (OURS / f"{i}.swiftmodule").exists():
                visit(i)
            if state.get(i) == 2:
                waits.add(i)
        state[name] = 2
        out.append((name, waits))
    for name in wanted:
        if name not in state and name not in NEVER and name not in IN and face(name):
            visit(name)
    return out


def meant_to_go(name):
    """Names of Darling's own that somebody has looked at and that go on purpose: edges/MODULE.gone"""
    file = Path(__file__).resolve().parent / "edges" / f"{name}.gone"
    return {l for l in file.read_text().split("\n") if l and l[0] != "#"} if file.exists() else set()


def make(name, above=()):
    try:
        m = Module(name, above)
        before = set(original(m.install))
        m.compile()
        m.link()
        if gone := sorted(before - set(library.exports(m.out, ARCH))):  # what Darling has stays, whatever else comes
            (m.folder / "gone.txt").write_text("\n".join(gone) + "\n")
            meant = meant_to_go(name)
            if [n for n in gone if n not in meant and not re.search(r"C(?:Mu|Mm|Mo|N)$", n)]:
                raise Stop(f"{len(gone)} names that Darling has would be gone; not laid down: " + ", ".join(gone[:6]))
        if not os.environ.get("DRY"):
            m.lay()
        m.measure(before)
        if os.environ.get("KEEP"):
            keep(m)
        return m
    except Stop as e:
        print(f"{name}: STOPPED: {e}", flush=True)
        (FACTORY / name).mkdir(parents=True, exist_ok=True)
        (FACTORY / name / "report.json").write_text(json.dumps({"module": name, "stopped": str(e)[:2000]}))
        return None
    except Exception:
        print(f"{name}: STOPPED by a mistake of the factory itself:\n" + traceback.format_exc()[-1500:], flush=True)
        (FACTORY / name / "report.json").write_text(json.dumps({"module": name, "stopped": traceback.format_exc()[-1500:]}))
        return None


def keep(m):
    raise Stop("KEEP: not written yet")


if __name__ == "__main__":
    todo = order(sys.argv[1:]) if not os.environ.get("ALONE") else [(n, set()) for n in sys.argv[1:]]
    if len(todo) > len(sys.argv) - 1:
        print(f"{len(todo)} modules, in this order: " + " ".join(n for n, _ in todo), flush=True)
    with ThreadPoolExecutor(int(os.environ.get("JOBS") or 1)) as pool:
        runs = {}
        def go(name, waits):
            for w in waits:
                if w in runs:
                    runs[w].result()
            return make(name)
        for name, waits in todo:
            runs[name] = pool.submit(go, name, waits)
        done = {n: r.result() for n, r in runs.items()}
    if len(done) > 1:
        print(f"{sum(d is not None for d in done.values())} of {len(done)} modules are there" + ("" if all(done.values()) else "; not: " + ", ".join(n for n, d in done.items() if d is None)))
    sys.exit(0 if all(done.values()) else 1)
