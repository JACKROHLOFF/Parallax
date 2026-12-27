#!/usr/bin/env python3
"""pen.py: a stranger's Mac app on Darling's own libraries in a plain Linux process (parallel/bare), inside a wall: no network, no other process to be seen, nothing writable but a folder that is thrown away.
In the setting of parallel/bare/env.sh (TREE, WORK).

  pen.py run APP.app [SECONDS]        starts it and shows what it writes; PICTURES=folder: every window as a picture
  pen.py explore APP.app OUT.json [NAME]   tries every function of the app with the farm's explorer (mac-suite/suite/explore.h) and writes a result that farm/functions.py can read; with the farm's NAME it goes the way that was gone on macOS
A second app that asks for the same thing costs nothing new: the list of libraries is kept until Darling's objects change."""
import importlib.util, json, os, resource, shutil, signal, subprocess, sys, tempfile, time
from pathlib import Path

HERE = Path(__file__).resolve().parent; DEV = HERE.parents[2]; BARE = DEV / "parallel/bare"; TREE, WORK = os.environ["TREE"], os.environ["WORK"]
JUMP = os.environ.get("JUMP", "1") != "0"  # the clock that jumps (clock.c): what only waits costs nothing
WRITABLE = ("Users", "private", "var", "Library")  # of the Mac's folders; the rest is read only


RIDERS = {"witness": DEV / "mac-suite/suite/witness.m", "conductor": HERE / "conductor.m", "keyboard": HERE / "keyboard.m", "seam": DEV / "seam/seam.m", "seam_asm": DEV / "seam/seam_asm.S"}


def rides(*more):
    """The explorer and what else rides along (seam: the border recorder), compiled for the guest"""
    out = []
    for name, src in ((n, RIDERS[n]) for n in ("witness", "conductor", "keyboard", *more, *(("seam_asm",) if "seam" in more else ()))):
        o = Path(WORK, "t", f"ride-{name}.o"); newest = max(p.stat().st_mtime for p in ([src] if src.parent == HERE else src.parent.glob("*.[mh]")))
        if not o.exists() or o.stat().st_mtime < newest: subprocess.run(["bash", BARE / "guest.sh", src, o, *(f"-I{TREE}/src/external/cocotron/CoreGraphics{x}" for x in ("", "/private-include", "/include"))], check=True)
        out.append(str(o))
    return out


def lay(app, ride=()):
    r = subprocess.run([sys.executable, "-I", "-c", f"import sys, runpy; sys.path.insert(0, {str(BARE)!r}); sys.argv = ['app.py', {str(app)!r}]; runpy.run_path({str(BARE / 'app.py')!r}, run_name='__main__')"], capture_output=True, text=True, env={**os.environ, "LAY": "1", "RIDE": ",".join(ride)})
    if r.returncode or not r.stdout.strip().startswith("{") and "\n{" not in r.stdout: raise RuntimeError((r.stderr or r.stdout)[-1500:])
    return json.loads(r.stdout[r.stdout.index('{"command"'):])


