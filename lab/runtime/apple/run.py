#!/usr/bin/env python3
"""run.py build [PROJECT|PROGRAM...]            Apple's own open-source tests (xnu, libc, libpthread, libmalloc, libnotify, libplatform, libdispatch) as Mac programs: LAB/probes/apple/PROJECT/NAME
   run.py run OUT.tsv [PROJECT|PROGRAM...]      each of their tests in a process of its own, in the Darling of the lab (guest.sh: RT_LAY, PREFIX), as an ordinary user or, where the test asks for it, as root
   run.py compare OLD.tsv NEW.tsv               what only one of them passes; ends with 1 if something is worse
   run.py say OUT.tsv [N]                       the checks that fail, the most frequent first
What macOS does stands in these tests themselves: whoever repairs a system call finds the answer here without a Mac. The words they are written in (darwintest.h) are ours, from the way the tests use them.
not-asked.txt: tests that no application depends on, left out unless ALL=1. JOBS tests at a time (3). A test may take as long as it says, 60 seconds at most (LIMIT)."""
import collections, concurrent.futures, os, re, shlex, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LAB = Path(os.environ.get("LAB", "/srv/lab"))
SRC = Path(os.environ.get("SRC", LAB / "src/darling-work"))
ALL, GUEST = LAB / "probes/apple", str(HERE.parent / "guest.sh")
FOLDERS = {"xnu": "xnu/tests", "xnu-vm": "xnu/tests/vm", "libc": "libc/tests", "libpthread": "libpthread/tests", "libmalloc": "libmalloc/tests", "libnotify": "libnotify/tests", "libplatform": "libplatform/tests", "libdispatch": "libdispatch/tests"}
DEVELOPMENT = {"xnu/task_info"}  # dt.c, dt_sysctlbyname
LIMIT, JOBS = int(os.environ.get("LIMIT", "60")), int(os.environ.get("JOBS", "3"))


def tool(pattern):
    return str(sorted(Path("/nix/store").glob(pattern))[-1])


def extras(folder, name):
    """What the project's own makefile gives this one program: flags, frameworks and other sources"""
    flags, links, sources, makefile = [], [], [], folder / "Makefile"
    text = makefile.read_text(errors="replace").replace("\\\n", " ") if makefile.exists() else ""
    for m in re.finditer(rf"^{re.escape(name)}\s*:\s*OTHER_(C|LD|CXX)FLAGS\s*\+?=\s*(.*)$", text, re.M):
        words = m[2].replace("$(SRCROOT)", str(folder)).replace("$(OBJROOT)", str(ALL / "made")).split()
        while words:
            w = words.pop(0)
            if w == "-framework" and words:
                links += [w, words.pop(0)]
            elif w in ("-I", "-isystem") and words:
                flags += [w, words.pop(0)]
            elif re.fullmatch(r"[\w./-]+\.(c|m|s|cpp)", w):
                sources.append(Path(w) if w.startswith("/") else folder / w)
            elif w.startswith("-Wl,-stack_size,"):
                links += w.split(",")[1:]
            elif w.startswith(("-l", "-L")):
                links += [w] if w.startswith("-l") and "darwintest" not in w else []
            elif w.startswith(("-D", "-m", "-std", "-O", "-I")) and "$(" not in w:
                flags.append(w)
    return flags, links, sources


def made():
    """What the system's message compiler makes for some of xnu's tests"""
    to = ALL / "made"
    to.mkdir(parents=True, exist_ok=True)
    for f in ("excserver", "mach_exc"):
        source, mig = SRC / f"src/external/xnu/tests/{f}.defs", next((p for p in (LAB / "devbuild").glob("src/**/migcom") if p.is_file()), None)
        if mig and source.exists() and not (to / f"{f}.c").exists():
            subprocess.run(["bash", str(SRC / "src/external/bootstrap_cmds/migcom.tproj/mig.sh"), "-arch", "x86_64", "-I", str(SRC / "src/external/xnu/osfmk"), "-user", "/dev/null", "-server", str(to / f"{f}.c"), "-header", str(to / f"{f}.h"), str(source)], env={**os.environ, "MIGCOM": str(mig), "MIGCC": tool("*-clang-21.1.8/bin/clang")}, capture_output=True)


