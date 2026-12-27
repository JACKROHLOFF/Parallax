#!/usr/bin/env python3
"""Darling's own guest tests, all of them, side by side in several sandboxes, to see what a change does to everything else. Source env.sh first.

alltests.py run TAG [PART...]   PART: cocotron, foundation, corefoundation (these three if none is given), libdispatch, xnu ..., tests (src/darling-work/tests) main (tests/src: the parts of Darling's main tree) or kernel (src/external/xnu/darling/tests).
                                ARCHS (arm64), ONLY=pattern of names, LIST=file with names (group--test; the rest of a run that was cut off), JOBS (6 groups; no more than six sandboxes run at once, see suite/slot.sh), SCREEN_SCALE (2), MACLAB_PARTS: which build. Results: scratch/all-TAG.tsv
                                TOUCHED=NAME: also which methods each test uses (cache/touched/NAME, see suite/touched.c and quantum-web/).
                                What fails is tried once more on the other kind of screen (ONCE=1: not).
alltests.py compare A B         what passes in one and not in the other
alltests.py again TAG A B       runs what differs between A and B again, with the parts in force, as TAG
alltests.py trial IN OUT        experiments: IN is a JSON list of {"test": "cocotron--NAME-arm64", "env": {"A": "B"}, "scale": "2"}, the same test as often as you like, each time with settings of its own;
                                OUT gets the list with "got": [ok or FAIL, code, seconds, what it said last]. TEST_LIMIT (30): seconds for one
Tests that wait for a script beside them never end by themselves; suite/alltests-skip.txt names them, FULL=1 runs them too. The same test always has the same neighbours, so that two runs can be compared."""
import collections, json, os, re, shutil, subprocess, sys, tempfile, threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
LAB = Path(os.environ["LAB"]).resolve(); S = Path(os.environ["S"]); ALL = LAB / "probes/all"
ARCHS = os.environ.get("ARCHS", "arm64").split(); JOBS = int(os.environ.get("JOBS") or 6)

SKIP = set() if os.environ.get("FULL") else set((LAB / "suite/alltests-skip.txt").read_text().split("\n"))

def sources(parts):
    for part in parts or ["cocotron", "foundation", "corefoundation"]:
        folder = LAB / "src/darling-work" / {"tests": "tests", "main": "tests/src", "kernel": "src/external/xnu/darling/tests"}.get(part, f"src/external/{part}/tests")
        names = set(Path(os.environ["LIST"]).read_text().split()) if os.environ.get("LIST") else None
        for f in sorted(folder.glob("*")):
            if names is not None and f"{part}--{f.stem}" not in names: continue
            if f.suffix in (".c", ".m") and re.search(os.environ.get("ONLY", ""), f.name) and f"{part}--{f.stem}" not in SKIP: yield part, f

EXPORTS, ONE = {}, threading.Lock()


def lacking(program):
    """Which libraries of the version in work have the names that this test's own libraries haven't"""
    sys.path.insert(0, str(LAB / "suite")); import whohas
    todo = whohas.loose(program); root = Path(os.environ.get("MACLAB_PARTS") or "/nowhere") / "libexec/darling"; take = []
    if not todo or not root.exists(): return []
    with ONE:
        if not EXPORTS: EXPORTS.update(whohas.index(root))
    todo = [n for n in todo if n in EXPORTS]
    while todo: best = whohas.best(todo, EXPORTS); take.append(str(root / best)); todo = [n for n in todo if best not in EXPORTS[n]]
    return take


