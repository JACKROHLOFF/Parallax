"""apprun.py --root DARLING --out DIR [--apps a,b | --set dev|held] [--rounds 3] [--jobs 6] [--seconds 45]

Starts each app in a complete Darling, in containers without a network, through Parallax's own runner. One line per run in
DIR/runs.jsonl, with logs and pictures beside it. Runs that are there already aren't repeated, so a stopped batch goes on.
"""
import argparse, json, os, subprocess, sys, threading, queue, time
from pathlib import Path

CAMP = Path("/srv/camp"); IMG = "localhost/fresh-test"; PARALLAX = "/srv/lab/Parallax"

# Runs inside the container: one app, one run, with Parallax's runner.
INSIDE = r'''
import json,sys,os
sys.path.insert(0,"/parallax")
from pathlib import Path
from parallax import runner
app,name,secs,base=Path(sys.argv[1]),sys.argv[2],float(sys.argv[3]),sys.argv[4]
layer=runner.Layer.darling("/opt/darling/bin/darling",Path("/prefix/p"))
extra=[x for x in os.environ.get("APP_ENV","").split("\x1f") if x]
if extra:
    import shlex; layer=runner.Layer(layer.command.replace("{environment}"," ".join(map(shlex.quote,extra))+" {environment}"),layer.inside,layer.variables)
ex=Path(sys.argv[5]) if len(sys.argv)>5 else None
r=runner.run(app,"x",layer,seconds=secs,name=name,explorer=ex,functions=150,log_to=Path(base+".log"),picture_to=Path(base+".png"))
print("RESULT "+json.dumps(dict(app=r.app,facts=r.facts,causes=r.causes,trouble=r.trouble,complete=r.complete)))
'''

def sh(*a, t=None, **k):
    try:
        return subprocess.run(a, stdin=subprocess.DEVNULL, capture_output=True, text=True, errors="replace", timeout=t, **k)
    except subprocess.TimeoutExpired as e:
        return subprocess.CompletedProcess(a, 124, (e.stdout or b"").decode(errors="replace") if isinstance(e.stdout, bytes) else e.stdout or "", "timeout")

def main():
    p = argparse.ArgumentParser(); p.add_argument("--root", required=True); p.add_argument("--out", type=Path, required=True)
    p.add_argument("--apps"); p.add_argument("--set", default="dev"); p.add_argument("--rounds", type=int, default=3)
    p.add_argument("--jobs", type=int, default=6); p.add_argument("--seconds", type=float, default=45); p.add_argument("--explore", action="store_true"); p.add_argument("--env", action="append", default=[]); a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=True); out = a.out.resolve()
    apps = a.apps.split(",") if a.apps else json.load(open(CAMP / "split.json"))[a.set]
    runs = out / "runs.jsonl"; seen = {(r["app"], r["round"]) for r in map(json.loads, open(runs))} if runs.exists() else set()
    todo = queue.Queue()
    for n in range(1, a.rounds + 1):
        for t in apps:
            if (t, n) not in seen: todo.put((t, n))
    lock, tag = threading.Lock(), f"{os.getpid()}"
    (out / "inside.py").write_text(INSIDE)
    def worker(k):
        box = f"apprun-{tag}-{k}"
        def fresh():
            sh("sudo", "podman", "rm", "-f", "-t", "0", box)
            pfx = CAMP / "pfx" / box; sh("sudo", "rm", "-rf", "--one-file-system", str(pfx)); pfx.mkdir(parents=True); pfx.chmod(0o777)  # a real disk folder: Darling lays its state over the system there, instead of copying 2 GB
            sh("sudo", "podman", "run", "-d", "--name", box, "--privileged", "--network", "none", "--pids-limit", "-1", "--memory", "7g", "--ulimit", "nofile=65536:65536",
               "-v", f"{a.root}:/opt/darling:ro,suid", "-v", f"{CAMP}/farmlab/apps:/apps:ro", "-v", f"{PARALLAX}:/parallax:ro", "-v", f"{out}:/out", "-v", f"{pfx}:/prefix", "-v", f"{CAMP}/explore.dylib:/camp/explore.dylib:ro", IMG, "sleep", "infinity")
            sh("sudo", "podman", "exec", box, "bash", "-c", "useradd -m guest; chown guest /prefix; chmod 777 /out")
        while True:
            try: t, n = todo.get_nowait()
            except queue.Empty: break
            start = time.time(); fresh()  # a new prefix for every run: no run sees what the one before left
            app = next((CAMP / "farmlab/apps" / t / "app").glob("*.app")).name
            r = sh("sudo", "podman", "exec", "-u", "guest", "-e", "DPREFIX=/prefix/p", box, "bash", "-c", "timeout -s KILL 180 /opt/darling/bin/darling shell /usr/bin/true", t=200)
            if r.returncode:
                res = dict(app=t, facts={}, causes=[], trouble=f"darling doesn't start: {(r.stderr + r.stdout)[-200:]}", complete=False)
            else:
                r = sh("sudo", "podman", "exec", "-u", "guest", "-e", "LIBGL_ALWAYS_SOFTWARE=1", "-e", "APP_ENV="+"\x1f".join(a.env), box, "python3", "/out/inside.py", f"/apps/{t}/app/{app}", t, str(a.seconds), f"/out/{t}-{n}", *(["/camp/explore.dylib"] if a.explore else []), t=a.seconds + 150)
                line = next((x for x in r.stdout.splitlines() if x.startswith("RESULT ")), None)
                res = json.loads(line[7:]) if line else dict(app=t, facts={}, causes=[], trouble=f"runner: {(r.stderr + r.stdout)[-300:]}", complete=False)
            res |= {"round": n, "seconds": round(time.time() - start, 1)}
            with lock:
                with open(runs, "a") as f: f.write(json.dumps(res) + "\n")
        sh("sudo", "podman", "rm", "-f", "-t", "0", box); sh("sudo", "rm", "-rf", "--one-file-system", str(CAMP / "pfx" / box))
    some = [threading.Thread(target=worker, args=(k,)) for k in range(a.jobs)]
    [x.start() for x in some]; [x.join() for x in some]
    print("done", sum(1 for _ in open(runs)), "runs")

main()
