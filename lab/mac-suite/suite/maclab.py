#!/usr/bin/env python3
"""maclab: an independent check of our Linux desktop's Mac apps. Changes nothing on the system.

  maclab.py smoke   SOURCE BUILD     the important steps of every case, about ten minutes
  maclab.py deep    SOURCE BUILD     also scrolling, hiding, scale changes, 60 s waits and the slow Steam start
  maclab.py compare RUN-A RUN-B      what got better, worse, or can't be compared
  maclab.py rerun   SHA              fetch that commit into its own checkout, build it, smoke it, compare with the baseline

SOURCE is a checkout of parallax. BUILD is a folder made by build.sh, or a Darling package path. --only a,b runs some cases.
States: PASS, FAIL (good evidence, wrong result), INVALID (evidence can't be trusted), BLOCKED, NOT RUN.
"""
import argparse, datetime, fcntl, getpass, hashlib, json, os, shutil, signal, subprocess, sys, threading, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
LAB = HERE.parent
REPO = LAB / "src/checkpoint"
FLOOR = 3 * 1024 * 1024  # stop when less memory than this is free, in kB
# id: (command in the sandbox, internet, seconds allowed, needs Darling)
CASES = {
    "selftest": (["python3", "-B", "/suite/selftest.py"], "no", 60, False),
    "firefox-native": (["python3", "-B", "/suite/firefox.py", "native", "MODE"], "no", 150, False),
    "probes": (["python3", "-B", "/suite/probes.py"], "no", 240, True),
    "vlc": (["python3", "-B", "/suite/vlc.py", "vlc", "MODE"], "no", 420, True),
    "vlc-intel": (["python3", "-B", "/suite/vlc.py", "vlc-intel", "MODE"], "no", 600, True),
    "firefox-darling": (["python3", "-B", "/suite/firefox.py", "darling", "MODE"], "no", 420, True),
    "regress-arm64": (["python3", "-B", "/suite/regress.py", "arm64"], "no", 300, True),
    "regress-x86_64": (["python3", "-B", "/suite/regress.py", "x86_64"], "no", 600, True),
    "lab-vlc": (["python3", "-B", "/suite/lab.py", "vlc"], "no", 420, True),
    "lab-vlc-intel": (["python3", "-B", "/suite/lab.py", "vlc-intel"], "no", 600, True),
    "lab-firefox": (["python3", "-B", "/suite/lab.py", "firefox"], "no", 420, True),
    "lab-sublime": (["python3", "-B", "/suite/lab.py", "sublime"], "no", 300, True),
    "cycles": (["python3", "-B", "/suite/cycles.py", "vlc", "20"], "no", 600, True),
    "server-ends": (["python3", "-B", "/suite/channel_ends.py", "kill,exit", "12", "1"], "no", 120, True),
    "lab-steam": (["python3", "-B", "/suite/lab.py", "steam"], "yes", 900, True),
}
SMOKE = [k for k in CASES if k not in ("lab-steam", "cycles", "lab-sublime", "lab-firefox")]
ORDER = {"PASS": 0, "NOT RUN": 1, "BLOCKED": 2, "INVALID": 3, "FAIL": 4}


def out(*command, **options):
    try:
        return subprocess.run(command, capture_output=True, text=True, timeout=30, **options).stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        return ""


def memory():
    return int(next(l for l in open("/proc/meminfo") if l.startswith("MemAvailable")).split()[1])


def machine():
    battery = {k: Path(f"/sys/class/power_supply/{d}/{k}").read_text().strip() for d in ("macsmc-battery",) for k in ("status", "capacity")
               if Path(f"/sys/class/power_supply/{d}/{k}").exists()}
    return {"processor": next((l.split(":")[1].strip() for l in out("lscpu").splitlines() if l.startswith("Model name")), "?"), "kernel": out("uname", "-r"),
            "machine": os.uname().machine, "page size": os.sysconf("SC_PAGESIZE"), "free memory GB": round(memory() / 2**20, 1), "load": os.getloadavg(),
            "battery": battery, "nix": out("nix", "--version"), "screen": out("sh", "-c", "hyprctl monitors -j | jq -c '.[]|{width,height,refreshRate,scale}'"),
            "session": os.environ.get("XDG_CURRENT_DESKTOP", "?"), "absent tools": [t for t in ("muvm", "gamescope", "powertop", "perf") if not shutil.which(t)]}


def suite_hash():
    h = hashlib.sha256()
    for f in sorted(HERE.rglob("*")):
        if f.is_file() and "__pycache__" not in f.parts:
            h.update(f.name.encode() + f.read_bytes())
    return h.hexdigest()[:16]