def build(job):
    part, f, arch = job; out = ALL / arch / f"{part}--{f.stem}"; failed = out.with_suffix(".not-built")
    newest = max((p for p in (out, failed) if p.exists()), key=lambda p: p.stat().st_mtime, default=None)
    # Never reuse an executable (or build failure) from an older compiler recipe.
    if newest and newest.stat().st_mtime > max(f.stat().st_mtime, *((LAB / "suite" / n).stat().st_mtime for n in ("guest_build.sh", "recipe.py"))):
        return newest == out and out
    out.parent.mkdir(parents=True, exist_ok=True); out.unlink(missing_ok=True); failed.unlink(missing_ok=True)
    r = subprocess.run([LAB / "suite/guest_build.sh", arch, out, "11.0", f], capture_output=True, text=True)
    # names that no linked library has: the program would end at its first line and say nothing about Darling. Once more, with the libraries that have them.
    if r.returncode == 0 and (more := lacking(out)):
        r = subprocess.run([LAB / "suite/guest_build.sh", arch, out, "11.0", f], env={**os.environ, "MORE_LIBS": " ".join(more)}, capture_output=True, text=True)
    if r.returncode == 0: return out
    failed.write_text(r.stderr[-3000:]); return False

def rounds(tag, programs, screen, jobs=JOBS, **more):
    """One round: every program once, spread over the sandboxes. Name -> [ok, FAIL or SKIP, exit code, seconds, what it said last]. More: what else the sandboxes get to know (MACLAB_PARTS=...)."""
    place = Path(tempfile.mkdtemp(prefix="all-run-", dir=LAB / "probes")); place.chmod(0o755); found = {}
    def group(index):
        folder = place / str(index); folder.mkdir(parents=True)
        for p in programs[index::jobs]: os.link(p, folder / f"{p.name}-{p.parent.name}")
        if not any(folder.iterdir()): return
        env = os.environ | dict(LIMIT="1800", TEST_LIMIT="90", TEST_LINES="8", LINES_SHOWN="100000", WIDTH_SHOWN="400", MACLAB_RUN=str(LAB / f"runs/{place.name}-{tag}-{index}"),
                                MACLAB_PASS="TEST_LIMIT TEST_LINES SCREEN_SCALE TOUCHED", TOUCHED=os.environ.get("TOUCHED", ""), SCREEN_SCALE=screen, MACLAB_MEMORY="3G") | more
        said = subprocess.run([LAB / "suite/debug.sh", "mactest_run.sh", f"/probes/{place.name}/{index}"], env=env, capture_output=True, text=True, errors="replace").stdout
        last = None
        for line in said.splitlines():
            if m := re.match(r"(ok  |FAIL|SKIP) (\S+) \((.*?), ([\d.]+) s\)(.*)", line): last = m[2]; found[last] = [m[1].strip(), m[3], m[4], m[5].strip()]
            elif last and line.startswith("     ") and found[last][0] == "FAIL": found[last][3] += " | " + line.strip()
    try:
        with ThreadPoolExecutor(jobs) as pool: list(pool.map(group, range(jobs)))
    finally: shutil.rmtree(place, ignore_errors=True)
    return found

def trial(wanted):
    """The same tests under many settings, side by side: what each said"""
    for scale in sorted({x.get("scale", "2") for x in wanted}):
        some = [(k, x) for k, x in enumerate(wanted) if x.get("scale", "2") == scale]; jobs = min(JOBS, len(some))
        place = Path(tempfile.mkdtemp(prefix="all-run-", dir=LAB / "probes")); place.chmod(0o755)
        def group(index):
            folder = place / str(index); folder.mkdir(parents=True); names = {}
            for k, x in some[index::jobs]:
                name, arch = x["test"].rsplit("-", 1); to = f"{name}-{k}.0-{arch}"; names[to] = x  # a number with a point at the end is not part of a test's name (mactest_run.py)
                os.link(ALL / arch / name, folder / to); (folder / f"{to}.env").write_text("\n".join(f"{a}={b}" for a, b in x["env"].items()) + "\n")
            env = os.environ | dict(LIMIT="900", TEST_LIMIT=os.environ.get("TEST_LIMIT") or "30", TEST_LINES="4", LINES_SHOWN="100000", WIDTH_SHOWN="300", MACLAB_RUN=str(LAB / f"runs/{place.name}-{index}"),
                                    MACLAB_PASS="TEST_LIMIT TEST_LINES SCREEN_SCALE", SCREEN_SCALE=scale, MACLAB_MEMORY="3G", SETTLE=os.environ.get("SETTLE", "1"))
            for line in subprocess.run([LAB / "suite/debug.sh", "mactest_run.sh", f"/probes/{place.name}/{index}"], env=env, capture_output=True, text=True, errors="replace").stdout.splitlines():
                if (m := re.match(r"(ok  |FAIL|SKIP) (\S+) \((.*?), ([\d.]+) s\)(.*)", line)) and m[2] in names: names[m[2]]["got"] = [m[1].strip(), m[3], m[4], m[5].strip()]
        try:
            with ThreadPoolExecutor(jobs) as pool: list(pool.map(group, range(jobs)))
        finally: shutil.rmtree(place, ignore_errors=True)
    return wanted

