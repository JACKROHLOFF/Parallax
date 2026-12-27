#!/usr/bin/env python3
"""hand.py: the engineer's hand. From a changed source to the verdict in one step, so that a repair costs thinking and not handling.

  hand.py try [APP...]          what was changed in LAB/src/next since the last kept version is built into a version of its own (exp/parts/try), then: its new tests before and after, the tests that mention
                                what was changed, the quick laws, and the applications named, twice, before and after. What the old version answered once isn't asked again.
                                TESTS=0 without the tests   ALL=1 every test   ONLY=PATTERN these tests   LAWS=all with the slow laws   RUNS=2 of each application
  hand.py keep NUMBER-NAME      the change becomes a commit, a patch (its text comes from standard input: the first line is the title) and a version that the mill knows and later tries compare with
  hand.py why APP...            everything that the machine can find out about an application by itself: run, border recording, strict memory step by step; prints the cases (STATE=v39: on this version)
  hand.py get APP...            fetches applications and unpacks them in LAB/apps/look, to read their files (they run in the sandbox only)
  hand.py whole NAME            lays what Darling's own install step made of the whole build (LAB/exp/whole-installed, cloud/buildall.sh) under the last kept version: pieces that the version hasn't got are otherwise
                                taken from the package that the lab lays everything over, however old it is
  hand.py state NAME PARTS COMMIT [TESTS.tsv]   makes a version known that wasn't kept with this program

The verdict says "nothing found" and never "nothing lost": what the tests and applications don't do isn't seen."""
import fcntl, hashlib, collections, json, os, pickle, re, shutil, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent; LAB = Path(os.environ.get("LAB", "/srv/lab")); NEXT, WORK, BUILD = LAB / "src/next", LAB / "src/darling-work", LAB / "devbuild"; CACHE = LAB / "cache/hand"; R = Path(os.environ.get("R", "/srv/lab/src/work/desktop-config"))
DEV = R / "lab"; PATCHES = Path("/srv/work/lead/lab/parallel/lead/patches"); PY = LAB / "tools/bin/python3"; sys.path.insert(0, str(HERE.parent / "intelligence")); sys.dont_write_bytecode = True
WIDE = {"CoreFoundation", "Foundation", "libobjc.A.dylib", "dyld", "libsystem_kernel.dylib", "libsystem_c.dylib", "libsystem_malloc.dylib", "libdispatch.dylib", "mldr", "darlingserver"}
git = lambda *a, **k: subprocess.run(["git", *a], cwd=NEXT, capture_output=True, text=True, **k).stdout
say = lambda *a: print(*a, flush=True)


def states(): return json.loads((CACHE / "states.json").read_text()) if (CACHE / "states.json").exists() else []


def written():
    """The Swift modules that the factory wrote, by what is in them"""
    edges = DEV / "factory/swift/edges"; by_hand = lambda n: b"".join(f.read_bytes() for f in (*edges.glob(f"{n}.swift"), *sorted(edges.glob(f"{n}+*.swift")), *edges.glob(f"{n}.bodies")))
    return {f.name[:-7]: hashlib.sha256(f.read_bytes() + by_hand(f.name[:-7])).hexdigest()[:16] for f in sorted((DEV / "factory/swift/written").glob("*.tar.xz"))}


def written_tool():
    return hashlib.sha256(b"".join((DEV / "factory/swift" / n).read_bytes() for n in ("written.py", "build.py")) + b"".join(f.read_bytes() for f in sorted((DEV / "factory/swift/edges").glob("*.[sb]*")))).hexdigest()[:16]


def lay_written(base, parts, laid=()):
    """The modules written again since the base version, and those that belong to a library which the build has just laid down without them"""
    old = base.get("written"); once = os.environ.get("AGAIN", "").split()  # AGAIN="StoreKit AppIntents": written.py itself has changed for these
    # What the base version has less than nine tenths of is laid again too, once: written.py may have learned since how to fit it in (its hash is in the state)
    short = [] if base.get("written tool") == written_tool() else re.findall(r"^  (\w+) +[1-9]\d* of", subprocess.run([str(PY), "-B", str(DEV / "factory/swift/reached.py"), Path(base["parts"]).name], capture_output=True, text=True, cwd=LAB).stdout, re.M)
    todo = [n for n, h in written().items() if n in laid or n in once or n in short or old is not None and old.get(n) != h]
    for n in todo:
        out = subprocess.run([str(PY), "-B", str(DEV / "factory/swift/written.py"), "again", n], env={**os.environ, "PARTS": str(parts)}, capture_output=True, text=True, cwd=LAB)
        if "1 of 1 built" not in out.stdout: sys.exit(f"{n} DOESN'T BUILD\n" + (out.stdout + out.stderr)[-1500:])
    # And what the new version itself is short of, for whatever reason. Which ones the base is short of says too little: CloudKit was wholly missing there, had been laid by hand in one trial and was gone again in the next
    for n in {l.split()[0] for l in short_modules(parts)} - set(todo):
        out = subprocess.run([str(PY), "-B", str(DEV / "factory/swift/written.py"), "again", n], env={**os.environ, "PARTS": str(parts)}, capture_output=True, text=True, cwd=LAB); todo.append(n)
        if "1 of 1 built" not in out.stdout: say(f"{n} is short of names and doesn't build")
    if todo: subprocess.run(["chown", "-R", "lab", str(parts)]); say("written again:", ", ".join(todo))
    for l in short_modules(parts): say("SHORT OF NAMES:", l.strip())


