"""farm_look.py APP...: opens apps that nobody has tried, one after another, uses each a little (a click, a few letters, Settings, Quit) and writes what was seen to
/run-folder/results/APP.json with a picture beside it. farm/farm.py starts it, many at a time, and judges. Nothing here knows any app."""
import json, lzma, os, platform, re, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
import mac
from desktop import OUT, Desktop
from farm_use import Use

WAIT, results = float(os.environ.get("LOOK_SECONDS", "16")), OUT / "results"
results.mkdir(exist_ok=True)
WITNESS = Path("/probes/witness.dylib").exists() and os.environ.get("WITNESSED", "1") == "1"
desk = Desktop()
subprocess.run([str(mac.DARLING / "bin/darling"), "shell", "/usr/bin/true"], cwd="/", stdin=subprocess.DEVNULL, capture_output=True, timeout=60)
macapp = mac.setup()
if style := os.environ.get("MENU"):  # screen: a menu bar along the top of the screen, as on macOS. Darling's own choice without a desktop menu is a strip inside the main window, which makes that 22 points higher
    subprocess.run([str(mac.DARLING / "bin/darling"), "shell", "/usr/bin/defaults", "write", "org.darlinghq.AppKit", "DarlingMenuBarStyle", style], cwd="/", stdin=subprocess.DEVNULL, capture_output=True, timeout=60)


def drawn(window):
    """How much there is to see in a window: the number of its colours (of 4,096) and the share of what isn't its commonest colour."""
    try:
        a = np.asarray(desk.picture(window["area"])[0])[..., :3] >> 4
    except Exception:
        return 0, 0.0
    kinds = np.bincount((a[..., 0].astype(np.int32) << 8 | a[..., 1].astype(np.int32) << 4 | a[..., 2]).ravel(), minlength=4096)
    return int((kinds > 3).sum()), round(1 - kinds.max() / max(kinds.sum(), 1), 4)


def real(windows):
    return [w for w in windows if w["area"][2] > 60 and w["area"][3] > 40]


SAYS_WHY = re.compile(r"Library not loaded|Symbol not found|uncaught exception|Terminating app|Fatal error|panicked at|Darling doesn't have this function yet: _\$")


DIES = "set pagination off\nhandle all nostop noprint pass\nhandle SIGSEGV SIGBUS SIGILL SIGTRAP SIGABRT SIGFPE stop print nopass\ncontinue\n"


def stack_of(pid, script=(), seconds=40):
    """What the debugger says about the process: the fault or just where its first thread is, and who called whom."""
    tool = str(Path(os.environ["MACLAB_DEVTOOLS"], "bin/gdb")) if os.environ.get("MACLAB_DEVTOOLS") else "gdb"
    try:
        said = subprocess.run([tool, "-q", "-batch", "-p", str(pid), *script, "-x", "/suite/fault_x86.gdb.py" if platform.machine() == "x86_64" else "/suite/fault.gdb.py", "-x", "/suite/stacks.gdb.py"], capture_output=True, text=True, errors="replace", timeout=seconds)
        return "\n".join(line for line in (said.stdout + said.stderr).splitlines() if not re.search(r"New LWP|^warning|^Reading|^\[Thread|^\[New", line))[-9000:]
    except subprocess.TimeoutExpired:
        return "it didn't die this time"


def callers(main):
    """The app died without a word: once more, with the debugger at its side. Returns the fault and who called whom."""
    say = Path("/tmp/waiter.sh")
    say.write_text(f"#!/bin/bash\nsleep 3\nexec '{main}'\n")
    say.chmod(0o755)
    job = desk.start([str(mac.DARLING / "bin/darling"), "shell", "/bin/bash", "/Volumes/SystemRoot/tmp/waiter.sh"], "waiter.log", cwd="/", stdin=subprocess.DEVNULL)
    time.sleep(1.5)
    pid = [p["pid"] for p in mac.processes() if any(a.endswith("/tmp/waiter.sh") for a in p["argv"][:3]) and p["argv"][0] == "/bin/bash"]
    if not pid:
        job.kill()
        return "no process to look at"
    Path("/tmp/go.gdb").write_text(DIES)
    text = stack_of(pid[-1], ("-x", "/tmp/go.gdb"))
    job.kill()
    return text