def clean(folder):
    """Remove this run's own Darling folder and homes; keep evidence. Hide the owner's name and home path in the logs."""
    for name in ("darling", "darling.workdir", "home", "tmp", "runtime", "darling-state", *(p.name for p in folder.glob("mac-[0-9]*"))):
        for place, folders, _ in os.walk(folder / name):
            for d in folders:
                if not os.path.islink(p := os.path.join(place, d)):
                    os.chmod(p, 0o700)
        shutil.rmtree(folder / name, ignore_errors=True)
    for f in folder.glob("*"):
        if f.suffix in (".log", ".json", ".txt") and f.is_file():
            text = f.read_text(errors="replace")
            f.write_text(text.replace(str(Path.home()), "~").replace(getpass.getuser(), "owner"))


def wait_for_place():
    """One of the six places for sandboxes (slot.sh says why there are only six). It is free again when the file is closed."""
    places = Path(os.environ.get("XDG_RUNTIME_DIR") or f"/run/user/{os.getuid()}") / "maclab-slots"
    places.mkdir(exist_ok=True)
    while True:
        for i in "123456":
            f = open(places / i, "w")
            try:
                fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
                return f, i
            except BlockingIOError:
                f.close()
        time.sleep(0.3)


def run_case(name, mode, source, darling, lab, folder):
    command, net, limit, needs = CASES[name]
    here = folder / name
    here.mkdir(parents=True)
    result = {"id": name, "command": " ".join(command).replace("MODE", mode)}
    if name.startswith("regress") and not (source / "lab/tests/run.py").exists():
        return {**result, "state": "NOT RUN", "why": "this commit doesn't have these tests"}
    if name.startswith("lab-") and name[4:] not in {a["id"] for a in json.loads((source / "desktop-config/nixos/darling/lab/apps.json").read_text())["apps"]}:
        return {**result, "state": "NOT RUN", "why": "this commit's lab doesn't have this app"}
    if needs and not darling:
        return {**result, "state": "BLOCKED", "why": "there is no Darling package to test"}
    if memory() < FLOOR * 1.5:
        return {**result, "state": "BLOCKED", "why": f"only {memory() / 2**20:.1f} GB of memory is free"}
    script = (lab / "bin/ourdesktop-darling-lab").read_text() if lab else ""
    tool = next((p + "/lab-input" for p in script.replace('"', ":").split(":") if "ourdesktop-lab-input" in p), "")
    env = {**os.environ, "MACLAB_DARLING": str(darling or ""), "MACLAB_LAB": str(lab or ""), "MACLAB_INPUT": tool,
           "MACLAB_FIREFOX": os.path.realpath(LAB / "tools-firefox") + "/bin/firefox",
           "MACLAB_PREFS": os.environ.get("MACLAB_PREFS", ""), "MACLAB_DEVTOOLS": os.path.realpath(LAB / "devtools"), "MACLAB_DARLING_SRC": "/darling-src",
           "MACLAB_TESTS": os.environ.get("MACLAB_TESTS", ""),
           "MACLAB_PASS": "MACLAB_TESTS MACLAB_DEVTOOLS MACLAB_DARLING_SRC MACLAB_PREFS MACLAB_DARLING MACLAB_LAB MACLAB_INPUT MACLAB_FIREFOX"}
    place, env["MACLAB_SLOT"] = wait_for_place()  # kept until this returns
    begin, low, stopped = time.monotonic(), memory(), None
    box = [str(HERE / "sandbox.sh"), str(here), str(source), net]
    apart = subprocess.run([*box, "python3", "-B", "/suite/separate.py"], env=env, capture_output=True, text=True, timeout=30)
    (here / "separate.log").write_text(apart.stdout + apart.stderr)
    if apart.returncode:
        return {**result, "state": "BLOCKED", "why": "the sandbox isn't apart from the desktop"}
    with (here / "output.log").open("w") as log:
        job = subprocess.Popen([*box, *[mode if a == "MODE" else a for a in command]], env=env, stdout=log, stderr=log, stdin=subprocess.DEVNULL)
        while job.poll() is None:
            low = min(low, memory())
            if low < FLOOR:
                stopped = ("BLOCKED", "stopped: memory ran low")
            elif time.monotonic() - begin > limit:
                stopped = ("INVALID", f"stopped after {limit} s")
            if stopped:
                job.kill(); job.wait(); break  # the sandbox's own processes end with it
            time.sleep(0.5)
    files = sorted(here.glob("case-*.json"))
    result |= {"exit": job.returncode, "seconds": round(time.monotonic() - begin, 1), "lowest free memory GB": round(low / 2**20, 1)}
    steps = []
    if name == "selftest" and (here / "selftest.json").exists():
        data = json.loads((here / "selftest.json").read_text())
        steps = [{"step": x["case"], "state": "PASS" if x["ok"] else "FAIL", "why": x["why"] if not x["ok"] else ""} for x in data["cases"]]
        result["original false successes"] = data["original false successes"]
    elif files:
        data = json.loads(files[0].read_text())
        steps, result["facts"], result["last good step"] = data["steps"], data["facts"], data["last good step"]
    states = [s["state"] for s in steps]
    state = max(states, key=ORDER.get) if states else "INVALID"
    if state == "PASS" and job.returncode:
        state = "INVALID"
        result["why"] = f"every step passed but the case exited {job.returncode}"
    if not states:
        result["why"] = "it left no evidence: " + (here / "output.log").read_text(errors="replace").strip()[-200:]
    if stopped:
        state, result["why"] = stopped[0] if state != "FAIL" else "FAIL", stopped[1]
    clean(here)
    place.close()
    return {**result, "state": state, "steps": steps}