def short_modules(parts):
    """The written modules of which programs don't get what the factory made (factory/swift/reached.py, 2 s)"""
    return [l for l in subprocess.run([str(PY), "-B", str(DEV / "factory/swift/reached.py"), parts.name], capture_output=True, text=True, cwd=LAB).stdout.split("\n") if l.startswith("  ")]


def lacking(name, parts):
    """{what the surveyed applications ask this version for in vain: which ones} (compat/demand/demand.py, 6 s)"""
    f = CACHE / f"lacks-{name}.tsv"; package = Path(os.path.realpath(LAB / "builds/all95-lab/darling")) / "opt/libexec/darling"
    subprocess.run([str(PY), "-B", str(DEV / "compat/demand/demand.py"), str(LAB / "scratch/needs"), str(package), str(Path(parts) / "libexec/darling")], env={**os.environ, "ARCH": "x86_64", "TSV": str(f)}, capture_output=True, check=True)
    return {tuple(l.split("\t")[1:-1]): l.split("\t")[-1] for l in f.read_text().split("\n") if l}


def demand(base, parts):
    """Nothing that a program could use before may be gone: against the base, and against the trial before this one (what that one had was laid by hand, or the tools have changed)"""
    now, last = lacking("try", parts), CACHE / "lacks-last.json"; had = {tuple(k) for k in json.loads(last.read_text())} if last.exists() else set(); old = lacking(base["name"], base["parts"])
    say(f"names that applications ask for in vain: {len(now)}, in {base['name']} {len(old)}")
    for what, before in ((base["name"], set(old)), ("the trial before", had)):
        gone = [k for k in now if before and k not in before]
        if gone: say(f"  LOST since {what}: {len(gone)}:", "; ".join(f"{k[-1]} ({now[k][:40]})" for k in gone[:5]))
    last.write_text(json.dumps(list(now)))


def whole_and_open(base, parts, laid=()):
    """What a version needs besides the libraries that were changed: the Swift modules written again, no part that is older than the build, no empty function before a working one"""
    lay_written(base, parts, laid); out = subprocess.run([str(PY), "-B", str(HERE / "leftover.py"), parts.name, "lay"], capture_output=True, text=True, cwd=LAB).stdout.split("\n")
    if older := [l.split()[0] for l in out if l.startswith("  ")]: say(f"{len(older)} parts were older than the build:", ", ".join(Path(o).name for o in older[:8]))
    pass_on(parts); twins(parts); unshadow(parts); framework_links(parts)


def twins(parts):
    """The package has some libraries at two places (libBNNS in usr/lib and in Accelerate's vecLib), the build names only one of them, and programs read the other: that one stayed the old library in every version until
    26 December. What was the same file in the package is the same file in the version: the newest of them"""
    package = Path(os.path.realpath(LAB / "builds/all95-lab/darling")) / "opt/libexec/darling"; top = parts / "libexec/darling"; f = CACHE / f"twins-{package.parents[2].name[:32]}.json"
    if not f.exists():
        sizes, same = {}, []
        for x in package.rglob("*"):
            if x.is_file() and not x.is_symlink() and x.stat().st_size > 4096 and (x.suffix == ".dylib" or ".framework/" in str(x) and not x.suffix): sizes.setdefault((x.name, x.stat().st_size), []).append(x)
        for xs in sizes.values():
            by = {}
            for x in xs if len(xs) > 1 else (): by.setdefault(hashlib.sha256(x.read_bytes()).hexdigest(), []).append(str(x.relative_to(package)))
            same += [v for v in by.values() if len(v) > 1]
        f.write_text(json.dumps(same))
    done = []
    for group in json.loads(f.read_text()):
        there = [top / g for g in group if (top / g).is_file() and not (top / g).is_symlink()]
        if not there: continue
        new = max(there, key=lambda x: x.stat().st_mtime); what = new.read_bytes()
        for g in group:
            x = top / g
            if x.is_symlink() or x.is_file() and x.read_bytes() == what: continue
            x.parent.mkdir(parents=True, exist_ok=True); x.unlink(missing_ok=True); shutil.copy2(new, x); done.append(g)
    if done: subprocess.run(["chown", "-R", "lab", str(parts)]); say(f"{len(done)} second places of the same library:", ", ".join(done[:6]))


def framework_links(parts):
    """A framework is opened by its short paths too (Name.framework/Name, Versions/Current/Name). The package has these links; what the build lays down new has only the library (MobileKeyBag wasn't found, 26 December)"""
    package = Path(os.path.realpath(LAB / "builds/all95-lab/darling")) / "opt/libexec/darling"; top = parts / "libexec/darling"; done = []
    for f in top.glob("System/**/*.framework"):
        r = f.relative_to(top); have = lambda x: any(os.path.lexists(q / r / x) for q in (package, top)); versions = [v for v in f.glob("Versions/*") if v.is_dir() and not v.is_symlink() and (v / f.stem).is_file()]
        if not versions or f.is_symlink(): continue
        for x, to in (("Versions/Current", versions[0].name), (f.stem, f"Versions/Current/{f.stem}"), *([("Resources", "Versions/Current/Resources")] if (versions[0] / "Resources").is_dir() else [])):
            if not have(x): (f / x).symlink_to(to); subprocess.run(["chown", "-h", "lab", str(f / x)]); done.append(f.stem)
    if done: say("links of frameworks laid:", ", ".join(sorted(set(done))))


