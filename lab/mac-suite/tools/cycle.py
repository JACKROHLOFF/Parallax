#!/usr/bin/env python3
"""cycle.py PARTS [--dry] [--tests N] [--apps NAME,...] [--since FILE] [TARGET...]: one round of work in one command. After sources were changed:
builds what follows from them, lays it into the parts folder, picks the tests that have to do with the change, runs them, says what is new since the last time
that each of them ran, tries the named apps, and writes how long all of it took into compat/ledger.tsv.

Changed are the files of src/darling-work (and of the SwiftUI checkout) that differ from what the last round left; the first time, what differs from the untouched
source ($ORIGINAL or scratch/newsrc/darling-source-*). TARGETs are ninja's, without them everything in cloud/targets.txt (those that need the whole of SwiftUI compiled first are in targets-swiftui.txt, for whole builds); "--since FILE" only counts files newer than FILE.
--dry only shows the changed files and the tests that it would run, --tests N how many tests at most (60).

How tests are picked: a changed line has words in it (names of classes, methods, functions, constants). A test that has the same word is about the change, the more so
the fewer tests know that word. A test that was changed itself always runs, and one that failed in the last round runs again.
State: scratch/cycle/ (old/ = the text of the changed files as the last round saw them, results.tsv = the last result of every test, words.json = the tests' words)."""
import argparse, collections, difflib, json, math, os, re, subprocess, sys, time
from pathlib import Path

LAB = Path(os.environ["LAB"]).resolve(); HERE = Path(__file__).resolve().parent; DEV = HERE.parents[1]
TREE = LAB / "src/darling-work"; SWIFTUI = LAB / "upstream-watch/with-authors/Sources"; STATE = LAB / "scratch/cycle"; OLD = STATE / "old"
SOURCES = (".m", ".mm", ".c", ".cpp", ".h", ".S", ".s", ".swift", ".exp", ".txt", ".cmake", ".defs", ".py", ".metal", ".inc")
WORD = re.compile(r"[A-Za-z_][A-Za-z0-9_]{4,}")
DULL = set("return static const struct class import include interface implementation property nonatomic readonly self super NSString NSObject instancetype CGFloat NSInteger NSUInteger "
           "release autorelease retain alloc assign strong copyright license public warranty darling Foundation AppKit false extern unsigned define objectForKey count length "
           "printf autoreleasepool sharedApplication".split())


def code(text):
    """Without comments (of C and Swift), which say licenses more than what a line is about; as many lines as before."""
    return re.sub(r"/\*.*?\*/|//[^\n]*", lambda m: "\n" * m[0].count("\n"), text, flags=re.S)


def original():
    given = os.environ.get("ORIGINAL")
    return Path(given) if given else next(iter(sorted((LAB / "scratch/newsrc").glob("darling-source-*"), key=lambda p: -p.stat().st_mtime)), None)


def seed(folder):
    """The first time: what the patches in `folder` (recut.py's) change is taken as known, all but what is newer than they are."""
    names = json.loads((folder / "modules.json").read_text()); since = (folder / "modules.json").stat().st_mtime; n = 0
    for patch, module in names.items():
        for name in re.findall(r"^\+\+\+ b/(\S+)", (folder / patch).read_text(errors="replace"), re.M):
            f = TREE / module / name
            if f.exists() and f.suffix in SOURCES and f.stat().st_mtime <= since:
                to = OLD / f.relative_to(TREE); to.parent.mkdir(parents=True, exist_ok=True); to.write_bytes(f.read_bytes()); n += 1
    (STATE / "last").touch(); os.utime(STATE / "last", (since, since))
    print(n, "files known")


def newer(root, stamp):
    """Files below root that were written after the file `stamp`."""
    out = subprocess.run(["find", str(root), "-name", ".git", "-prune", "-o", "-type", "f", "-newer", str(stamp), "-print"], capture_output=True, text=True).stdout.split("\n")
    return [Path(f) for f in out if f.endswith(SOURCES)]