class Pen:
    """One run's wall and its throwaway folder"""
    def __init__(self, laid, env=None, more=()):
        self.laid = laid; self.at = Path(tempfile.mkdtemp(prefix="pen-", dir=os.environ.get("PENS", "/tmp"))); self.root = Path(WORK, "root"); self.job = None
        for d in WRITABLE:
            if (self.root / d).exists(): shutil.copytree(self.root / d, self.at / d, symlinks=True)
        for d in ("private/tmp", "private/var/tmp/witness", "private/var/folders"): (self.at / d).mkdir(parents=True, exist_ok=True)
        self.env = {"PATH": "/usr/bin", "LANG": "en_US.UTF-8", "HOME": "/Users/bare", "CFFIXED_USER_HOME": "/Users/bare", "USER": "bare", "LLVM_PROFILE_FILE": "/dev/null", "LOGNAME": "bare", "TMPDIR": "/private/tmp/", "XDG_CACHE_HOME": "/tmp/cache", **{k: v for k, v in os.environ.items() if k.startswith("BARE_") and k != "BARE_PICTURES"}, **(env or {})}
        if JUMP: self.env["BARE_JUMP"] = self.env["BARE_OWN_FAULTS"] = "1"
        self.more = list(more)

    def command(self):
        ro = lambda p: ["--ro-bind", str(p), str(p)]
        c = ["bwrap", "--unshare-all", "--die-with-parent", "--new-session", "--clearenv", "--ro-bind", "/usr", "/usr", "--symlink", "usr/lib", "/lib", "--symlink", "usr/lib64", "/lib64", "--symlink", "usr/bin", "/bin", "--ro-bind-try", "/etc/fonts", "/etc/fonts", "--ro-bind-try", "/etc/ld.so.cache", "/etc/ld.so.cache",
             "--dev", "/dev", "--proc", "/proc", "--tmpfs", "/tmp", *ro(TREE), *ro(WORK), *ro(self.laid["app"])]
        c += ["--tmpfs", str(self.root / "Applications"), "--ro-bind", self.laid["app"], str(self.root) + self.laid["guest"]]  # a folder, not a link: what asks for its real place gets one inside the Mac
        for d in WRITABLE:
            if (self.at / d).exists(): c += ["--bind", str(self.at / d), str(self.root / d)]
        for k, v in self.env.items(): c += ["--setenv", k, v]
        return c + self.more + ["--chdir", "/", self.laid["command"][0] + ("-jump" if JUMP else ""), *self.laid["command"][1:]]

    def start(self, log):
        def limits():
            resource.setrlimit(resource.RLIMIT_CORE, (0, 0)); resource.setrlimit(resource.RLIMIT_FSIZE, (1 << 30, 1 << 30)); resource.setrlimit(resource.RLIMIT_CPU, (600, 600))
        self.job = subprocess.Popen(self.command(), stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT, preexec_fn=limits); return self.job

    def end(self, keep=False):
        if self.job and self.job.poll() is None: self.job.kill(); self.job.wait()
        if not keep: shutil.rmtree(self.at, ignore_errors=True)


LEAVE = r"^(?:hide|hideOtherApplications|unhideAllApplications|_handleInsertFrom|startDictation|orderFrontCharacterPalette|_zoom[A-Z]|_tile[A-Z]|_moveToDisplay|alternateArrangeInFront|performMiniaturize|miniaturize)"


def lines(file):
    out = []
    for l in file.read_text(errors="replace").splitlines() if file.exists() else []:
        try: out.append(json.loads(l))
        except ValueError: pass
    return out