def pass_on(parts):
    """Second paths for Mac Catalyst, and what ready-made libraries hand on (mac-suite/tools/ready_made.py)"""
    done = subprocess.run([str(PY), "-B", str(DEV / "mac-suite/tools/ready_made.py"), str(parts), str(Path(os.path.realpath(LAB / "builds/all95-lab/darling")) / "opt"), str(WORK)], capture_output=True, text=True, check=True).stdout.split("\n")
    if any(done): subprocess.run(["chown", "-hR", "lab", str(parts)]); say(f"{len([d for d in done if d])} second paths and passed-on libraries laid")


def unshadow(parts):
    """An empty function of the factory's that stands before a working one of another library: that library's is handed on (compat/demand/shadowed.py, factory/objc/assemble.py hand_on)"""
    subprocess.run([str(PY), "-B", str(DEV / "compat/demand/shadowed.py"), parts.name], capture_output=True, cwd=LAB); found = json.loads((LAB / "scratch/shadowed.json").read_text())
    names = [Path(l).name for l in found if "SystemConfiguration" not in l]  # IOKit only passes on what SystemConfiguration has
    if not names: return
    subprocess.run([str(PY), "-B", str(DEV / "factory/objc/assemble.py"), "again", *names], env={**os.environ, "PARTS": str(parts), "AT_ONCE": "1", "JOBS": "2", "ASK": "0"}, capture_output=True); subprocess.run(["chown", "-R", "lab", str(parts)])
    say("working functions were hidden by empty ones:", ", ".join(f"{Path(l).name} {len(f)}" for l, f in found.items() if Path(l).name in names))


def add_state(name, parts, commit, tests=None):
    CACHE.mkdir(parents=True, exist_ok=True); (CACHE / "states.json").write_text(json.dumps([s for s in states() if s["name"] != name] + [{"name": name, "parts": str(Path(parts).resolve()), "commit": git("rev-parse", commit).strip(), "written": written(), "written tool": written_tool()}], indent=1))
    if tests: (CACHE / f"tests-{name}.tsv").write_text(Path(tests).read_text())


def plan():
    """source -> what is installed from it, and where: read from the build's own plan"""
    f, plan_ = CACHE / "plan.pickle", BUILD / "build.ninja"; stamp = (plan_.stat().st_size, 2)
    if f.exists() and (p := pickle.loads(f.read_bytes()))["stamp"] == stamp: return p
    where = {}
    for c in BUILD.rglob("cmake_install.cmake"):
        for to, files in re.findall(r'file\(INSTALL DESTINATION "\$\{CMAKE_INSTALL_PREFIX\}/([^"]+)" TYPE \w+(?: PERMISSIONS[^"]*)?(?: FILE_PERMISSIONS[^"]*)? FILES((?: "[^"]+")+)\)', c.read_text(errors="replace")):
            for x in re.findall(r'"([^"]+)"', files):
                if x.startswith(str(BUILD) + "/"): where.setdefault(x[len(str(BUILD)) + 1:], f"{to}/{Path(x).name}")
    obj, goes = {}, collections.defaultdict(set)
    for l in plan_.open(errors="replace"):
        if not l.startswith("build "): continue
        head, _, tail = l[6:].partition(": "); outs = [o for o in head.replace("|", " ").split() if not o.startswith("$")]; ins = tail.split("||")[0].replace("|", " ").split()[1:]
        if outs and outs[0].endswith(".o"):
            for i in [x for x in ins if x.endswith(".swift")] or ins[:1]: obj.setdefault(i.replace(str(WORK) + "/", ""), []).append(outs[0])  # a Swift module is compiled in one go, out of all its sources
        else:
            made = {o.replace(str(BUILD) + "/", "") for o in outs if not o.endswith((".interface", ".cmake", ".h", "stamp"))}  # what lipo joins has several outputs, the stamp first
            for i in ins:
                if made and not i.endswith((".h", ".interface", ".cmake", ".txt")): goes[i.replace(str(BUILD) + "/", "")] |= made
    p = {"stamp": stamp, "where": where, "obj": obj, "goes": dict(goes)}; CACHE.mkdir(parents=True, exist_ok=True); f.write_bytes(pickle.dumps(p)); return p


def libraries(sources):
    """{installed file in the build: its path in the parts}, and what no library is known for"""
    p = plan(); found, lost = {}, []
    for s in sources:
        near = [x for x in (s, s.replace("src/external/OpenSwiftUI/", "src/external/swift/openswiftui-stage/")) if x in p["obj"]][:1]  # SwiftUI is compiled from a copy that the build puts together
        for up in list(Path(s).parents)[:3] if s.endswith((".h", ".inc", ".def", ".patch")) and not near else []:  # what isn't compiled itself belongs to what lies beside it, or above
            near = near or [x for x in p["obj"] if x.startswith(str(up) + "/")][:1]
        seen, todo, hit = set(), [o for n in near for o in p["obj"][n]], False
        while todo:
            o = todo.pop()
            if o in seen: continue
            seen.add(o)
            if o in p["where"] and ("/libexec/darling/" in "/" + p["where"][o] or p["where"][o] in ("bin/darlingserver", "bin/darling")): found[o] = p["where"][o]; hit = True; continue
            todo += p["goes"].get(o, ())
        if not hit: lost.append(s)
    return found, lost