def changes(since):
    """{file: words of its changed lines}"""
    stamp = since or STATE / "last"; found = {}; base = original()
    for f in newer(TREE / "src", stamp) + newer(TREE / "framework-include", stamp) if stamp.exists() else []:
        inside = f.relative_to(TREE)
        if "external/OpenSwiftUI" in str(inside): continue
        before = next((p for p in (OLD / inside, base / inside if base else OLD / "none") if p.exists()), None)
        a = code(before.read_text(errors="replace")).splitlines() if before else []; b = code(f.read_text(errors="replace")).splitlines()
        if a == b: continue
        lines = [l[1:] for l in difflib.unified_diff(a, b, n=0, lineterm="") if l[:1] in "+-" and l[:3] not in ("+++", "---")]
        found[f] = {w for l in lines for w in WORD.findall(l)} - DULL
    return found


def tests():
    """{(group, file): words}, kept between rounds for files that didn't change."""
    keep = STATE / "words.json"; known = json.loads(keep.read_text()) if keep.exists() else {}; out = {}; places = {"main": TREE / "tests/src"}
    for d in (TREE / "src/external").glob("*/tests"): places[d.parent.name] = d
    for group, folder in places.items():
        for f in sorted(folder.rglob("*")):
            if f.suffix not in (".m", ".c") or not f.is_file(): continue
            stamp = f.stat().st_mtime; k = known.get(str(f))
            if not k or k[0] != stamp: k = [stamp, sorted(set(WORD.findall(code(f.read_text(errors="replace")))) - DULL)]
            out[(group, f)] = set(k[1]); known[str(f)] = k
    keep.write_text(json.dumps({str(f): known[str(f)] for _, f in out}))
    return out


def choose(changed, all_tests, most, last):
    known_by = collections.Counter(w for words in all_tests.values() for w in words); n = len(all_tests)
    words = {w for f, ws in changed.items() if "/tests/" not in str(f) for w in ws}
    weight = {w: math.log(n / known_by[w]) for w in words if 0 < known_by[w] < n * 0.05}
    scores = {t: sum(weight[w] for w in ws & weight.keys()) / math.sqrt(len(ws) + 20) * 10 for t, ws in all_tests.items()}  # long tests know many words
    order = [t for t in sorted(scores, key=lambda t: -scores[t]) if scores[t] > 4]
    failed = [t for t in order[:most * 2] if last.get(f"{t[0]}--{t[1].stem}", ("",))[0] == "FAIL"]
    first = [t for t in all_tests if t[1] in changed] + failed
    return list(dict.fromkeys(first + order))[:most]


def results():
    f = STATE / "results.tsv"
    return {l.split("\t")[0]: tuple(l.split("\t")[1:]) for l in f.read_text().splitlines()} if f.exists() else {}


