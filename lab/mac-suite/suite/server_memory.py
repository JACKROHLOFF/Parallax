"""How much memory Darling's server takes while its Mac programs start and end.

    server_memory.py MODE [SECONDS] [LANES]

Each lane makes one new Mac folder after another, starts the same work in it (what the Store does to install an app: two settings, then the app is copied to /Applications),
and ends it in one way, at a moment that moves from 0.3 to 4 seconds after the start:
  graceful    the program ends by itself; then `darling shutdown`
  term        SIGTERM to every Mac program but launchd
  kill        SIGKILL to every Mac program but launchd
  launchd     SIGKILL to launchd alone: its namespace, so every Mac program, ends with it
  mixed       each lane another one of these
The server is watched all the time and for 3 seconds after the end. At the first server over 400 MB: freeze it, and write what every thread
does and what its memory consists of. Run it under the sandbox's memory limit only. The last line is a JSON summary.
"""
import json, os, re, shutil, signal, subprocess, sys, threading, time
from pathlib import Path
from server_look import D, OUT, SWOLLEN, below, look, server, size
MODES, FIRST, LAST, STEPS, WATCH = ("graceful", "term", "kill", "launchd"), .3, 7., 24, 3.
APP = os.environ.get("SERVER_MEMORY_APP") or str(next(Path("/apps/arm64").glob("*/*.app")))
MODE_FS = os.environ.get("SERVER_MEMORY_FS") or "overlayfs"  # how Darling makes the Mac folder: overlayfs or copy
WORK = "defaults write org.darlinghq.AppKit WaylandAppIDPrefix test && defaults write org.darlinghq.AppKit DarlingMenuBarStyle window"
# As the Store puts an app in place: another program of the same Mac folder, right after the settings. From a folder and not from the app's
# disk image: Darling without our patches can't open that one, and every build has to do the same work here.
COPY = 'set -e; n=$(mktemp -d /Applications/.maclab-new.XXXXXX); ditto "$1" "$n/app"; mv "$n/app" "/Applications/${1##*/}"; rm -rf "$n"; sleep 1'
# WORK=image: from a real disk image, as the Store does (builds with our patches only).
IMAGE = ('v=$(hdiutil attach -nobrowse "$1" < /dev/null | tail -1 | cut -f3-); for a in "$v"/*.app; do ditto "$a" "/Applications/${a##*/}"; done; '
         'hdiutil detach "$v" || hdiutil detach -force "$v"')
if os.environ.get("SERVER_MEMORY_WORK") == "image": COPY, APP = IMAGE, str(next(Path("/cache").glob("**/vlc-*-arm64.dmg")))
one_folder = threading.Lock()  # a new folder in copy mode is much writing to the disk: one at a time
stop, lock, done = threading.Event(), threading.Lock(), []
def lane(n, mode, limit):
    i = 0
    while time.monotonic() < limit and not stop.is_set():
        how = MODES[(n + i) % 4] if mode == "mixed" else mode; at = FIRST + (LAST - FIRST) * ((i * 7 + n * 3) % STEPS) / (STEPS - 1)
        home = OUT / f"mac-{n}-{i}"; env = {**os.environ, "DPREFIX": str(home), "DARLING_NOOVERLAYFS": "1" if MODE_FS == "copy" else "0"}; i += 1; begin, top, ended, s = None, 0, None, None
        if MODE_FS == "copy": one_folder.acquire()
        asked = time.monotonic()
        job = subprocess.Popen(["/bin/bash", "-c", '"$1" shell /bin/bash -c "$2" && exec "$1" shell /bin/bash -c "$3" maclab "/Volumes/SystemRoot$4"', "sh", D, WORK, COPY, APP], env=env, cwd="/", stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        while not stop.is_set():
            t = time.monotonic(); s = s or server(home)
            if not s:  # the folder is still being set up
                if job.poll() is not None or t - asked > 40: break
                time.sleep(.01); continue
            if begin is None:
                begin = t
                if MODE_FS == "copy": one_folder.release()
            if ended is None and (t - begin > at if how != "graceful" else job.poll() is not None or t - begin > 20):
                ended = t; under = below(s) if s else []
                for p in under[:1] if how == "launchd" else under[1:] if how in ("kill", "term") else []:
                    try: os.kill(p, signal.SIGTERM if how == "term" else signal.SIGKILL)
                    except OSError: pass
            if s:
                now = size(s); top = max(top, now)
                if now > SWOLLEN:
                    with lock:
                        if not stop.is_set(): stop.set(); look(s, f"{how}, {'before the end' if ended is None else f'{t - ended:.2f} s after the end'}, {t - begin:.2f} s after the start, lane {n} round {i}, {now:.0f} MB")
                    break
            if ended is not None and t - ended > WATCH: break
            time.sleep(.01)
        left = len(below(s)) if s and server(home) else 0
        if not s:
            if MODE_FS == "copy": one_folder.release()
            job.kill(); job.wait(); done.append({"how": how, "no server": True}); (OUT / f"no-server-{n}.txt").write_text(f"asked {t - asked:.1f} s ago, exit {job.returncode}")
            return  # a lane whose folder can't start says so once
        done.append({"how": how, "work done": job.poll() == 0, "at": round((ended or time.monotonic()) - begin, 2), "top MB": round(top, 1), "server afterwards": bool(s and server(home)), "programs afterwards": left})
        job.kill(); job.wait()
        if not stop.is_set():
            subprocess.run([D, "shutdown"], env=env, capture_output=True, timeout=30)
            if p := server(home): os.kill(p, signal.SIGKILL)
        subprocess.run(["chmod", "-R", "u+rwX", str(home), f"{home}.workdir"], capture_output=True); [shutil.rmtree(x, ignore_errors=True) for x in (home, f"{home}.workdir")]
from desktop import Desktop
desk = Desktop()  # a desktop and a sound server of the sandbox's own, as an app has them
mode, seconds, lanes = (sys.argv[1:] + ["mixed", "50", "8"][len(sys.argv) - 1:])[:3]
workers = [threading.Thread(target=lane, args=(n, mode, time.monotonic() + float(seconds))) for n in range(int(lanes))]
for w in workers: w.start(); time.sleep(.15)
for w in workers: w.join()
summary = {"build": os.environ.get("SERVER_MEMORY_BUILD", "?"), "folder": MODE_FS, "app": APP.rsplit("/", 1)[-1], "swollen": stop.is_set()}
for how in MODES:
    mine = [d for d in done if d["how"] == how]
    if lost := sum("no server" in d for d in mine): summary["no server came"] = summary.get("no server came", 0) + lost
    mine = [d for d in mine if "no server" not in d]
    if mine: summary[how] = {"rounds": len(mine), "work done": sum(d["work done"] for d in mine), "biggest server MB": max(d["top MB"] for d in mine), "servers left without any program": sum(d["server afterwards"] and not d["programs afterwards"] for d in mine)}
(OUT / "server-memory.json").write_text(json.dumps({"summary": summary, "rounds": done}, indent=1)); print(json.dumps(summary)); desk.close(); sys.exit(stop.is_set())