def explore(laid, road=None, only=None, most=200, seconds=300.0, env=None, still=20, limit=240, again=6, keep=(), give=None):
    """Every function of the app, by the explorer inside. Seconds are the app's own; `still` and `limit` are real ones. An app that ends in a function is started again and goes on behind it. Returns (what the farm calls "explored", the first tree, logs)"""
    out, done, logs, tree, code, began = {"functions": [], "ended by": [], "starts": 0}, [], [], None, None, time.monotonic()
    pen = Pen(laid, {"WITNESS": "/private/var/tmp/witness", "CONDUCT": "/private/var/tmp/witness", **(env or {})}); folder = pen.at / "private/var/tmp/witness"; file = folder / "explored.jsonl"
    while True:  # the same home folder for every start: what the app has saved is there again
        out["starts"] += 1; shutil.rmtree(folder); folder.mkdir()
        for k, v in (give or {}).items(): (folder / k).write_text(v)
        (folder / "explore.json").write_text(json.dumps({"leave": LEAVE, "leave name": r"\b(?:uninstall|shut ?down|restart|relaunch|emoji)\b", "most": most, "seconds": seconds, "done": done, **({"only": only} if only else {}), **({"road": road} if road else {})}))
        with open(pen.at / "log", "wb") as log:
            job = pen.start(log); last, moved, hung = -1, time.monotonic(), False
            while job.poll() is None:
                time.sleep(0.03); size = sum((folder / f).stat().st_size for f in ("explored.jsonl", "1.json") if (folder / f).exists()); now = time.monotonic()
                if size != last: last, moved = size, now
                if now - moved > still or now - began > limit: hung = True; break
        if job.poll() is None: job.kill(); job.wait()
        code = job.returncode; logs.append((pen.at / "log").read_text(errors="replace")[-200000:]); got = lines(file); out.pop("end", None)
        if tree is None and (folder / "1.json").exists():
            try: tree = json.loads((folder / "1.json").read_text(errors="replace"))
            except ValueError: pass
        for k in keep:
            if (folder / k).exists(): out.setdefault("kept", {})[k] = out.get("kept", {}).get(k, "") + (folder / k).read_text(errors="replace")
        name = None
        for l in got:
            if "menus" in l: out.setdefault("menus", l["menus"]); out.setdefault("windows", l["windows"])
            elif "settings seen" in l: out["settings seen"] = l["settings seen"]
            elif "begin" in l: name = l["begin"]
            elif "name" in l: name = None if l["name"] == name else name; out["functions"].append(l)
            elif "end" in l: out["end"] = l["end"]
        done = [f["name"] for f in out["functions"]]; most -= len(got) // 2
        if name and name not in done: out["functions"].append({"name": name, "held": "the app doesn't answer any more"} if hung else {"name": name, "ended": code}); out["ended by"].append(name); done.append(name)
        elif out.get("end") not in ("held", "the app doesn't answer"): break  # through, or it ended where no function was being tried
        if out["starts"] > again or most < 4 or time.monotonic() - began > limit: break
    pen.end()
    return out, tree, logs, code


def reference(app):
    """What the same explorer saw of this app on macOS (open recordings only)"""
    sys.path[:0] = [str(DEV / "farm")]; import against; return against.genuine().get(app)


def look(app, out, name=None, env=None):
    began = time.monotonic(); laid = lay(Path(app).resolve(), rides()); there = reference(name) if name else None; road = [f["name"] for f in (((there or {}).get("use") or {}).get("explored") or {}).get("functions", [])]
    said, tree, logs, code = explore(laid, road=road or None, env=env)
    d = {"app": name or Path(app).stem, "bundle": laid["id"], "alive": code == 0, "code": code, "seconds": round(time.monotonic() - began, 1), "not here": laid["not here"], "windows": [[w["title"], w["at"]] for w in (tree or {}).get("windows", [])], "use": {"tree": tree or {}, "explored": said}, "log": "\n==== started again ====\n".join(logs), "where": "parallel/bare"}
    Path(out).write_text(json.dumps(d)); return d


if __name__ == "__main__":
    what, app = sys.argv[1], Path(sys.argv[2]).resolve()
    if what == "run":
        laid = lay(app); print("not here:", laid["not here"]); more = []; env = {}
        if p := os.environ.get("PICTURES"): Path(p).mkdir(parents=True, exist_ok=True); more = ["--bind", str(Path(p).resolve()), "/tmp/pictures"]; env["BARE_PICTURES"] = "/tmp/pictures"
        pen = Pen(laid, env, more); began = time.monotonic(); job = pen.start(sys.stdout)
        try: job.wait(float(sys.argv[3]) if len(sys.argv) > 3 else 10); print(f"ended by itself after {time.monotonic() - began:.1f} s with {job.returncode}")
        except subprocess.TimeoutExpired: print("still running, ended here")
        pen.end()
    if what == "explore":
        d = look(app, sys.argv[3], sys.argv[4] if len(sys.argv) > 4 else None); e = d["use"]["explored"]; print(f"{d['seconds']:.0f} s, windows {len(d['windows'])}, functions tried {len(e['functions'])}, starts {e['starts']}, ended by {e['ended by']}, code {d['code']}, last {e.get('end')}")