def changes(base):
    """The files of Darling's source that differ from the base version. Its .gitignore hides new files in tests/, so they are asked for by name"""
    all_ = git("diff", "--name-only", base["commit"]) + git("ls-files", "--others", "--exclude-standard") + git("ls-files", "--others", "-i", "--exclude-standard", "--", "tests")
    return sorted({f for f in all_.split("\n") if f.startswith(("src/", "tests/", "cmake/", "tools/", "Developer/", "framework-include/", "framework-private-include/"))})


def indexed(args, index, **more): return subprocess.run(["git", *args], cwd=NEXT, env={**os.environ, "GIT_INDEX_FILE": str(index)}, capture_output=True, text=True, check=True, **more).stdout.strip()


def snapshot(files):
    """Darling's source as it is this moment, as a commit that no branch knows: what is tried is written down, so that what is changed while the tests run doesn't get into the version unseen"""
    index = CACHE / "snapshot.index"; indexed(["read-tree", "HEAD"], index)
    if files: indexed(["add", "-A", "-f", "--", *files], index)
    commit = git("commit-tree", indexed(["write-tree"], index), "-p", "HEAD", "-m", "as tried").strip(); (CACHE / "tried").write_text(commit); return commit


def commit_some(before, snap, own, title):
    """These files as they are in the snapshot, on top of another commit. The working folder isn't touched"""
    index = CACHE / "snapshot.index"; indexed(["read-tree", before], index)
    for f in own:
        entry = git("ls-tree", snap, "--", f).split()
        if entry: indexed(["update-index", "--add", "--cacheinfo", f"{entry[0]},{entry[2]},{f}"], index)
        else: indexed(["update-index", "--force-remove", f], index)
    return git("commit-tree", indexed(["write-tree"], index), "-p", before, "-m", title).strip()


def linux_paths(f, base):
    """A program or library of the Linux side looks for its libraries where the one that it replaces does"""
    if f.open("rb").read(4) != b"\x7fELF": return
    fix = next(Path("/nix/store").glob("*patchelf-0*/bin/patchelf")); r = f.relative_to(LAB / "exp/parts/try").with_name(f.name.removesuffix(".new")); old = next(p for p in (Path(base["parts"]) / r, Path(os.path.realpath(LAB / "builds/all95-lab/darling")) / "opt" / r) if p.exists()); ask = lambda *a: subprocess.run([str(fix), *a], capture_output=True, text=True).stdout.strip()
    ask("--set-rpath", ask("--print-rpath", str(old)), str(f)); ask("--set-interpreter", inner, str(f)) if (inner := ask("--print-interpreter", str(old))) else None


def build(base, files):
    sources = [f for f in files if "/tests/" not in f]; libs, lost = libraries(sources); parts = LAB / "exp/parts/try"
    listed = CACHE / "laid.json"; before = json.loads(listed.read_text()) if listed.exists() else []; listed.write_text(json.dumps(files))
    for f in [*files, *sorted(set(before) - set(files))]:  # and what the last attempt had and this one hasn't: a file taken back stayed in the build otherwise (26 December)
        a, b = NEXT / f, WORK / f
        if not a.exists(): b.unlink(missing_ok=True); continue
        b.parent.mkdir(parents=True, exist_ok=True)
        if a.is_symlink():  # the folders with headers for programs are links
            if not b.is_symlink() or os.readlink(a) != os.readlink(b): b.unlink(missing_ok=True); b.symlink_to(os.readlink(a))
            continue
        if not b.exists() or a.read_bytes() != b.read_bytes(): b.write_bytes(a.read_bytes())
    if any(Path(f).name == "CMakeLists.txt" or f.endswith(".cmake") for f in sources):  # what the build consists of has changed: what is new in it is built, and leftover.py lays it down
        subprocess.run(["bash", str(LAB / "devbuild.sh"), "build", "build.ninja"], cwd=LAB, env={**os.environ, "PLAIN_NINJA": "1", "JOBS": "4"}, capture_output=True); libs, lost = libraries(sources)
        # new is what the last kept version hasn't, and not what the last attempt hadn't: after a failed attempt three finished libraries were left out in silence (26 December)
        old = Path(base["parts"]), Path(os.path.realpath(LAB / "builds/all95-lab/darling"))
        for o, to in plan()["where"].items():
            if not any(os.path.lexists(r / to) for r in (*old, old[1] / "opt")): libs[o] = to; say("new in the build:", o)
        lost = [l for l in lost if not l.endswith(("CMakeLists.txt", ".cmake"))]
    (CACHE / "not-built").write_text("\n".join(l for l in lost if "/tests/" not in l and not l.startswith("tests/") and re.search(r"\.(c|m|mm|cpp|cc|S|s|swift)$", l)))
    if lost: say("NO LIBRARY KNOWN for", ", ".join(lost), "- they are not in this version")
    subprocess.run(["rm", "-rf", str(parts)]); subprocess.run(["cp", "-al", base["parts"], str(parts)], check=True)
    if not libs: whole_and_open(base, parts); return parts, []
    make = lambda: subprocess.run(["nice", "ninja", "-C", str(BUILD), "-j4", *libs], capture_output=True, text=True, errors="replace")
    out = make()
    if out.returncode and "Configuring incomplete" in out.stdout:  # a file more or less: the plan is made anew, and that needs the environment in which it was made first
        subprocess.run(["bash", str(LAB / "devbuild.sh"), "build", "build.ninja"], cwd=LAB, env={**os.environ, "PLAIN_NINJA": "1", "JOBS": "4"}, capture_output=True); out = make()
    (CACHE / "build.log").write_text(out.stdout)
    if out.returncode: sys.exit("DOESN'T BUILD (all of it: cache/hand/build.log)\n" + "\n".join([l[:260] for l in dict.fromkeys(out.stdout.split("\n")) if re.search(r"error:|undefined|referenced from|^\s+\"_", l) and "warning:" not in l][:14] or out.stdout.split("\n")[-12:]))
    for o, to in libs.items(): t = parts / to; t.parent.mkdir(parents=True, exist_ok=True); n = t.with_name(t.name + ".new"); subprocess.run(["cp", "-p", str(BUILD / o), str(n)], check=True); linux_paths(n, base); n.rename(t)
    names = [Path(o).name for o in libs]; subprocess.run([str(PY), "-B", str(DEV / "factory/objc/assemble.py"), "again", *names], env={**os.environ, "PARTS": str(parts), "AT_ONCE": "1", "JOBS": "2", "ASK": "0"}, capture_output=True); subprocess.run(["chown", "-R", "lab", str(parts)])
    say("built:", ", ".join(names)); whole_and_open(base, parts, names); return parts, names