def report(run):
    lines = [f"# Mac app tests: {run['source']['commit'][:8]} ({run['mode']})", "", f"Overall: **{run['overall']}**", "",
             f"- Darling package: `{run['package']['path']}`", f"- Built: {run['package']['condition']}" + (f", with changed parts laid over it: {', '.join(Path(p).name for p in run['package']['changed parts'])}" if run["package"].get("changed parts") else ""), f"- Test suite: {run['suite']}",
             f"- Free memory at the start: {run['machine']['free memory GB']} GB", "", "| Case | State | Steps passed | First problem |", "|---|---|---|---|"]
    for c in run["cases"]:
        bad = next((s for s in c.get("steps", []) if s["state"] not in ("PASS",)), None)
        good = sum(s["state"] == "PASS" for s in c.get("steps", []))
        lines.append(f"| {c['id']} | {c['state']} | {good} of {len(c.get('steps', []))} | {(bad['step'] + ': ' + bad['why']) if bad else c.get('why', '')} |".replace("\n", " "))
    return "\n".join(lines) + "\n"


def run(mode, source, build, only=None, part=None):
    source, build = Path(source).resolve(), Path(build).resolve() if build != "none" else None
    darling = lab = None
    condition, commit = "unknown", out("git", "-C", str(source), "rev-parse", "HEAD")
    if build and (build / "darling").exists():
        darling, lab = (build / "darling").resolve(), (build / "lab").resolve()
        condition = (build / "condition").read_text().strip()
        if (build / "revision").read_text().strip() != commit:
            sys.exit("INVALID: this build is of another commit than SOURCE")
    elif build and (build / "bin/darling").exists():
        darling = build
    if build and (build / "lab").exists():
        lab = (build / "lab").resolve()
    wanted = only.split(",") if only else (SMOKE if mode == "smoke" else list(CASES))
    if unknown := [w for w in wanted if w not in CASES]:
        sys.exit(f"INVALID: unknown case {', '.join(unknown)}. Known: {', '.join(CASES)}")
    folder = LAB / "runs" / f"{datetime.datetime.now():%Y%m%d-%H%M%S}-{commit[:8]}-{mode}"
    folder.mkdir(parents=True)
    info = json.loads((darling / "ourdesktop.json").read_text()) if darling and (darling / "ourdesktop.json").exists() else {}
    data = {"mode": mode, "began": f"{datetime.datetime.now():%Y-%m-%d %H:%M:%S}", "requested": wanted, "suite": suite_hash(), "machine": machine(),
            "source": {"commit": commit, "changed files": out("git", "-C", str(source), "status", "--porcelain").splitlines()},
            "package": {"path": str(darling or "none"), "condition": condition, "lab": str(lab or "none"), "about": info,
                        "changed parts": {str(f.relative_to(parts)): hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(parts.rglob("*")) if f.is_file()} if (parts := Path(os.environ["MACLAB_PARTS"]) if os.environ.get("MACLAB_PARTS") else None) else {},
                        "patches": dict(reversed(l.split()) for l in (build / "patches.sha256").read_text().splitlines()) if build and (build / "patches.sha256").exists() else {}},
            "fixtures": json.loads((LAB / "fixtures/film.json").read_text()), "command": " ".join(sys.argv), "cases": []}
    for name in wanted:
        print(f"{name} ...", flush=True)
        try:
            got = run_case(name, part if part and name.startswith(("firefox", "vlc")) else mode, source, darling, lab, folder)
        except Exception as e:  # noqa: BLE001 - one case must not hide the others
            got = {"id": name, "state": "INVALID", "why": f"{type(e).__name__}: {e}"}
        data["cases"].append(got)
        print(f"  {got['state']}  {got.get('why', '')}", flush=True)
        states = [c["state"] for c in data["cases"]] + ["NOT RUN"] * (len(wanted) - len(data["cases"]))
        data["overall"] = max(states, key=ORDER.get)
        (folder / "run.json").write_text(json.dumps(data, indent=1))
        (folder / "SUMMARY.md").write_text(report(data))
    print(f"\n{data['overall']}: {folder / 'SUMMARY.md'}")
    return folder, data["overall"] == "PASS"


