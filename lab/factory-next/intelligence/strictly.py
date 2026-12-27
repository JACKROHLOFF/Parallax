#!/usr/bin/env python3
"""strictly.py: every small test program there is, run in strict memory (mac-suite/suite/strict.h). Finds where Darling reads what isn't its own, without an application and without a Mac.

A program that reads beyond a block, or a block that was given back, mostly gets away with it: it reads what happens to lie there. In an application that ends as a crash in one start of three, somewhere else.
Here a part of all blocks ends at a forbidden page, so the first wrong reading ends the program and says who made the block, who gave it back and who read it. That it is wrong needs no comparison with macOS.
What Darling's own tests check doesn't matter here: they are only a way to have its functions called.

  strictly.py run STATE PARTS [N[:SEED] [PATTERN [COUNT]]]    one block in N (4). To LAB/laws/strictly-STATE.jsonl, one line for each program that read wrongly
  strictly.py tell STATE [OLD]                              the causes: who read, who made the block; with the shortest program that shows each; ../cases/strictly/STATE.json

WIDE: sandboxes at once (3). A block that a test itself made and misread is the test's fault: these are told apart."""
import collections, json, os, random, re, shutil, subprocess, sys, tempfile, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent; LAB = Path(os.environ.get("LAB", "/srv/lab")); TESTS = LAB / "probes/all/x86_64"; OUT = LAB / "laws"
PLUMBING = re.compile(r"(?i)strict|strictly|\b(_?malloc|_?calloc|_?realloc|_?free|_?valloc|malloc_zone\w*|_?memmove\S*|_?memcpy\S*|_?memcmp\S*|_?bcmp\S*|_?strlen\S*|_?strcmp\S*|_?memset\S*|_?bzero\S*|_?memchr\S*|_?strncmp\S*|_platform_\w+|objc_msgSend\w*|objc_release\w*|objc_retain\w*|_?objc_autorelease\w*|"
                      r"objc_storeStrong|_objc_rootRelease|_objc_rootRetain|_objc_rootDealloc|object_dispose|_objc_rootAlloc\w*|objc_alloc\w*|\+\[NSObject \S+\]|-\[NSObject \S+\]|NSAllocateObject|NSDeallocateObject|class_createInstance\w*|_class_createInstance\w*|CFAllocatorAllocate|CFAllocatorDeallocate|_CFRuntimeCreateInstance|CFRelease|CFRetain|_CFRelease|_CFRetain|"
                      r"_Znwm\w*|_ZdlPv\w*|_Znam|_ZdaPv|AutoreleasePoolPage\S*|_ZN19AutoreleasePoolPage\S*|objc_autoreleasePool\w*|swift_(retain|release|alloc\w*|slowAlloc)\w*)( |$)")


def one_group(parts, rate, programs, index):
    place = Path(tempfile.mkdtemp(prefix="all-run-", dir=LAB / "probes")); place.chmod(0o755); (place / "x").mkdir(); found = {}; n, _, seed = rate.partition(":")
    for p in programs:
        name = f"{p.name}-x86_64"; os.link(p, place / "x" / name); (place / "x" / f"{name}.env").write_text(f"DYLD_INSERT_LIBRARIES=/Volumes/SystemRoot/probes/strictly.dylib\nWITNESS_STRICT={n}:{seed or index}\n")
    env = os.environ | dict(LIMIT=str(60 + 30 * len(programs)), TEST_LIMIT="40", TEST_LINES="70", LINES_SHOWN="1000000", WIDTH_SHOWN="400", MACLAB_PASS="TEST_LIMIT TEST_LINES SCREEN_SCALE", SCREEN_SCALE="1", MACLAB_MEMORY="4G", MACLAB_PARTS=str(Path(parts).resolve()), BUILD=str(LAB / "builds/all95-lab"))
    try: said = subprocess.run([Path(os.environ["R"]) / "lab/cloud/as-lab.sh", "env", f"MACLAB_RUN={LAB}/runs/{place.name}", "suite/debug.sh", "mactest_run.sh", f"/probes/{place.name}/x"], env=env, capture_output=True, text=True, errors="replace").stdout
    finally: shutil.rmtree(place, ignore_errors=True)
    last = None
    for l in said.splitlines():
        if m := re.match(r"\s*(ok  |FAIL|SKIP) (\S+)-x86_64 \((.*?), ([\d.]+) s\)(.*)", l): last = m[2]; found[last] = [m[1].strip(), m[3], float(m[4]), [m[5].strip()]]
        elif last: found[last][3].append(l.strip())
    return found