def whole(name):
    base = states()[-1]; top = LAB / "exp/whole-installed/usr/local/libexec/darling"; old = Path(os.path.realpath(LAB / "builds/all95-lab/darling")) / "opt/libexec/darling"; parts = LAB / f"exp/parts/{name}"; to = parts / "libexec/darling"
    subprocess.run(["rm", "-rf", str(parts)]); subprocess.run(["cp", "-al", base["parts"], str(parts)], check=True); count, names, elf = collections.Counter(), [], []
    for d, dirs, files in os.walk(top):
        for f in files + [x for x in dirs if os.path.islink(os.path.join(d, x))]:
            p = Path(d, f); r = p.relative_to(top); t, o = to / r, old / r
            if "WebKit.framework" in r.parts or os.path.lexists(t): continue  # the lab builds only a stand-in for the web engine
            if p.is_symlink():
                if not os.path.lexists(o): t.parent.mkdir(parents=True, exist_ok=True); t.symlink_to(os.readlink(p)); count["links"] += 1
                continue
            if os.path.lexists(o) and o.stat().st_size == p.stat().st_size and o.read_bytes() == p.read_bytes(): continue
            head = p.open("rb").read(4); t.parent.mkdir(parents=True, exist_ok=True)
            if head == b"\x7fELF": subprocess.run(["cp", "-p", str(p), str(t)], check=True); elf.append(t)
            else: os.link(p, t)
            count["newer" if os.path.lexists(o) else "new"] += 1
            if head in (b"\xca\xfe\xba\xbe", b"\xcf\xfa\xed\xfe", b"\xce\xfa\xed\xfe"): names.append(p.name)
    fix = next(Path("/nix/store").glob("*patchelf-0*/bin/patchelf")); search = lambda f: subprocess.run([str(fix), "--print-rpath", str(f)], capture_output=True, text=True).stdout.strip()
    near = search(old.parent.parent / "bin/darlingserver") or search(next(old.glob("lib/*.so")))  # Linux libraries look for their own where the package's do
    for t in elf: o = old / t.relative_to(to); subprocess.run([str(fix), "--set-rpath", (search(o) if o.exists() else near) + f":{(LAB / 'builds/engines').resolve()}/lib", str(t)])
    subprocess.run([str(PY), "-B", str(DEV / "factory/objc/assemble.py"), "again", *names], env={**os.environ, "PARTS": str(parts), "AT_ONCE": "1", "JOBS": "3", "ASK": "0"}, capture_output=True); subprocess.run(["chown", "-R", "lab", str(parts)])
    say(f"{parts}: over {base['name']}", dict(count), len(names), "libraries and programs of the Mac side,", len(elf), "of the Linux side")


def terms(base, files):
    """What the change is about: the classes of the changed files, and the functions and methods whose lines were changed"""
    words = collections.Counter()
    for f in files:
        if "/tests/" in f or not f.endswith((".m", ".c", ".mm", ".cpp", ".h", ".s", ".S")) or not (NEXT / f).exists(): continue
        text = (NEXT / f).read_text(errors="replace"); classes = set(re.findall(r"@implementation\s+(\w+)", text)); diff = git("diff", "-U0", base["commit"], "--", f) or "".join("+" + l + "\n" for l in text.split("\n"))
        public = set(re.findall(r"\bNS\w+|\bCA\w+|\bCG\w+|\bCF\w+|\bUI\w+", " ".join(classes))) | {re.sub(r"_.*", "", c.lstrip("_")) for c in classes}
        for c in public: words[c] += 3
        for m in re.finditer(r"^@@.*@@ (.*)$|^[+-]\s*[-+] *\([^)]*\)\s*(\w+)|^[+-](?:\w[\w *]*\s\**)(\w+)\(", diff, re.M):
            for w in re.findall(r"\)\s*(\w{4,})|(\w{5,})\s*\(", m[1] or "") + [(m[2] or "", m[3] or "")]:
                for x in w:
                    if len(x) > 4: words[x] += 2
    return {w: n for w, n in words.items() if len(w) > 3}