def build(job):
    project, source = job
    out, clang, ld = ALL / project / source.stem, tool("*-clang-21.1.8/bin/clang"), tool("*-lld-21*/bin/ld64.lld")
    bad, arch, root = out.with_suffix(".not-built"), "arm64" if os.uname().machine == "aarch64" else "x86_64", LAB / "rt/cli/libexec/darling"
    sdk, res = SRC / "Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk", tool("*-clang-21.1.8-lib/lib/clang/21/include")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.unlink(missing_ok=True)
    bad.unlink(missing_ok=True)
    flags, links, more = extras(source.parent, source.stem)
    text = source.read_text(errors="replace")
    ours = [HERE / "dt.c"] if re.search(r"darwintest", text + "".join((source.parent / h).read_text(errors="replace") for h in re.findall(r'#include "(.*?)"', text) if (source.parent / h).exists())) else []
    if project == "libdispatch":
        more += [source.parent / "bsdtests.c", source.parent / "dispatch_test.c"]
        flags += ["-DHAVE_POSIX_SPAWNP=1", "-DHAVE_MACH=1", "-DDARLING"]  # without the last its header has a sysctlbyname of its own
        links += ["-framework", "CoreFoundation", "-framework", "Security"]
    elif not ours and not re.search(r"^\s*(int|void)?\s*main\s*\(", text, re.M):
        return None  # a part of another one
    if f"{project}/{source.stem}" in DEVELOPMENT:
        flags += ["-Dsysctlbyname=dt_sysctlbyname"]
    x = SRC / "src/external/xnu"
    base = [clang, f"--target={arch}-apple-macos11", "-isysroot", str(sdk), "-nostdinc", *(["-nostdinc++", "-isystem", str(sdk / "usr/include/c++/v1")] if source.suffix in (".cpp", ".mm") else []), "-isystem", res, "-I", str(HERE / "include"), "-I", str(source.parent), "-iquote", str(ALL / "made"), "-I", str(SRC / "framework-include"), "-isystem", str(sdk / "usr/include"),
            "-F", str(sdk / "System/Library/Frameworks"), "-F", str(sdk / "System/Library/PrivateFrameworks"), "-idirafter", str(SRC / "src/external/libc/darwin"), "-idirafter", str(x / "libsyscall/wrappers/libproc"), "-idirafter", str(x / "libsyscall/wrappers"), "-idirafter", str(x / "osfmk"), "-idirafter", str(x / "bsd"), "-O1", "-g", "-w", "-fblocks", "-D_DARWIN_C_SOURCE", *([] if project == "libdispatch" else ["-DPRIVATE=1"]), "-DDARWINTEST", "-DT_NAMESPACE_PREFIX=" + project]
    if re.search(r"^#define PRIVATE\s*$", text, re.M):  # the system's headers ask "#if PRIVATE"
        flags += ["-include", "sys/fcntl.h"]
    if ours and not re.search(r"\bT_DECL|\bmain\s*\(", text):
        return None
    if ours and re.search(r"^(int\s+)?main\s*\(", text, re.M) and "T_DECL" not in text:
        ours = []  # a program that a test starts
    objects = []
    for i, f in enumerate([source, *more, *ours]):
        o = f"{out}.{i}.o"
        std = [] if f.suffix in (".s", ".m") else ["-std=gnu++17"] if f.suffix == ".cpp" else ["-std=gnu11"]
        r = subprocess.run([*base, *std, *(flags if f not in ours else []), "-c", str(f), "-o", o], capture_output=True, text=True, errors="replace")
        objects.append(o)
        if r.returncode:
            break
    else:
        if source.suffix == ".m" or any(o.suffix == ".m" for o in more):
            links += ["-lobjc", "-framework", "Foundation"]
        if source.suffix == ".cpp":
            links += ["-lc++"]
        links = [w for i, w in enumerate(links) if not (w == "-framework" and not has(root, links[i + 1])) and not (i and links[i - 1] == "-framework" and not has(root, w)) and not (w.startswith("-l") and not (root / f"usr/lib/lib{w[2:]}.dylib").exists())]
        r = subprocess.run([ld, "-w", "-arch", arch, "-platform_version", "macos", "11.0", "11.0", "-syslibroot", str(root), "-F", str(root / "System/Library/Frameworks"), "-F", str(root / "System/Library/PrivateFrameworks"), "-undefined", "dynamic_lookup", "-lSystem", *links, *objects, "-o", str(out)], capture_output=True, text=True)
        if not r.returncode and "-stack_size" in links:
            subprocess.run([sys.executable, "-B", str(HERE.parent / "stack_size.py"), str(out), links[links.index("-stack_size") + 1]], check=True)
    for o in objects:
        Path(o).unlink(missing_ok=True)
    if r.returncode:
        bad.write_text(r.stderr[-6000:])
    return not r.returncode