def step(name, command, log, **env):
    begin = time.time()
    with open(log, "w") as out: code = subprocess.run([str(c) for c in command], stdout=out, stderr=subprocess.STDOUT, cwd=LAB, env=os.environ | {k: str(v) for k, v in env.items()}).returncode
    took = time.time() - begin; print(f"{name}: {took:.0f} s" + ("" if code == 0 else f", ended with {code}, see {log}"), flush=True)
    return code, took


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("parts"); p.add_argument("targets", nargs="*"); p.add_argument("--dry", action="store_true"); p.add_argument("--tests", type=int, default=60)
    p.add_argument("--apps", default=""); p.add_argument("--seed", type=Path, help="a folder of recut.py's patches: what they change counts as known"); p.add_argument("--since", type=Path)
    a = p.parse_args(); parts = LAB / a.parts; STATE.mkdir(parents=True, exist_ok=True); begin = time.time(); stamp = STATE / "now"; stamp.touch()
    if a.seed: return seed(a.seed)
    changed = changes(a.since); swift = newer(SWIFTUI, a.since or STATE / "last") if (a.since or STATE / "last").exists() else []
    last = results(); picked = choose(changed, tests(), a.tests, last)
    print(f"{len(changed)} files changed, {len(swift)} of SwiftUI's; {len(picked)} tests have to do with it")
    for f in list(changed)[:30]: print("  ", f.relative_to(TREE))
    if a.dry:
        for g, f in picked: print("  test", g, f.name)
        return 0
    if changed or a.targets:
        targets = a.targets or (DEV / "cloud/targets.txt").read_text().split()
        since = STATE / "build"; since.touch()
        step("build", ["./dev.sh", "cycle", "-k0", *targets], STATE / "dev.log")
        text = (LAB / "scratch/dev-cycle.log").read_text(errors="replace"); bad = re.findall(r"^FAILED: .*|^.*error: .*", text, re.M)
        if "build ended 0" not in text:
            print("the build failed:", *bad[:20], sep="\n  "); return 1
        step("lay", [sys.executable, HERE / "lay_built.py", LAB / "devbuild", parts, since], STATE / "lay.log"); print("  ", (STATE / "lay.log").read_text().strip()[-200:])
    if swift:
        code, _ = step("SwiftUI", [sys.executable, HERE / "swbuild.py", a.parts], STATE / "swiftui.log")
        if code: print((STATE / "swiftui.log").read_text()[-3000:]); return 1
    subprocess.run(["chown", "-R", "lab", parts], check=False)
    worse = []
    if picked:
        names = "^(" + "|".join(re.escape(f.name) for _, f in picked) + ")$"; groups = sorted({g for g, _ in picked})
        for _, f in picked: subprocess.run(["chown", "lab", f], check=False)
        step("tests", [DEV / "cloud/as-lab.sh", sys.executable, HERE / "alltests.py", "run", "cycle", *groups], STATE / "tests.log",
             ONLY=names, BUILD=LAB / "builds/all95-lab", MACLAB_PARTS=parts, JOBS=os.environ.get("JOBS", "4"))
        now = {l.split("\t")[0]: l.split("\t")[1:] for l in (LAB / "scratch/all-cycle.tsv").read_text().splitlines()}; count = collections.Counter(v[0] for v in now.values())
        print("  ", ", ".join(f"{n} {k}" for k, n in count.items()))
        for name, v in sorted(now.items()):
            test = re.sub(r"-(x86_64|arm64)$", "", name); was = last.get(test, ("",))[0]
            if v[0] != "ok" and was == "ok": worse.append(test)
            if v[0] != "ok" or was not in ("", "ok"): print(f"   {v[0]:4} (was {was or 'never run'}) {test}  {' '.join(v[3:])[:150]}")
            last[test] = (v[0], time.strftime("%Y-%m-%d %H:%M"), a.parts)
        (STATE / "results.tsv").write_text("".join("\t".join((k, *v)) + "\n" for k, v in sorted(last.items())))
    if a.apps:
        step("apps", [DEV / "cloud/apps.sh", "cycle", parts, *a.apps.split(",")], STATE / "apps.log"); print((STATE / "apps.log").read_text()[-1500:] or (LAB / "scratch/apps-cycle.log").read_text()[-1500:])
    for f in changed:
        to = OLD / f.relative_to(TREE); to.parent.mkdir(parents=True, exist_ok=True); to.write_bytes(f.read_bytes())
    stamp.replace(STATE / "last"); took = time.time() - begin
    subprocess.run([sys.executable, DEV / "compat/ledger.py", "add", "one round of work, seconds", f"{took:.0f}", f"{len(changed)} files, {len(swift)} of SwiftUI, {len(picked)} tests, {len(worse)} got worse"])
    print(f"round: {took:.0f} s;", f"WORSE THAN BEFORE: {' '.join(worse)}" if worse else "nothing got worse")
    return bool(worse)


if __name__ == "__main__":
    sys.exit(main())