# Where Darling's test programs lie. Until 26 December only the first four were asked: 2,100 finished tests in the others had never run here.
PARTS = {p: f"src/external/{p}/tests" for p in ("cocotron", "foundation", "corefoundation", "libdispatch", "cfnetwork", "libnetwork")} | {"kernel": "src/external/xnu/darling/tests", "main": "tests/src", "tests": "tests"}


def tests_for(base, files, libs):
    """(new or changed ones, the others that mention what was changed: the more of it, the earlier)"""
    folders = [(p, NEXT / f) for p, f in PARTS.items()]; part_of = {f: p for p, f in PARTS.items()}
    own_names = [f"{part_of[str(Path(f).parent)]}--{Path(f).stem}" for f in files if f.endswith((".c", ".m")) and str(Path(f).parent) in part_of]; every, scored = [], []
    words = terms(base, files); pattern = re.compile(r"\b(" + "|".join(map(re.escape, sorted(words, key=len, reverse=True))) + r")\b") if words else None
    for part, folder in folders:
        for f in folder.glob("*.[cm]"):
            n = f"{part}--{f.stem}"; every.append(n)
            if n not in own_names and pattern and (hits := set(pattern.findall(f.read_text(errors="replace")))): scored.append((-sum(words[h] for h in hits), n))
    if os.environ.get("ALL"): return own_names, [n for n in every if n not in own_names]
    if only := os.environ.get("ONLY"): return own_names, [n for n in every if re.search(only, n) and n not in own_names]
    return own_names, [n for _, n in sorted(scored)[:int(os.environ.get("MOST", "240"))]]


def ask(name, parts, tests, jobs=int(os.environ.get("TEST_JOBS", "3")), again=False):
    """{test: result line}, from the cache where it can"""
    f = CACHE / f"tests-{name}.tsv"; known = {l.split("\t")[0]: l for l in f.read_text().splitlines()} if f.exists() and not again else {}; missing = [t for t in tests if f"{t}-x86_64" not in known]
    if missing:
        listed = CACHE / f"list-{name}"; listed.write_text("\n".join(missing)); listed.chmod(0o644); tag = f"hand-{name}"
        subprocess.run([str(DEV / "cloud/as-lab.sh"), "python3", str(DEV / "mac-suite/tools/alltests.py"), "run", tag, *PARTS], env={**{k: v for k, v in os.environ.items() if k != "ONLY"}, "ONCE": "1", "LIST": str(listed), "JOBS": str(jobs), "BUILD": str(LAB / "builds/all95-lab"), "MACLAB_PARTS": str(parts), "ARCHS": "x86_64"}, stdout=(CACHE / f"{tag}.log").open("w"), stderr=subprocess.STDOUT, cwd=LAB)
        got = LAB / f"scratch/all-{tag}.tsv"; known |= {l.split("\t")[0]: l for l in got.read_text().splitlines()} if got.exists() else {}
        whole = {l.split("\t")[0]: l for l in f.read_text().splitlines()} if f.exists() else {}; f.write_text("\n".join((whole | known).values()) + "\n")
    return {t: known.get(f"{t}-x86_64", "") for t in tests}


def apps(names, base):
    """Each application on the old and on the new version, side by side"""
    import mill
    known = specs()
    if unknown := [a for a in names if a not in known]: say("no address for", " ".join(unknown)); names = [a for a in names if a in known]
    if not names: return
    listed = CACHE / "apps.json"; listed.write_text(json.dumps({a: known[a] for a in names})); times = int(os.environ.get("RUNS", "2"))
    env = {**os.environ, "FARM_LIST": str(listed), "LIMIT_MB": "900", "FETCH_SECONDS": "400", "KEEP_MB": "6000", "JOBS": "2", "GROUP": "2", "EXPLORE": "1", "SHUT": "1"}; jobs = []
    for k in range(1, times + 1):
        for state, parts in ((base["name"], base["parts"]), ("try", str(LAB / "exp/parts/try"))):
            tag = f"hand-{state}-{k}"; todo = [a for a in names if state == "try" or not mill.seen(tag, a)]
            if state == "try": [(mill.RESULTS / tag / f"{a}{x}").unlink(missing_ok=True) for a in todo for x in (".json", ".png")]
            if todo: jobs.append((tag, parts, todo))
    def run(j): return subprocess.run(["nice", str(PY), "-B", str(DEV / "farm/farm.py"), "run", j[0], j[1], *j[2]], env=env, capture_output=True, cwd=LAB)
    first, rest = jobs[:1], jobs[1:]; [run(j) for j in first]  # it fetches the applications for the others
    with ThreadPoolExecutor(2) as pool: list(pool.map(run, rest))
    for a in names:
        row = {s: [("works" if r["works"] else "not judged" if r["works"] is None else r["why"]) if (r := mill.seen(f"hand-{s}-{k}", a)) else "no result" for k in range(1, times + 1)] for s in (base["name"], "try")}; b, t = row[base["name"]], row["try"]
        word = "BETTER" if t.count("works") > b.count("works") else "WORSE" if t.count("works") < b.count("works") else "the same"; more = [sum(r["did"].values()) for s in (base["name"], "try") for k in range(1, times + 1) if (r := mill.seen(f"hand-{s}-{k}", a))]
        say(f"  {word:9} {a}: {', '.join(b)} -> {', '.join(t)}   functions that did something: {' '.join(map(str, more))}")