def has(root, framework):
    return any((root / f"System/Library/{d}/{framework}.framework").exists() for d in ("Frameworks", "PrivateFrameworks"))


def wanted(names):
    some = [(p, f) for p, d in FOLDERS.items() for f in sorted((SRC / "src/external" / d).glob("*")) if f.suffix in (".c", ".m", ".cpp") and f.stem not in ("bsdtests", "dispatch_test", "bsdtestharness", "bsdtestsummarize")]
    out = set() if names or os.environ.get("ALL") else {l.split("\t")[0] for l in (HERE / "not-asked.txt").read_text().splitlines()}
    return [(p, f) for p, f in some if f.stem not in out and not names or p in names or f.stem in names or f.stem not in out and f"{p}/{f.stem}" in names]


def guest(program, *args, root=False, seconds=60):
    env = {**os.environ, "AS": "lab", "TIME": str(seconds), "PREFIX": os.environ.get("PREFIX", str(LAB / "prefix-lab")) + ("-root" if root else "")}
    if root:
        env["AS_ROOT"] = "1"
    try:
        r = subprocess.run(["bash", GUEST, "run", str(program), *args], env=env, cwd=Path(program).parent, capture_output=True, text=True, errors="replace", timeout=seconds + 30)
        return r.returncode, r.stdout + r.stderr
    except subprocess.TimeoutExpired:
        return 124, ""


def label(job):
    return f"{job[0].parent.name}/{job[0].name}" + (f"/{job[1]}" if job[1] else "")


def perform(job):
    program, name, seconds, root = job
    code, said = guest(program, *(["-n", name] if name else []), root=root, seconds=min(seconds or LIMIT, LIMIT))
    if code == 124:  # the test and what it started go on in the guest after its caller has given up
        subprocess.run(["pkill", "-KILL", "-f", "--", re.escape(str(program)) + (f" -n {re.escape(name)}( |$)" if name else "")])
    lines = said.splitlines()
    bad = [l[7:] for l in lines if l.startswith("[FAIL]")]
    if not name:  # libdispatch's own way to say it
        bad = [l for l in lines if re.search(r"\[FAIL\]", l)]
        state = "ok" if code == 0 and not bad else "FAIL"
    elif name == "main" and code != 124:  # a program of its own kind says it with its end
        state = "FAIL" if bad or code else "ok"
        bad = bad or [f"ended with {code} after: {(lines or [''])[-1][:200]}"] * bool(code)
    elif bad:
        state = "FAIL"
    elif end := re.search(r"^\[END\] \S+ (\w+)$", said, re.M):
        state = {"PASS": "ok", "SKIP": "skip"}.get(end[1], "FAIL")
    else:
        state = "slow" if code == 124 else "crash"
        bad = [f"ended with {code} after: {(lines or [''])[-1][:200]}"]
    if state == "skip":
        bad = [l[7:] for l in lines if l.startswith("[SKIP]")]
    full = LAB / "scratch/apple" / f"{program.parent.name}--{program.name}--{name or 'all'}.txt"
    full.write_text(said)
    return label(job), state, sum(l.startswith("[PASS]") for l in lines), " ;; ".join(bad)[:1500].replace("\t", " ")