for name in sys.argv[1:]:
    seen = {"app": name, "windows": [], "steps": {}}
    try:
        source = sorted(p for p in Path(os.environ.get("FARM_APPS", "/apps/new"), name, "app").glob("**/*.app") if p.is_dir() and not any(q.suffix == ".app" for q in p.parents))[0]
        target = mac.PREFIX / "Applications" / source.name
        target.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["cp", "-r", "--reflink=auto", "--preserve=mode,timestamps,links", str(source), str(target)], check=True)
        subprocess.run(["chmod", "-R", "u+w", str(target)])
        plist = macapp._plist(target)
        main = f"/Applications/{source.name}/Contents/MacOS/{plist.get('CFBundleExecutable') or source.stem}"
        seen |= {"bundle": plist.get("CFBundleIdentifier"), "version": plist.get("CFBundleShortVersionString"), "menu bar only": str(plist.get("LSUIElement") or 0).lower() in ("1", "true", "yes") or bool(plist.get("LSBackgroundOnly")),
                 "needs": plist.get("LSMinimumSystemVersion")}
        begin = time.monotonic()
        begun = lambda log: desk.start([str(mac.DARLING / "bin/darling"), "shell", "/usr/bin/env", "STUB_VERBOSE=1", "DYLD_PRINT_WARNINGS=1", *(Use.environment(name, plist) if WITNESS else []), *os.environ.get("LOOK_ENV", "").split(), main], log, cwd="/", stdin=subprocess.DEVNULL)

        def restart(use):
            """The same app once more, after it ended or hung in one of its functions"""
            for p in mac.processes():
                if any(source.name in a for a in p["argv"][:3]):
                    try:
                        os.kill(p["pid"], 9)
                    except OSError:
                        pass
            time.sleep(0.4)
            for f in [*use.folder.glob("*.ask"), *use.folder.glob("[0-9]*.json"), *use.folder.glob("*.half")]:
                f.unlink(missing_ok=True)
            use.n, starts = 0, len(list(OUT.glob(f"{name}.[0-9].log"))) + 2
            use.job = begun(f"{name}.{starts}.log")
            until = time.monotonic() + 12
            while time.monotonic() < until and use.job.poll() is None and not real(desk.windows()):
                time.sleep(0.2)
            time.sleep(1.2)
            return use.job.poll() is None and use.ask("tree", 6) is not None

        job = begun(f"{name}.log")
        now = lambda: round(time.monotonic() - begin, 1)
        shown, best = None, (0, 0.0)
        while now() < WAIT and job.poll() is None:
            windows = real(desk.windows())
            if windows:
                shown = shown or now()
                # a picture that has something to show for four seconds is enough
                if now() - shown > 3 and (best := max(best, drawn(windows[0]))) and best[0] >= 12 and now() - shown > 4:
                    break
            time.sleep(0.25)
        alive = job.poll() is None
        windows = real(desk.windows())
        seen |= {"first window": shown, "alive": alive, "windows": [[w["title"], [round(v) for v in w["area"]]] for w in windows], "colours": best[0], "drawn": best[1]}
        desk.photo(f"results/{name}")
        if alive and not windows and not seen["menu bar only"]:  # what does it wait for?
            at = [p["pid"] for p in mac.processes() if p["argv"] and p["argv"][0] == main]
            seen["callers"] = stack_of(at[0]) if at else "no process to look at"
        beside = None
        if alive and os.environ.get("WITH_GDB"):  # for one app: registers and memory of a death in the middle of its use
            Path("/tmp/go.gdb").write_text(DIES)
            at = [p["pid"] for p in mac.processes() if p["argv"] and p["argv"][0] == main]
            beside = ThreadPoolExecutor(1).submit(stack_of, at[0], ("-x", "/tmp/go.gdb"), 100)
            time.sleep(8)
        if alive and WITNESS:  # without a window too: an app of documents may well open with none, on macOS as here
            use = Use(desk, job, name, plist)
            use.restart = restart
            if (way := Path(os.environ.get("FARM_APPS", "/apps/new"), name, "path.json")).exists():  # what the same tester did with the same app on a genuine macOS
                way = json.loads(way.read_text())
                use.path, use.only, use.road = way.get("eye"), way.get("only"), way.get("road")
            seen["use"] = use.all()
            job = use.job
            if seen["use"].get("splash") and job.poll() is None:
                seen["windows"] = [[w["title"], [round(v) for v in w["area"]]] for w in real(desk.windows())]
        elif alive and windows:
            x, y, w, h = windows[0]["area"]
            for step, words in (("click", [f"move {round(x + w / 2)} {round(y + h / 2)}", "click"]), ("type", ["key a", "key b"]), ("settings", ["key cmd+comma"])):
                before = len(windows)
                try:
                    desk.do(*words)
                except Exception as e:
                    seen["steps"][step] = f"not possible: {e}"
                    continue
                time.sleep(2.5 if step == "settings" else 0.8)
                if job.poll() is not None:
                    seen["steps"][step] = f"ended with {job.returncode}"
                    break
                windows = real(desk.windows())
                seen["steps"][step] = "a new window" if len(windows) > before else "goes on"
            if seen["steps"].get("settings") == "a new window":
                desk.photo(f"results/{name}-settings")
        if beside and not beside.done():
            time.sleep(3)
        if beside and beside.done():
            seen["debugger"] = beside.result()
        if job.poll() is None:
            desk.do("key cmd+q")
            end = time.monotonic() + 5
            while job.poll() is None and time.monotonic() < end:
                time.sleep(0.1)
            seen["steps"]["quit"] = f"ended with {job.returncode}" if job.poll() is not None else "goes on"
        seen["code"], seen["seconds"] = job.poll(), now()
        if WITNESS:
            seen["methods used"] = Use.used(name, results / f"{name}.used.xz")
            if (border := Path(f"/tmp/witness-{name}/seam.txt")).exists():
                (results / f"{name}.seam.txt.xz").write_bytes(lzma.compress(border.read_bytes(), preset=1))
        for p in mac.processes():
            if any(source.name in a for a in p["argv"][:3]):
                try:
                    os.kill(p["pid"], 9)
                except OSError:
                    pass
        time.sleep(0.5)
        log = (OUT / f"{name}.log").read_text(errors="replace") + "".join(f"\n[started again]\n{f.read_text(errors='replace')}" for f in sorted(OUT.glob(f"{name}.[0-9].log")))
        seen["log"] = log if len(log) < 120000 else log[:80000] + "\n[...]\n" + log[-40000:]
        if (seen["code"] or 0) > 128 and not SAYS_WHY.search(log):
            told = re.findall(r"^WITNESS fault signal.*?(?=^WITNESS fault told|\Z)", log, re.M | re.S)
            seen["callers"] = told[-1][:9000] if told else callers(main)  # the witness was there; if the app has fault handlers of its own, once more with a debugger
        subprocess.run(["chmod", "-R", "u+w", str(target)])
        subprocess.run(["rm", "-rf", str(target)])
    except Exception as e:
        seen["trouble"] = f"{type(e).__name__}: {e}"[:400]
    (results / f"{name}.json").write_text(json.dumps(seen))
    print(name, {k: v for k, v in seen.items() if k != "log"}, flush=True)
mac.stop()
desk.close()