def laws_(base):
    import laws
    for law in (list(laws.LAWS) if os.environ.get("LAWS") == "all" else ["forgiven", "orphans", "strict"]):
        f = CACHE / f"law-{base['name']}-{law}.json"
        if f.exists(): old = json.loads(f.read_text())
        else: old = [list(x) for x in laws.broken(law, laws.ask(law, base["parts"]))]; f.write_text(json.dumps(old))
        now = laws.broken(law, laws.ask(law, LAB / "exp/parts/try")); (CACHE / f"law-try-{law}.json").write_text(json.dumps(now)); fresh = {p for p, _ in now} - {p for p, _ in old}
        say(f"  law {law:9} broken {len(old)} -> {len(now)}{'   NEW: ' + '; '.join(sorted(fresh)[:4])[:300] if fresh else ''}")
    said = subprocess.run([str(PY), "-B", str(DEV / "factory/swift/reached.py"), "try"], capture_output=True, text=True, cwd=LAB).stdout.split("\n")  # what the factory wrote and the version hasn't
    say("  " + said[0]); [say(" ", l) for l in said[1:] if l]


def attempt(names):
    begin = time.time(); base = states()[-1]; files = changes(base)
    if not files: sys.exit(f"nothing changed since {base['name']}")
    snapshot(files); say(f"{len(files)} files changed since {base['name']}"); parts, libs = build(base, files); say(f"  {time.time() - begin:.0f} s"); demand(base, parts)
    if wide := WIDE & set(libs): say("  every program goes through", ", ".join(wide), "- before it is kept: ALL=1")
    if os.environ.get("TESTS") != "0":
        (CACHE / "tests-try.tsv").unlink(missing_ok=True)
        own, others = tests_for(base, files, libs); say(f"tests: {len(own)} new or changed, {len(others)} that mention what was changed")
        old, new = ask(base["name"], base["parts"], own + others), ask("try", parts, own + others); ok = lambda l: l.split("\t")[1:2] == ["ok"]
        for t in own: say(f"  {t}: before {'passes' if ok(old[t]) else 'fails'}, now {'passes' if ok(new[t]) else 'FAILS: ' + ' '.join(new[t].split(chr(9))[2:])[:200] or 'no result'}")
        lost = [t for t in others if ok(old[t]) and not ok(new[t])]
        if lost:  # a busy machine fails tests too: once more, alone
            again = ask("try", parts, lost, 1, True); lost = [t for t in lost if not ok(again[t])]
        won = [t for t in others if ok(new[t]) and not ok(old[t])]; say(f"  the others: {sum(map(ok, new.values()))} pass, LOST {len(lost)}, won {len(won)}   ({time.time() - begin:.0f} s)")
        for t in lost[:12]: say("   LOST", t, " ".join(new[t].split("\t")[2:])[:200])
        for t in won[:6]: say("   won", t)
    laws_(base); say(f"  {time.time() - begin:.0f} s")
    if names: apps(names, base); say(f"  {time.time() - begin:.0f} s")


def save():
    """What is being worked on, not accepted and perhaps not built, goes to GitHub as one patch on the last version: this machine can go away at any time"""
    base = states()[-1]; files = changes(base); index = CACHE / "save.index"; indexed(["read-tree", "HEAD"], index); lead = PATCHES.parents[3]; to = PATCHES.parent / "in-work.patch"
    if files: indexed(["add", "-A", "-f", "--", *files], index)
    to.write_text(f"In work on {base['name']}, {time.strftime('%d %B %Y, %H:%M UTC', time.gmtime())}: {len(files)} files. Not accepted, perhaps not even built; what is accepted lies in patches/.\n\n" + (git("diff", "--binary", base["commit"], indexed(["write-tree"], index)) if files else ""))
    subprocess.run(["git", "add", "--", str(to)], cwd=lead, check=True); subprocess.run(["git", "commit", "-qm", f"In work on {base['name']}: {len(files)} files", "--", str(to)], cwd=lead); subprocess.run(["git", "push", "-q", "origin", "HEAD:claude/lead-integration"], cwd=lead); say(f"saved {len(files)} files")


