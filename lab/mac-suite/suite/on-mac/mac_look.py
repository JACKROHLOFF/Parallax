"""mac_look.py APP...: farm_look.py's twin for genuine macOS: opens the apps that lie in APPS/NAME/*.app one after another, uses each in exactly the same way (../farm_use.py, the same file; the same
witness inside the app) and writes what was seen to RUN_FOLDER/results/NAME.json. What the same app does here is the measure for Darling. In the lab's throwaway machine only (mac-host/mac), which has
no network. Apps lose their seal for it (signed anew without a name), because macOS lets nothing ride along in a sealed one; so they also lose their entitlements, as in Darling.
SEAM=1: not used, only opened, with the border recorder (seam/) in them, twice: NAME.seam.txt, NAME.seam2.txt."""
import json, lzma, os, plistlib, re, shutil, signal, subprocess, sys, time
from pathlib import Path
here = Path(__file__).resolve().parent; sys.path[:0] = [str(here), str(here.parent)]
import numpy as np
import mac
from desktop import OUT, Desktop
import farm_use
from farm_use import Use, MAKE, WORD, document_kind

WAIT, SEAM = float(os.environ.get("LOOK_SECONDS", "16")), os.environ.get("SEAM") == "1"
APPS, results = Path(os.environ.get("APPS", "/private/tmp/apps")), OUT / "results"
run = lambda *a, **k: subprocess.run(a, capture_output=True, text=True, errors="replace", **k)


class Job:
    """An app that LaunchServices started, as a double click does it: poll() is None while it lives"""
    def __init__(self, main): self.main, self.returncode, self.pid, self.gone = main, None, None, 0
    def pids(self): return {p["pid"] for p in mac.processes() if p["argv"][0].startswith(self.main.split("/Contents/")[0])}
    def poll(self):
        if self.returncode is not None: return self.returncode
        if self.pid is None:
            found = [p["pid"] for p in mac.processes() if p["argv"][0] == self.main or p["argv"][0].startswith(self.main + " ")]
            if found: self.pid = found[0]
            return None
        try: os.kill(self.pid, 0)
        except ProcessLookupError: self.returncode = 0; return 0
        return None


def drawn(desk, window):
    try: a = desk.picture(window["area"])[0] >> 4
    except Exception: return 0, 0.0
    kinds = np.bincount((a[..., 0].astype(np.int32) << 8 | a[..., 1].astype(np.int32) << 4 | a[..., 2]).ravel(), minlength=4096)
    return int((kinds > 3).sum()), round(1 - kinds.max() / max(kinds.sum(), 1), 4)


real = lambda windows: [w for w in windows if w["area"][2] > 60 and w["area"][3] > 40]


def environment(name, plist):
    folder = Path(f"/private/tmp/witness-{name}"); shutil.rmtree(folder, ignore_errors=True); folder.mkdir(parents=True)
    if kind := document_kind(plist):
        file = Path(f"/private/var/tmp/work-{name}/sample {WORD[-2:]}.{kind}"); file.parent.mkdir(parents=True, exist_ok=True); file.write_bytes(MAKE[kind][0]())
    shutil.copy(here / "witness.dylib", folder / "witness.dylib")
    return riders(folder)


def riders(folder):
    """What rides in the app: the witness, and with BORDER=N the border recorder (lab/seam) too, so that each function of the app comes with the answers that the system gave it"""
    if not os.environ.get("BORDER"): return {"DYLD_INSERT_LIBRARIES": f"{folder}/witness.dylib", "WITNESS": str(folder)}
    return {"DYLD_INSERT_LIBRARIES": f"{folder}/witness.dylib:{here}/seam.dylib", "WITNESS": str(folder), "SEAM": f"{folder}/seam.txt", "SEAM_MOST": os.environ["BORDER"], "SEAM_FUNCTIONS": str(here / "functions.tsv")}


def start(target, main, log, env):
    words = [w for k, v in env.items() for w in ("--env", f"{k}={v}")]
    said = run("open", "-n", "--stdout", str(OUT / log), "--stderr", str(OUT / log), *words, str(target))
    job = Job(main)
    if said.returncode: job.returncode, job.why = 126, (said.stderr or said.stdout).strip()[-400:]
    return job


def end(job, target):
    for p in mac.processes():
        if str(target) in p["argv"][0]:
            try: os.kill(p["pid"], signal.SIGKILL)
            except OSError: pass
    time.sleep(0.3)


