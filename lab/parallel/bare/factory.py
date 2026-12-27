"""factory.py [FRAMEWORK...]: asks what the main agents' factory has written (factory/objc/written/FRAMEWORK.tar.xz) everything that genuine macOS was asked (learned/FRAMEWORK.jsonl.xz: 255,575 answers for all), together with Darling's own part of each framework, on
Darling's own Foundation and AppKit; without a Mac and without a lab. In env.sh's setting. The factory's own probe.m, drive.py and ask.py ask and count. Without names: all; WORK/factory/scores.tsv gets FRAMEWORK, right, asked, sources that didn't compile.
RECORDING=learned/fresh2 other questions, EACH=5 shows wrong answers, CAUSES=20 what is wrong most often (parallel/services/native/replay.py). ALONE=1: without the written part, only what Darling has by itself. SOURCE=folder: a framework folder (include, src) in place of the saved one."""
import json, os, subprocess, sys, tarfile, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import world

HERE, TREE, WORK, T0 = Path(__file__).resolve().parent, os.environ["TREE"], Path(os.environ["WORK"]), time.time()
OBJC = Path(os.environ.get("FACTORY", HERE.parents[1] / "factory/objc")); OUT = WORK / "factory"; OUT.mkdir(exist_ok=True); saved = {p.name[:-7]: p for p in (OBJC / "written").glob("*.tar.xz")}
RECORDING = os.environ.get("RECORDING", "learned"); names = sys.argv[1:] or sorted(n for n in saved if (OBJC / RECORDING / f"{n}.jsonl.xz").exists())
for n, p in saved.items():
    if not (OUT / n / ".laid").exists() or (OUT / n / ".laid").stat().st_mtime < p.stat().st_mtime: subprocess.run(["rm", "-rf", OUT / n]); tarfile.open(p).extractall(OUT / n, filter="data"); (OUT / n / ".laid").touch()
beside = {n: [x for m in saved if m != n for x in ("-idirafter", str(OUT / m / "include"))] for n in names}  # (a folder that is named twice counts only as the last)
index = json.load(open(WORK / "index.json")); own = {n: next(([t] for t in (n, n + "_obj") if t in index), []) for n in names}
later = sorted({t for n in names if n not in world.WORLD for t in own[n]})
if later: subprocess.run([sys.executable, HERE / "cc.py", *later], check=True, env={**os.environ, "SHOW": "5"})


def compile(job):
    source, out, flags = job
    if out.exists() and out.stat().st_mtime > source.stat().st_mtime: return True
    r = subprocess.run(["bash", HERE / "guest.sh", source, out, *flags], capture_output=True, text=True, errors="replace"); out.with_suffix(".err").write_text(r.stderr); return r.returncode == 0


probe = OUT / "probe.o"; assert compile((OBJC / "probe.m", probe, [])), (OUT / "probe.err").read_text()[:2000]
jobs = {}
for n in names:
    folder = Path(os.environ["SOURCE"]) if os.environ.get("SOURCE") else OUT / n; (OUT / n / "obj").mkdir(parents=True, exist_ok=True)
    jobs[n] = [] if os.environ.get("ALONE") else [(s, OUT / n / "obj" / (s.stem + ".o"), ["-idirafter" if n in world.WORLD else "-I", str(folder / "include"), "-I" + str(folder / "src"), *beside[n], "-fno-objc-arc", "-Wno-error"]) for s in sorted((folder / "src").glob("*.m")) + [x for x in [folder / "manual.m"] if x.exists()]]
with ThreadPoolExecutor(os.cpu_count()) as pool: done = dict(zip([j[1] for n in names for j in jobs[n]], pool.map(compile, [j for n in names for j in jobs[n]])))
print(f"{len(done)} written sources, {sum(done.values())} compiled, {time.time() - T0:.0f} s", file=sys.stderr)


def ask(n):
    objects = [j[1] for j in jobs[n] if done[j[1]]]; extra = []
    if n not in world.WORLD: world.LATER[n] = (world.F, own[n]); extra = [n]
    folder = OUT / n / "asked"; folder.mkdir(exist_ok=True); real = f"/Users/bare/factory/{n}"
    p = Path(world.program(real, [str(probe)], extra, {n: objects})); link = folder / "probe"
    if link.is_symlink() or link.exists(): link.unlink()
    link.symlink_to(p)
    r = subprocess.run([sys.executable, HERE.parent / "services/native/replay.py", n], capture_output=True, text=True, env={**os.environ, "OUT": str(folder), "OBJC": str(OBJC), "HOME": "/Users/bare", "PARTS": os.environ.get("PARTS", "2"), "IMMUTABLE": str(OUT / "immutable.json"), "PYTHONPATH": ""})
    bad = sum(not done[j[1]] for j in jobs[n]); said = r.stdout.strip().split("\n"); return n, said, bad, r.stderr[-300:]


results = []
with ThreadPoolExecutor(int(os.environ.get("JOBS", 1 if len(names) == 1 else 4))) as pool:
    if len(names) > 1 and not (OUT / "immutable.json").exists(): results.append(ask(names[0])); names = names[1:]
    for n, said, bad, errors in list(results) + list(pool.map(ask, names)):
        print("\n".join(said) if said[0] else f"{n}\t0\t0\t{errors!r}", f"\t{bad} not compiled" if bad else "", flush=True); results.append((n, said[0], bad))
rows = [r for r in results if len(r) == 3 and r[1].count("\t") >= 2]; same, of = (sum(int(r[1].split("\t")[k]) for r in rows) for k in (1, 2))
print(f"{len(rows)} frameworks: {same} of {of} ({100 * same / max(of, 1):.1f} %), {time.time() - T0:.0f} s")
if not sys.argv[1:]: (OUT / "scores.tsv").write_text("".join(f"{r[1]}\t{r[2]}\n" for r in rows))
