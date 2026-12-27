#!/usr/bin/env python3
"""conformance.py build | run VERSION [PATTERN] | show VERSION [BASE]: the public POSIX conformance tests (Linux Test Project, open_posix_testsuite, GPL-2.0-or-later) asked of Darling.

Why: macOS is certified UNIX 03, so these programs, written by others for every Unix, know the right answer for macOS without a Mac. 1,876 programs, 191 functions: signals, threads, locks, clocks, memory.
They are only run here; nothing of them goes into Darling. Fetch them into LAB/suites/ltp (sparse, testcases/open_posix_testsuite).

build: every program as a Mac program (LAB/cache/posix/mac) and as one of this computer (LAB/cache/posix/here). What macOS's headers don't declare doesn't build and isn't asked (timers, message queues, barriers).
run:   the Mac programs on a version of Darling, and once the others here: a test that fails on this Linux too says nothing about Darling.
show:  what is wrong in Darling and right here, by function. A failure is a question, not a verdict: before a repair, look at XNU's public source or the manual whether macOS keeps to the standard there."""
import collections, os, re, shutil, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

LAB = Path(os.environ.get("LAB", "/srv/lab")); SUITE = LAB / "suites/ltp/testcases/open_posix_testsuite"
SAID = {0: "pass", 1: "FAIL", 2: "unresolved", 4: "unsupported", 5: "untested"}


def name(f): return f"{f.parent.name}--{f.stem}".replace("_", "-")


def one(f):
    """Builds a test for both; says which worked"""
    stem = name(f); sdk = LAB / "src/darling-work/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk"; flags = ["-O1", "-w", "-I", str(SUITE / "include"), "-I", str(f.parent), "-D_POSIX_TEST"]
    files = [str(f), str(SUITE / "lib/common.c")] if "test_main" in f.read_text(errors="replace") else [str(f)]
    made = MAC / f"{stem}-x86_64"; objects = []
    for i, c in enumerate(files):
        o = MAC / f"{stem}.{i}.o"; objects.append(o)
        r = subprocess.run([CLANG, "--target=x86_64-apple-macos11", "-isysroot", str(sdk), "-nostdinc", "-isystem", RES, "-isystem", str(sdk / "usr/include"), *flags, "-c", c, "-o", str(o)], capture_output=True, text=True)
        if r.returncode: break
    else:
        r = subprocess.run([LD, "-w", "-arch", "x86_64", "-platform_version", "macos", "11.0", "26.0", "-syslibroot", str(ROOT), "-lSystem", *map(str, objects), "-o", str(made)], capture_output=True, text=True)
    for o in objects: o.unlink(missing_ok=True)
    why = "" if not r.returncode else next((l.split("error:")[1].strip() for l in r.stderr.split("\n") if "error:" in l), "?")
    subprocess.run(["cc", "-D_GNU_SOURCE", *flags, *files, "-o", str(HERE / stem), "-lpthread", "-lrt", "-lm"], capture_output=True)
    return stem, why


def tests(): return sorted(f for d in ("interfaces", "behavior", "definitions") for f in (SUITE / "conformance" / d).rglob("*.c") if re.match(r"\d+-\d+", f.stem) and f.parent.name != "clock_settime" and "main(" in f.read_text(errors="replace"))


def build():
    for d in (MAC, HERE): shutil.rmtree(d, ignore_errors=True); d.mkdir(parents=True)
    with ThreadPoolExecutor(4) as pool: rows = list(pool.map(one, tests()))
    (OUT / "not-built.tsv").write_text("".join(f"{s}\t{w}\n" for s, w in rows if w)); ok = [s for s, w in rows if not w]; print(f"{len(rows)} tests, {len(ok)} are Mac programs now")
    for w, n in collections.Counter(re.sub(r"'[^']*'\s*\(aka.*", "", w)[:90] for _, w in rows if w).most_common(12): print(f"  {n:4} {w}")


# Some of these programs set the clock, or send a signal to every process they may: here each runs as nobody, in a world of its own.
ALONE = "unshare --pid --fork --kill-child --mount-proc setpriv --reuid=65534 --regid=65534 --clear-groups --inh-caps=-all --bounding-set=-all".split()