def look(desk, name, target, plist, main):
    seen = {"app": name, "on": run("sw_vers", "-productVersion").stdout.strip(), "windows": [], "steps": {}, "bundle": plist.get("CFBundleIdentifier"), "version": plist.get("CFBundleShortVersionString"),
            "menu bar only": str(plist.get("LSUIElement") or 0).lower() in ("1", "true", "yes") or bool(plist.get("LSBackgroundOnly")), "needs": plist.get("LSMinimumSystemVersion")}
    log = f"{name}.log"; (OUT / log).write_text("")
    begin = time.monotonic(); job = start(target, main, log, environment(name, plist)); desk.pids = job.pids
    now = lambda: round(time.monotonic() - begin, 1); shown, best = None, (0, 0.0)
    while now() < WAIT and job.poll() is None:
        windows = real(desk.windows())
        if windows:
            shown = shown or now()
            if now() - shown > 3 and (best := max(best, drawn(desk, windows[0]))) and best[0] >= 12 and now() - shown > 4: break
        time.sleep(0.25)
    alive = job.poll() is None and job.pid is not None; windows = real(desk.windows()) if alive else []
    seen |= {"first window": shown, "alive": alive, "windows": [[w["title"], list(w["area"])] for w in windows], "colours": best[0], "drawn": float(best[1])}
    if job.returncode == 126: seen["trouble"] = job.why
    desk.photo(f"results/{name}")
    if alive:
        def restart(use):
            nonlocal job
            end(use.job, target)
            for f in [*use.folder.glob("*.ask"), *use.folder.glob("[0-9]*.json"), *use.folder.glob("*.half")]: f.unlink(missing_ok=True)
            again = f"{name}.{len(list(OUT.glob(f'{name}.[0-9].log'))) + 2}.log"; (OUT / again).write_text("")
            use.n = 0; use.job = job = start(target, main, again, riders(use.folder)); desk.pids = job.pids; stop = time.monotonic() + 12
            while time.monotonic() < stop and job.poll() is None and not real(desk.windows()): time.sleep(0.2)
            time.sleep(1.2); return job.poll() is None and use.ask("tree", 6) is not None
        use = Use(desk, job, name, plist); use.restart = restart; seen["tree"] = use.ask("tree", 10); use.n, use.said = use.n, {"steps": []}
        seen["use"] = use.all(); job = use.job
    if job.poll() is None:
        desk.do("key cmd+q"); stop = time.monotonic() + 5
        while job.poll() is None and time.monotonic() < stop: time.sleep(0.1)
        seen["steps"]["quit"] = "ended with 0" if job.poll() is not None else "goes on"
    seen["code"], seen["seconds"] = job.poll(), now(); end(job, target)
    if (border := Path(f"/private/tmp/witness-{name}/seam.txt")).exists(): (results / f"{name}.seam.txt.xz").write_bytes(lzma.compress(border.read_bytes(), preset=1))
    text = "\n[started again]\n".join(f.read_text(errors="replace") for f in [OUT / log, *sorted(OUT.glob(f"{name}.[0-9].log"))]); seen["log"] = text if len(text) < 60000 else text[:40000] + "\n[...]\n" + text[-20000:]
    return seen


def seam(desk, name, target, plist, main):
    """Only opened, twice, with the recorder"""
    out = {}
    for n in ("seam", "seam2"):
        file = Path(f"/private/tmp/{name}.{n}.txt"); file.unlink(missing_ok=True); log = f"{name}.{n}.log"; (OUT / log).write_text("")
        functions = here / "functions.tsv"
        env = {"DYLD_INSERT_LIBRARIES": str(here / "seam.dylib"), "SEAM": str(file), "SEAM_MOST": os.environ.get("SEAM_MOST", "3")} | ({"SEAM_FUNCTIONS": str(functions)} if functions.exists() and os.environ.get("SEAM_C", "1") == "1" else {})
        begin = time.monotonic(); job = start(target, main, log, env); desk.pids = job.pids; shown = None
        while time.monotonic() - begin < 12 and job.poll() is None:
            shown = shown or (time.monotonic() if real(desk.windows()) else None)
            if shown and time.monotonic() - shown > 3: break
            time.sleep(0.2)
        out[n] = {"window": shown and round(shown - begin, 1), "alive": job.poll() is None, "said": (OUT / log).read_text(errors="replace")[-1500:]}
        end(job, target)
        if file.exists(): shutil.move(file, results / f"{name}.{n}.txt"); out[n]["lines"] = sum(1 for _ in (results / f"{name}.{n}.txt").open(errors="replace"))
    return {"app": name, "seam": out}


desk = Desktop()
for name in sys.argv[1:]:
    try:
        source = sorted(p for p in (APPS / name).glob("**/*.app") if p.is_dir() and not any(q.suffix == ".app" for q in p.parents))[0]
        target = Path("/Applications") / source.name; shutil.rmtree(target, ignore_errors=True); shutil.move(source, target); run("chmod", "-R", "u+w", str(target)); run("xattr", "-cr", str(target))
        plist = plistlib.loads((target / "Contents/Info.plist").read_bytes()); main = f"{target}/Contents/MacOS/{plist.get('CFBundleExecutable') or source.stem}"
        signed = run("codesign", "--force", "--deep", "--sign", "-", str(target))
        if signed.returncode:  # something in it can't be signed as a whole: each program and library by itself
            for p in target.rglob("*"):
                if p.is_file() and not p.is_symlink() and p.open("rb").read(4) in (b"\xcf\xfa\xed\xfe", b"\xca\xfe\xba\xbe"): run("codesign", "--force", "--sign", "-", str(p))
            signed = run("codesign", "--force", "--sign", "-", str(target))
        seen = (seam if SEAM else look)(desk, name, target, plist, main)
        if signed.returncode: seen["not signed"] = signed.stderr[-300:]
    except Exception as e: seen = {"app": name, "trouble": f"{type(e).__name__}: {e}"[:400]}
    (results / f"{name}{'.seam' if SEAM else ''}.json").write_text(json.dumps(seen))
    print(name, {k: v for k, v in seen.items() if k not in ("log", "tree")}, flush=True)
    shutil.rmtree(APPS / name, ignore_errors=True)
    try: shutil.rmtree(target)
    except Exception: pass
desk.close()