def keep(name):
    """What was tried becomes a version. The text comes from standard input, its first line is the title. Several causes: "=== NN-NAME PATTERN..." begins each one's text, its patterns say which files are its own
    (parts of their paths); what no pattern takes goes to the last. The version has the last one's number."""
    base = states()[-1]; snap = (CACHE / "tried").read_text().strip(); text = sys.stdin.read().strip(); files = [f for f in git("diff", "--name-only", base["commit"], snap).split("\n") if f]
    never = [f for f in files if f in (CACHE / "not-built").read_text().split("\n")] if (CACHE / "not-built").exists() else []; files = [f for f in files if f not in never]
    if never: say(f"{len(never)} files were built into nothing and stay out of it: {', '.join(Path(f).name for f in never)}")
    if since := [f for f in changes(base) if git("ls-tree", snap, "--", f).split()[2:3] != ([git("hash-object", "--", f).strip()] if (NEXT / f).exists() else [])]: say(f"{len(since)} files were changed after this was built and stay out of it: {', '.join(Path(f).name for f in since[:12])}")
    parts_ = re.split(r"^=== *", text, flags=re.M); causes = [(name, [], text)] if len(parts_) == 1 else [(*(lambda h: (h[0], h[1:]))(c.split("\n", 1)[0].split()), c.split("\n", 1)[1].strip()) for c in parts_ if c.strip()]
    if not files or not all(c[2] for c in causes): sys.exit("nothing changed, or no text")
    left, before = list(files), base["commit"]
    for i, (patch, patterns, said) in enumerate(causes):
        own = left if i == len(causes) - 1 else [f for f in left if any(q in f for q in patterns)]; left = [f for f in left if f not in own]
        if not own: sys.exit(f"{patch}: none of the changed files is its own")
        after = commit_some(before, snap, own, said.split("\n")[0]); (PATCHES / f"{patch}.patch").write_text(said + "\n\n" + git("diff", "--binary", before, after, "--", *own)); before = after; say(f"{patch}: {len(own)} files")
    subprocess.run(["git", "update-ref", "HEAD", before], cwd=NEXT, check=True); subprocess.run(["git", "read-tree", "HEAD"], cwd=NEXT, check=True)
    title = "; ".join(c[2].split("\n")[0] for c in causes); number = re.match(r"\d+", causes[-1][0])[0]; state = f"v{number}"; parts = LAB / f"exp/parts/m-{state}"
    subprocess.run([str(PY), "-B", str(HERE.parent / "intelligence/mill.py"), "state", state, str(LAB / "exp/parts/try"), title], check=True); add_state(state, parts, "HEAD")
    new = CACHE / "tests-try.tsv"  # what was asked of the new version is known from now on; what wasn't asked isn't
    if new.exists(): (CACHE / f"tests-{state}.tsv").write_text(new.read_text())
    lead = PATCHES.parents[3]; subprocess.run(["git", "add", "-A"], cwd=lead); subprocess.run(["git", "commit", "-qm", f"Patch {number}: {title}"[:200]], cwd=lead); subprocess.run(["git", "push", "-q", "origin", "HEAD:claude/lead-integration"], cwd=lead); say(f"kept as {state}")


def why(names, state=None):
    """Several at once: the machine looks at them side by side, so this takes as long as one"""
    import mill
    s = next(x for x in mill.states() if x["name"] == (state or mill.states()[-1]["name"])); listed = mill.MILL / "list-why.json"; known = specs(); listed.write_text(json.dumps({a: known[a] for a in names})); mill.look(s, names, listed)
    for a in names:
        f = HERE.parent / f"cases/{a}.json"
        if not f.exists(): say(a, "no case"); continue
        c = json.loads(f.read_text()); say(f"== {a}:", json.dumps({k: v for k, v in c.items() if k not in ("suspects", "app", "at")}, ensure_ascii=False)[:1500])
        for x in c.get("suspects", [])[:7]: say(f"  {x['bits']:.1f} bits  {x['what'][:150]}  answered {str(x['answered'])[:60]}  {x['when']} s before   {'; '.join(map(str, x['places'][:2]))[:200]}")


def specs():
    all_ = {}
    for f in [LAB / "farm/list.json", LAB / "farm/pinned.json", LAB / "mill/specs.json", *(HERE.parent / "intelligence/strangers").glob("*.json")]:
        try: all_ |= json.loads(f.read_text())
        except (OSError, ValueError): pass
    return all_


def get(names):
    os.environ.update({"LIMIT_MB": "900", "FETCH_SECONDS": "400"}); sys.path.insert(0, str(DEV / "farm")); import farm
    known = specs()
    def one(a):
        if not (LAB / f"apps/look/{a}/app").is_dir(): farm.fetch(a, known[a], LAB / "apps/look")
        return next((LAB / f"apps/look/{a}/app").glob("*.app"))
    with ThreadPoolExecutor(3) as pool:
        for a, f in [(a, pool.submit(one, a)) for a in names]:
            try: say(a, f.result())
            except Exception as e: say(a, "-", str(e)[:200])


def alone():
    """One attempt at a time: two of them write into the same version and the same build. The second waits. The lock is let go of when this process ends."""
    lock = (CACHE / "lock").open("a+")
    try: fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError: say("another attempt is running, waiting for it"); fcntl.flock(lock, fcntl.LOCK_EX)
    return lock


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] in (["try"], ["keep"]): held = alone()
    if a[:1] == ["try"]: attempt(a[1:])
    elif a[:1] == ["keep"] and len(a) == 2: keep(a[1])
    elif a == ["save"]: save()
    elif a[:1] == ["why"] and len(a) > 1: why(a[1:], os.environ.get("STATE"))
    elif a[:1] == ["state"] and len(a) in (4, 5): add_state(*a[1:])
    elif a[:1] == ["get"] and len(a) > 1: get(a[1:])
    elif a[:1] == ["whole"] and len(a) == 2: whole(a[1])
    elif a[:1] == ["libraries"]: print(*libraries(a[1:]), sep="\n")
    else: sys.exit(__doc__)
