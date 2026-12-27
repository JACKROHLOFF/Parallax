"""first_look.py APP...: apps from apps/new nobody has tried here: copy into the Mac's Applications folder, open, photograph, quit with Command-Q. LOOK_ENV="A=1 B=2" for the app's environment. A diagnosis, half a minute each."""
import json, os, subprocess, sys, time
from pathlib import Path
import mac
from desktop import OUT, Desktop
desk = Desktop(); subprocess.run([str(mac.DARLING / "bin/darling"), "shell", "/usr/bin/true"], cwd="/", stdin=subprocess.DEVNULL, capture_output=True, timeout=60)
wait = float(os.environ.get("LOOK_SECONDS", "14")); macapp = mac.setup()
for name in sys.argv[1:]:
    name, *more = name.split("+")  # love+/fixtures/x: opened with a file
    source = sorted(p for p in Path("/apps/new", name, "app").glob("**/*.app") if p.is_dir() and not any(q.suffix == ".app" for q in p.parents))[0]
    target = mac.PREFIX / "Applications" / source.name; target.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["cp", "-r", "--reflink=auto", "--preserve=mode,timestamps,links", str(source), str(target)], check=True); subprocess.run(["chmod", "-R", "u+w", str(target)])
    plist = macapp._plist(target); main = f"/Applications/{source.name}/Contents/MacOS/{plist.get('CFBundleExecutable') or source.stem}"
    begin = time.monotonic(); job = desk.start([str(mac.DARLING / "bin/darling"), "shell", *(["/usr/bin/env", *os.environ["LOOK_ENV"].split()] if os.environ.get("LOOK_ENV") else []), main, *[mac.guest(m) for m in more]], f"{name}.log", cwd="/", stdin=subprocess.DEVNULL)
    seen = None
    while time.monotonic() - begin < wait and job.poll() is None:
        now = [(w["title"], [round(v) for v in w["area"]]) for w in desk.windows()]
        if now != seen: print(f"{name} {time.monotonic() - begin:4.1f} s: windows {now}", flush=True); seen = now
        time.sleep(.25)
    desk.photo(f"look-{name}"); alive = job.poll() is None
    print(f"{name}: {'running' if alive else f'ended with {job.returncode}'} after {time.monotonic() - begin:.0f} s, {len(desk.windows())} window(s)", flush=True)
    if alive:
        desk.do("key cmd+q"); end = time.monotonic() + 5
        while job.poll() is None and time.monotonic() < end: time.sleep(.1)
        print(f"{name}: Command-Q {'ended it with ' + str(job.returncode) if job.poll() is not None else 'did not end it'}", flush=True)
        if job.poll() is None: desk.photo(f"quit-{name}")
    log = (OUT / f"{name}.log").read_text(errors="replace").splitlines(); print(f"{name}: said {len(log)} lines", *[l[:300] for l in (log if len(log) < 14 else log[:7] + ["..."] + log[-6:])], sep="\n    ", flush=True)
    for p in mac.processes():
        if any(source.name in a for a in p["argv"][:3]):
            try: os.kill(p["pid"], 9)
            except OSError: pass
    time.sleep(1)
mac.stop(); desk.close()