def run(out, names):
    (LAB / "scratch/apple").mkdir(parents=True, exist_ok=True)
    for end in ("", "-root"):  # each kind of user has a Mac folder of its own
        p = Path(os.environ.get("PREFIX", str(LAB / "prefix-lab")) + end)
        p.mkdir(exist_ok=True)
        os.system(f"chown lab {shlex.quote(str(p))}")
    programs = [p for pr, f in wanted(names) if (p := ALL / pr / f.stem).exists()]
    hello = guest(programs[0], "-l"), guest(programs[0], "-l", root=True)  # the first start makes the folder: alone
    with concurrent.futures.ThreadPoolExecutor(JOBS) as pool:
        jobs = []
        for p, (code, said) in zip(programs, pool.map(lambda p: guest(p, "-l", seconds=20) if p.parent.name != "libdispatch" else (0, ""), programs)):
            tests = [l.split("\t") for l in said.splitlines() if l.startswith("test\t")]
            jobs += [(p, t[1], int(t[2]), int(t[3]) > 0) for t in tests] if tests else [(p, "", 0, False)] if p.parent.name == "libdispatch" else [(p, "main", 0, False)]
        # Every row is kept as soon as it is there: a run that was cut off (the cloud machine stopped) goes on with the same command
        part = Path(str(out) + ".part")
        rows = [l.split("\t") for l in part.read_text().splitlines()] if part.exists() else []
        done, count = {r[0] for r in rows}, len(jobs)
        jobs = [j for j in jobs if label(j) not in done]
        with part.open("a") as kept:
            for i, row in enumerate(pool.map(perform, jobs), len(rows)):
                rows.append(row)
                kept.write("\t".join(map(str, row)) + "\n")
                kept.flush()
                if not i % 100:
                    print(f"{i} of {count}", flush=True)
    part.unlink()
    Path(out).write_text("".join("\t".join(map(str, r)) + "\n" for r in rows))
    count = collections.Counter(r[1] for r in rows)
    print(f"{len(programs)} programs, {len(rows)} tests: " + ", ".join(f"{n} {s}" for s, n in count.most_common()))


def read(path):
    return {l.split("\t")[0]: l.rstrip("\n").split("\t")[1:] for l in Path(path).read_text().splitlines()}


def main():
    args = sys.argv[1:]
    if args[:1] == ["build"]:
        made()
        some = wanted(args[1:])
        with concurrent.futures.ThreadPoolExecutor(os.cpu_count()) as pool:
            done = list(pool.map(build, some))
        print(f"{done.count(True)} programs built, {done.count(False)} don't build, {done.count(None)} are parts of others")
    elif args[:1] == ["run"] and len(args) > 1:
        run(args[1], args[2:])
    elif args[:1] == ["compare"] and len(args) == 3:
        a, b = read(args[1]), read(args[2])
        worse, better = ([t for t in x if t in y and x[t][0] == "ok" and y[t][0] not in ("ok", "skip")] for x, y in ((a, b), (b, a)))
        for word, some, side in (("worse", worse, b), ("better", better, a)):
            print(f"== {word}: {len(some)}")
            for t in some:
                print(f"  {t}: {side[t][0]} {side[t][2][:200]}")
        sys.exit(1 if worse else 0)
    elif args[:1] == ["say"] and len(args) > 1:
        rows, causes = read(args[1]), collections.defaultdict(list)
        for t, r in rows.items():
            if r[0] not in ("ok", "skip"):
                causes[re.sub(r"0x[0-9a-f]+|\d+", "#", r[2].split(" ;; ")[0])[:230]].append(t)
        for cause, tests in sorted(causes.items(), key=lambda c: -len(c[1]))[:int(args[2]) if len(args) > 2 else 60]:
            print(f"{len(tests):3}  {cause}\n       {', '.join(tests[:4])}")
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