def here():
    """Each test on this computer's own Linux, once"""
    def ask(p):
        begin = time.monotonic()
        try: code = subprocess.run([*ALONE, str(p)], cwd="/tmp", timeout=60, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode
        except subprocess.TimeoutExpired: code = "no end"
        except OSError: code = "?"
        return f"{p.name}\t{code}\t{time.monotonic() - begin:.1f}\n"
    with ThreadPoolExecutor(8) as pool: (OUT / "here.tsv").write_text("".join(pool.map(ask, sorted(p for p in HERE.iterdir()))))


def run(version, pattern=""):
    if not (OUT / "here.tsv").exists(): here()
    jobs = int(os.environ.get("JOBS", "2")); row = [p for p in sorted(MAC.iterdir()) if re.search(pattern, p.name)]; begin = time.time(); rows = {}
    # what ended by a signal here or never ended isn't worth the time there
    dead = {l.split("\t")[0] for l in (OUT / "here.tsv").read_text().split("\n") if "\tno end\t" in l}; row = [p for p in row if p.name[:-7] not in dead]
    boxes = [LAB / f"probes/{OUT.name}-{version}-{i}" for i in range(jobs)]
    for i, b in enumerate(boxes):
        shutil.rmtree(b, ignore_errors=True); b.mkdir(parents=True)
        for p in row[i::jobs]: os.link(p, b / p.name)
    env = {**os.environ, "MACLAB_PARTS": str(LAB / "exp/parts" / version), "BUILD": str(LAB / "builds/all95-lab"), "ARCHS": "x86_64", "FULL": "1", "LINES_SHOWN": "1000000", "WIDTH_SHOWN": "400", "TEST_LIMIT": "70", "LIMIT": str(120 + 4 * len(row) // jobs)}
    lead = LAB / "src/work/lab/cloud/as-lab.sh"
    def box(b): return subprocess.run([str(lead), str(LAB / "suite/debug.sh"), "mactest_run.sh", f"/probes/{b.name}"], cwd=LAB, env=env, capture_output=True, text=True).stdout
    with ThreadPoolExecutor(jobs) as pool:
        for text in pool.map(box, boxes):
            now = None
            for l in text.split("\n"):
                if m := re.match(r"(ok  |FAIL|SKIP) (\S+)-x86_64 \(([^,]+), ([\d.]+) s\) ?(.*)", l): now = m[2]; rows[now] = [m[3], m[4], m[5]]
                elif now and len(rows[now]) < 9: rows[now].append(l.strip())
    for b in boxes: shutil.rmtree(b, ignore_errors=True)
    file = OUT / f"{version}.tsv"; old = dict(l.split("\t", 1) for l in file.read_text().split("\n") if l) if file.exists() and pattern else {}
    old.update({k: "\t".join([v[0], v[1], " | ".join(x for x in v[2:] if x)[:600]]) for k, v in rows.items()}); file.write_text("".join(f"{k}\t{v}\n" for k, v in sorted(old.items())))
    print(f"{len(rows)} of {len(row)} answered in {time.time() - begin:.0f} s"); show(version)


def read(version): return {l.split("\t")[0]: l.split("\t")[1:] for l in (OUT / f"{version}.tsv").read_text().split("\n") if l}


def word(code): return SAID.get(int(code), "ended by a signal" if int(code) > 128 or int(code) < 0 else f"code {code}") if re.fullmatch(r"-?\d+", code) else code


def show(version, base=None):
    d, h = read(version), read("here"); print("in Darling:", dict(collections.Counter(word(v[0]) for v in d.values()).most_common())); bad = {k: v for k, v in d.items() if word(v[0]) not in ("pass", "unsupported", "untested") and word(h.get(k, ["0"])[0]) == "pass"}
    by = collections.defaultdict(list)
    for k, v in bad.items(): by[k.split("--")[0]].append((k.split("--")[1], word(v[0]), v[2] if len(v) > 2 else ""))
    print(f"wrong in Darling and right on this Linux: {len(bad)} tests of {len(by)} functions")
    for f, l in sorted(by.items(), key=lambda x: -len(x[1])): print(f"  {f}: " + ", ".join(f"{n} {w}" for n, w, _ in l)[:180]); print("      " + l[0][2][:200])
    if base:
        b = read(base); print("better than", base + ":", *[k for k in d if word(d[k][0]) == "pass" and k in b and word(b[k][0]) != "pass"]); print("worse:", *[k for k in d if word(d[k][0]) != "pass" and k in b and word(b[k][0]) == "pass"])


def setup(out):
    """Where the programs and answers of a judge lie, and with what they are built"""
    global OUT, MAC, HERE, CLANG, RES, LD, ROOT
    OUT, MAC, HERE = out, out / "tests-mac", out / "tests-here"; OUT.mkdir(parents=True, exist_ok=True); store = Path("/nix/store")
    CLANG = str(next(store.glob("*-clang-21.1.8")) / "bin/clang"); RES = str(next(store.glob("*-clang-21.1.8-lib")) / "lib/clang/21/include"); LD = str(sorted(store.glob("*-lld-2*/bin/ld64.lld"))[-1])
    ROOT = Path(os.path.realpath(LAB / "builds/all95-lab/darling")) / "opt/libexec/darling"


if __name__ == "__main__": setup(LAB / "cache/posix"); {"build": build, "run": run, "show": show, "here": here}[sys.argv[1]](*sys.argv[2:])