def run(tag, programs):
    screen = os.environ.get("SCREEN_SCALE") or "2"; found = rounds(tag, programs, screen); second = 0
    # Many of Darling's own tests count pixels as they lie on an ordinary screen, others need a Retina one: what failed gets the other. A pass there says so.
    again = [p for p in programs if found.get(f"{p.name}-{p.parent.name}", ["NONE"])[0] in ("FAIL", "NONE")]
    if again and not os.environ.get("ONCE"):
        for name, got in rounds(tag, again, {"2": "1", "1": "2"}[screen]).items():
            if got[0] == "ok": second += 1; got[3] = f"second try, screen scale {({'2': '1', '1': '2'}[screen])}: {got[3]}"; found[name] = got
            elif name not in found: found[name] = got
    names = [f"{p.name}-{p.parent.name}" for p in programs]
    (S / f"all-{tag}.tsv").write_text("".join("\t".join([n, *found.get(n, ["NONE", "", "", "the sandbox ended before it"])]) + "\n" for n in names))
    count = collections.Counter(found.get(n, ["NONE"])[0] for n in names); print(f"{tag}: {count['ok']} pass ({second} of them at the second try, on the other kind of screen), {count['FAIL']} fail, {count['NONE']} without a result, {count['SKIP']} need something beside them (alltests-args.txt)")

def read(tag): return {l.split("\t")[0]: l.rstrip("\n").split("\t")[1:] for l in (S / f"all-{tag}.tsv").read_text().splitlines()}

def differences(a, b):
    first, second = read(a), read(b); gone = ["GONE", "gone", "", "not in the second run: it doesn't build any more, or wasn't asked for"]
    return [(n, first[n], second.get(n, gone)) for n in first if first[n][0] != second.get(n, gone)[0]]

def main(what, *rest):
    if what == "run":
        tag, *parts = rest; jobs = [(p, f, a) for a in ARCHS for p, f in sources(parts)]
        with ThreadPoolExecutor(9) as pool: built = list(pool.map(build, jobs))
        print(f"{len(jobs)} tests, {built.count(False)} don't build", flush=True); run(tag, [b for b in built if b])
    elif what == "compare":
        a, b = rest; found = differences(a, b)
        for title, wanted in ((f"only in {a} they pass", "ok"), (f"only in {b} they pass", None)):
            some = [d for d in found if (d[1][0] == "ok") == bool(wanted)]; print(f"== {title}: {len(some)}")
            for n, x, y in some: print(f"  {n}: {(y if wanted else x)[1]} {(y if wanted else x)[3][-300:]}")
    elif what == "trial":
        Path(rest[1]).write_text(json.dumps(trial(json.loads(Path(rest[0]).read_text()))))
    elif what == "again":
        tag, a, b = rest; run(tag, [ALL / arch / name for n, *_ in differences(a, b) for name, arch in [n.rsplit("-", 1)] if (ALL / arch / name).exists()])


if __name__ == "__main__": main(*sys.argv[1:])