def sees(parts, rate):
    """The two planted faults must be found, else nothing that is said here counts"""
    at = LAB / "scratch/laws/control"; at.mkdir(parents=True, exist_ok=True); some = [at / f"control--strictly-{x}" for x in ("beyond", "after")]
    r = subprocess.run([LAB / "suite/guest_build.sh", "x86_64", some[0], "11.0", HERE / "laws/strictly-control.m"], capture_output=True, text=True, env=os.environ | {"BUILD": str(LAB / "builds/all95-lab")})
    if r.returncode: sys.exit("the control doesn't build: " + r.stderr[-400:])
    shutil.copy(some[0], some[1]); found = {n: told(x[3]) for n, x in one_group(parts, rate, some, 0).items()}; good = [found.get(f"control--strictly-{x}") for x in ("beyond", "after")]
    if not (good[0] and "beyond" in good[0]["how"] and "readsBeyond" in good[0]["read"][0] and good[1] and "given back" in good[1]["how"] and "readsAfter" in good[1]["read"][0]): sys.exit(f"blind: the planted faults weren't found: {found}")
    print("sees both planted faults", flush=True)


def told(lines):
    """What a program in strict memory said before it ended: how, and who"""
    if "STRICTLY" not in lines: return None
    at = lines[len(lines) - 1 - lines[::-1].index("STRICTLY"):]; pick = lambda word: [re.sub(r" \+ \d+$", "", l.split(word, 1)[1].strip()) for l in at if l.startswith(word)]
    how = next((l[16:].strip() for l in at if l.startswith("WITNESS strict:")), ""); return {"how": how, "read": pick("read by") + pick("from"), "made": pick("made by"), "back": pick("given back by")}


def run(state, parts, rate="4", pattern="", count=None):
    OUT.mkdir(exist_ok=True); sees(parts, rate); skip = set((LAB / "suite/alltests-skip.txt").read_text().split("\n")); began = time.time()
    programs = [p for p in sorted(TESTS.iterdir()) if not p.suffix and re.search(pattern, p.name) and p.name not in skip]; random.Random(7).shuffle(programs); programs = programs[:int(count) if count else None]
    wide = int(os.environ.get("WIDE", "3")); size = 40; groups = [programs[i:i + size] for i in range(0, len(programs), size)]; f = OUT / f"strictly-{state}.jsonl"; counts = collections.Counter()
    with ThreadPoolExecutor(wide) as pool, f.open("a") as out:
        for k, found in enumerate(pool.map(lambda g: one_group(parts, rate, g[1], g[0]), enumerate(groups))):
            for name, (ok, code, seconds, lines) in found.items():
                t = told(lines); counts["wrong" if t else ok] += 1
                if t: out.write(json.dumps({"test": name, "rate": rate, "seed": k, "seconds": seconds, **t}) + "\n")
            counts["no answer"] += len(groups[k]) - len(found); out.flush(); print(f"{time.time() - began:5.0f} s  {(k + 1) * size:5} of {len(programs)}  {dict(counts)}", flush=True)


def who(stack):
    """The first in a stack that isn't plumbing"""
    return next((s for s in stack if not PLUMBING.search(s.split("  ", 1)[-1])), stack[0] if stack else "?")


def causes(state):
    f = OUT / f"strictly-{state}.jsonl"; by = collections.defaultdict(list)
    for l in f.read_text().splitlines() if f.exists() else []:
        d = json.loads(l); kind = "given back" if "given back" in d["how"] else "beyond" if "beyond" in d["how"] else "before" if "before" in d["how"] else "elsewhere"
        by[(kind, who(d["read"]), who(d["back"] or d["made"]))].append(d)
    return by


def tell(state, old=None):
    new, was = causes(state), causes(old) if old else {}; to = HERE.parent / "cases/strictly"; to.mkdir(parents=True, exist_ok=True); out = []
    for (kind, reader, maker), some in sorted(new.items(), key=lambda x: -len({d["test"] for d in x[1]})):
        tests = sorted({d["test"] for d in some}); best = min(some, key=lambda d: d["seconds"]); own = lambda s: s.split("  ")[0] in {t.partition("--")[2] + "-x86_64" for t in tests}
        out.append({"kind": kind, "reads": reader, "gave back" if kind == "given back" else "made": maker, "whose": "the test's own" if own(reader) else "Darling", "tests": len(tests), "shortest": best["test"], "rate": f"{best['rate'].partition(':')[0]}:{best['seed']}", "how": best["how"], "stack": best["read"][:10], "made by": best["made"], "given back by": best["back"]})
        print(f"{len(tests):4} programs  {kind:10} read by {reader[:70]:72} {'given back' if kind == 'given back' else 'made'} by {maker[:70]:72} {'(test itself) ' if own(reader) else ''}e.g. {best['test'][:60]}")
    if old: print(f"mended since {old}: {len(set(was) - set(new))}, new: {len(set(new) - set(was))}")
    (to / f"{state}.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["run"] and 3 <= len(a) <= 6: run(*a[1:])
    elif a[:1] == ["tell"] and len(a) in (2, 3): tell(*a[1:])
    else: sys.exit(__doc__)