def load(folder):
    return json.loads((Path(folder) / "run.json").read_text())


def compare(one, two):
    a, b = load(one), load(two)
    warnings = [f"different {k}" for k in ("suite", "fixtures", "mode") if a[k] != b[k]]
    warnings += [f"different {k}" for k in ("kernel", "page size", "screen") if a["machine"][k] != b["machine"][k]]
    if a["package"]["condition"] != b["package"]["condition"]:
        warnings.append(f"built differently: {a['package']['condition']} / {b['package']['condition']}")
    print(f"A {a['source']['commit'][:8]} {a['overall']}   B {b['source']['commit'][:8]} {b['overall']}")
    pa, pb = a["package"]["patches"], b["package"]["patches"]
    print("patches: added", sorted(set(pb) - set(pa)) or "none", "| removed", sorted(set(pa) - set(pb)) or "none", "| changed", sorted(k for k in pa.keys() & pb.keys() if pa[k] != pb[k]) or "none")
    for w in warnings:
        print(f"NOT A FAIR COMPARISON: {w}")
    steps = lambda r: {(c["id"], s["step"]): s for c in r["cases"] for s in c.get("steps", [])} | {(c["id"], "case"): c for c in r["cases"]}  # noqa: E731
    sa, sb = steps(a), steps(b)
    worse = [k for k in sa if sa[k]["state"] == "PASS" and sb.get(k, {"state": "NOT RUN"})["state"] != "PASS" and k[1] != "case"]
    better = [k for k in sb if sb[k]["state"] == "PASS" and sa.get(k, {"state": "NOT RUN"})["state"] != "PASS" and k[1] != "case"]
    for title, keys in (("REGRESSION", worse), ("better", better)):
        for k in keys:
            print(f"{title}: {k[0]}: {k[1]}: {sa.get(k, {}).get('state', 'NOT RUN')} -> {sb.get(k, {}).get('state', 'NOT RUN')} {sb.get(k, {}).get('why', '')}")
    both = [k for k in sa if k in sb and k[1] != "case" and sa[k]["state"] == sb[k]["state"] != "PASS"]
    for k in both:
        print(f"same: {k[0]}: {k[1]}: {sa[k]['state']}")
    print(f"{len(worse)} worse, {len(better)} better, {len(both)} still not passing. One run each: repeat before trusting a difference.")
    return not worse and not warnings


def rerun(sha):
    git = lambda *a: subprocess.run(["git", "-C", str(REPO), *a], check=True, env={**os.environ, "GIT_TERMINAL_PROMPT": "0"})  # noqa: E731
    git("fetch", "-q", "origin", "claude/brave-ride-wl0gav")
    full = out("git", "-C", str(REPO), "rev-parse", "--verify", f"{sha}^{{commit}}")
    if not full:
        sys.exit(f"INVALID: commit {sha} isn't on the branch")
    place, build = LAB / "src" / full[:8], LAB / "builds" / full[:8]
    if not place.exists():
        git("worktree", "add", "-q", "--detach", str(place), full)
    if not (build / "condition").exists() and subprocess.run([str(HERE / "build.sh"), str(place), str(build)]).returncode:
        sys.exit("The build failed or was stopped; nothing was tested.")
    folder, ok = run("smoke", place, build)
    baseline = LAB / "baseline"
    if baseline.exists():
        print("\nAgainst the baseline:")
        compare(baseline, folder)
    return ok


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("what", choices=("smoke", "deep", "compare", "rerun")); p.add_argument("args", nargs="+"); p.add_argument("--only"); p.add_argument("--part", help="only a part of the Firefox cases: canvas, film, h264 or vp9; or quick for the VLC cases")
    a = p.parse_args()
    good = {"smoke": lambda: run("smoke", *a.args, only=a.only, part=a.part)[1], "deep": lambda: run("deep", *a.args, only=a.only, part=a.part)[1],
            "compare": lambda: compare(*a.args), "rerun": lambda: rerun(*a.args)}[a.what]()
    sys.exit(0 if good else 1)
