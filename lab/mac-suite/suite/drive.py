"""drive.py APP[+FILE] STEP...: use an app from apps/new. A step is a command of lab-input ("key cmd+q", "type text", "click", "double", "scroll 3"), or
"at X Y" (point at a place in the app's largest window; "at! X Y" of the screen), "photo NAME", "sharp NAME" (every pixel of the 2x screen), "windows", "wait SECONDS", "until TITLE" (a window whose title has it),
"mac COMMAND" (in the same Mac folder), "alive", "stacks" (what each thread does; "stacks NAME" of another process), "end SECONDS" (wait until the app ends by itself, at most so long),
"relaunch" (after a clean exit, start again in the same profile without the first launch’s +FILE inputs). SAID=N shows up to N lines of what it said. Files are copied into the Mac's home first. LOOK_ENV as in first_look.py; WATCH=NAME loads probes/NAME.dylib (insert_build.sh) into it and
keeps what that writes to /tmp/NAME-*. A diagnosis, no verdict."""
import os, shutil, subprocess, sys, time
from pathlib import Path
import mac
from desktop import OUT, Desktop
desk = Desktop(); D = str(mac.DARLING / "bin/darling"); subprocess.run([D, "shell", "/usr/bin/true"], cwd="/", stdin=subprocess.DEVNULL, capture_output=True, timeout=60)
macapp = mac.setup(); name, *files = sys.argv[1].split("+")
source = sorted(p for p in Path("/apps/new", name, "app").glob("**/*.app") if p.is_dir() and not any(q.suffix == ".app" for q in p.parents))[0]
target = mac.PREFIX / "Applications" / source.name; target.parent.mkdir(parents=True, exist_ok=True)
subprocess.run(["cp", "-r", "--reflink=auto", "--preserve=mode,timestamps,links", str(source), str(target)], check=True); subprocess.run(["chmod", "-R", "u+w", str(target)])
work = mac.PREFIX / "private/var/tmp/work"; work.mkdir(parents=True, exist_ok=True); given = []
for f in files: shutil.copy(f, work); (work / Path(f).name).chmod(0o644); given.append(f"/private/var/tmp/work/{Path(f).name}")
watch = os.environ.get("WATCH"); env = os.environ.get("LOOK_ENV", "").split()
if watch: shutil.copy(f"/probes/{watch}.dylib", mac.PREFIX / "private/var/tmp"); env.append(f"DYLD_INSERT_LIBRARIES=/private/var/tmp/{watch}.dylib")
plist = macapp._plist(target); main = f"/Applications/{source.name}/Contents/MacOS/{plist.get('CFBundleExecutable') or source.stem}"
app_command = [D, "shell", *(["/usr/bin/env", *env] if env else []), main, *os.environ.get("APP_ARGS", "").split()]
launch_logs = [f"{name}.log"]
begin = time.monotonic()
job = desk.start([*app_command, *given], launch_logs[0], cwd="/", stdin=subprocess.DEVNULL)
say = lambda *a: print(f"{time.monotonic() - begin:5.1f} s", *a, flush=True)
shown = lambda: [(w["title"], [round(v) for v in w["area"]]) for w in desk.windows()]
def until(title, limit=20):
    end = time.monotonic() + limit
    while time.monotonic() < end and job.poll() is None:
        if any(title in (w["title"] or "") for w in desk.windows()): return True
        time.sleep(.1)
    say(f"no window with {title!r}: {shown()}")
relaunch_error = None
for step in sys.argv[2:]:
    word, _, rest = step.partition(" ")
    if word == "js":  # with APP_ARGS=--remote-debugging-port=9222
        import cdp
        try: say(rest[:60], "->", cdp.ask(rest))
        except Exception as e: say(rest[:60], "no answer:", repr(e))
    elif word == "photo": desk.photo(rest); say("photo", rest)
    elif word == "sharp": desk.photo(rest, desk.scale); say("photo in the screen's own pixels", rest)
    elif word == "windows": say(shown())
    elif word == "wait": time.sleep(float(rest))
    elif word == "until": until(rest) and say("window", rest)
    elif word == "end":
        try: job.wait(float(rest))
        except subprocess.TimeoutExpired: say(f"still running after {rest} s")
    elif word == "relaunch":
        status = job.poll()
        if status != 0:
            state = "still running" if status is None else f"exited with {status}"
            relaunch_error = f"relaunch requires the previous launch to exit cleanly: {state}"
            break
        log_name = f"{name}-launch-{len(launch_logs) + 1}.log"
        job = desk.start(app_command, log_name, cwd="/", stdin=subprocess.DEVNULL)
        launch_logs.append(log_name)
        say(f"launch {len(launch_logs)} started")
    elif word == "stacks":  # what each thread of the app does; "stacks NAME" of the processes with NAME in their first words
        for p in mac.processes():
            if any((rest or source.name) in a for a in p["argv"][:3]) and "mldr" in p["exe"]:
                say("stacks of", p["pid"], p["argv"][:2])
                print(subprocess.run(["gdb", "-q", "-batch", "-p", str(p["pid"]), "-x", "/suite/stacks.gdb.py"], capture_output=True, text=True, errors="replace", timeout=60).stdout[-9000:], flush=True)
    elif word == "alive": say("running" if job.poll() is None else f"ended with {job.returncode}")
    elif word == "mac": r = subprocess.run([D, "shell", "/bin/sh", "-c", rest], cwd="/", stdin=subprocess.DEVNULL, capture_output=True, text=True, errors="replace", timeout=40); say(f"{rest}: {r.returncode}", (r.stdout + r.stderr)[-1500:])
    elif word in ("at", "at!"):
        x, y = map(float, rest.split()); at = (0, 0) if word == "at!" or not desk.windows() else desk.windows()[0]["area"][:2]
        desk.do(f"move {int(at[0] + x)} {int(at[1] + y)}", "sleep 60")
    else: desk.do(step, "sleep 60"); time.sleep(.1 + len(rest) * .02 * (word == "type"))
time.sleep(.5); say("running" if job.poll() is None else f"ended with {job.returncode}")
most = int(os.environ.get("SAID") or 14)
for log_name in launch_logs:
    log = (OUT / log_name).read_text(errors="replace").splitlines()
    label = f"{log_name}: " if len(launch_logs) > 1 else ""
    print(f"{label}said {len(log)} lines", *[l[:260] for l in (log if len(log) < most else log[:most // 2] + ["..."] + log[-(most // 2 - 1):])], sep="\n    ")
for f in given: shutil.copy(work / Path(f).name, OUT / f"after-{Path(f).name}")
if watch: [shutil.copy(f, OUT) for d in ("private/tmp", "private/var/tmp") for f in (mac.PREFIX / d).glob(f"{watch}-*")]
mac.stop(); desk.close()
if relaunch_error is not None:
    sys.exit(relaunch_error)
