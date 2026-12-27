#!/usr/bin/env python3
"""reference.py: what do the farm's apps do on a genuine macOS? On a Mac with the lab's two machines (mac-host/lab and mac-host/mac).

    reference.py run TAG [TOKEN...]     each app in a macOS clone that is thrown away after it, without a network: opened, used by the same tester with the same steps as in Darling (mac-suite/suite/farm_use.py),
                                        then opened twice more with the border recorder in it (seam/). Results: LAB_MAC/reference/TAG/TOKEN.json, .png, .seam.txt; what is there isn't done again. MACHINES=2: two at a time (while LAB_MAC/share/pause exists, one);
                                        RUNS='' leaves the recorder's runs out
    reference.py pack TAG               the results without pictures and addresses, small enough for the repository: farm/reference/TAG.tar.xz. farm.py compares every run in Darling with them: no Mac needed for that
"""
import concurrent.futures, io, json, os, queue, re, shlex, subprocess, sys, tarfile, time
from pathlib import Path
HERE = Path(__file__).resolve().parent; HOST = HERE.parent / "mac-host"; L = Path(os.environ.get("LAB_MAC", Path.home() / "Aurora/darling-lab"))
D = "/srv/lab/src/work/lab"
# FARM_LIST=FILE, as the lab's machine names it (what lies in LAB_MAC/share is /share in there): these versions, not today's
PINNED = f"FARM_LIST={shlex.quote(os.environ['FARM_LIST'])} " if os.environ.get("FARM_LIST") else ""


def mac(name, *a, **k): return subprocess.run([str(HOST / "mac"), *a], env={**os.environ, "NAME": name}, capture_output=True, **k)


def prepare():
    """The tester as it is now, built for macOS, into LAB_MAC/mac-share/suite, from where each machine gets it"""
    suite, to = HERE.parent / "mac-suite/suite", L / "mac-share/suite"; (to / "on-mac").mkdir(parents=True, exist_ok=True)
    for f in ("farm_use.py", "read.py"): (to / f).write_bytes((suite / f).read_bytes())
    for f in ("desktop.py", "mac.py", "mac_look.py", "read.py"): (to / "on-mac" / f).write_bytes((suite / "on-mac" / f).read_bytes())
    o = ["xcrun", "clang", "-mmacosx-version-min=11.0", "-O1", "-Wno-deprecated-declarations", "-Wno-unused-function", "-Wno-undeclared-selector", "-w"]
    subprocess.run([*o, "-arch", "arm64", "-arch", "x86_64", "-fno-objc-arc", "-dynamiclib", "-framework", "AppKit", "-o", str(to / "on-mac/witness.dylib"), str(suite / "witness.m")], check=True)
    subprocess.run([*o, "-arch", "arm64", "-arch", "x86_64", "-fno-objc-arc", "-dynamiclib", "-framework", "Foundation", "-o", str(to / "on-mac/seam.dylib"), str(HERE.parent / "seam/seam.m"), str(HERE.parent / "seam/seam_asm.S")], check=True)
    if not (to / "on-mac/hand").exists() or (to / "on-mac/hand").stat().st_mtime < (suite / "on-mac/hand.m").stat().st_mtime:
        subprocess.run([*o[:2], "-mmacosx-version-min=15.0", *o[3:], "-fobjc-arc", "-framework", "AppKit", "-framework", "ScreenCaptureKit", "-framework", "Vision", "-o", str(to / "on-mac/hand"), str(suite / "on-mac/hand.m")], check=True)


def one(machine, token, to):
    begin = time.monotonic(); said = ""
    with (L / f"mac-share/{machine}.tar").open("wb") as f: got = subprocess.run([str(HOST / "lab"), "sh", f"{PINNED}bash {D}/farm/unpack.sh {token}"], stdout=f, stderr=subprocess.PIPE)
    if got.returncode: (to / f"{token}.json").write_text(json.dumps({"app": token, "trouble": "not unpacked: " + got.stderr.decode(errors="replace").strip().splitlines()[-1][:200]})); return "not unpacked"
    mac(machine, "down", machine)
    if (up := mac(machine, "up", machine, timeout=200)).returncode: return "the machine didn't come up: " + (up.stdout + up.stderr).decode()[-200:]
    mac(machine, "put", "-C", str(L / "mac-share"), "suite", "/private/tmp/lab", timeout=120)
    mac(machine, "sh", "test -x /usr/local/lab/python/bin/python3 || exit 1; launchctl bootout gui/$(id -u)/com.apple.notificationcenterui; killall NotificationCenter")  # no banner over the app's window
    mac(machine, "sh", "mkdir -p /private/tmp/apps && tar xf - -C /private/tmp/apps", str(L / f"mac-share/{machine}.tar"), timeout=300)
    try:
        for seam in os.environ.get("RUNS", "|SEAM=1 ").split("|"):
            if seam: mac(machine, "sh", "mkdir -p /private/tmp/apps && tar xf - -C /private/tmp/apps", str(L / f"mac-share/{machine}.tar"), timeout=300)
            r = mac(machine, "sh", f"cd /private/tmp/lab/suite/on-mac && {seam}RUN_FOLDER=/private/tmp/run /usr/local/lab/python/bin/python3 mac_look.py {token}", timeout=600); said += r.stdout.decode(errors="replace")[-3000:]
    except subprocess.TimeoutExpired: said += "\nno end in time"
    try:
        r = mac(machine, "sh", "cd /private/tmp/run/results && tar cf - .", timeout=60)
        with tarfile.open(fileobj=io.BytesIO(r.stdout)) as t: t.extractall(to, filter="data")
    except (tarfile.TarError, subprocess.TimeoutExpired) as e: said += f"\nno results: {e}"
    (to / f"{token}.out").write_text(said); (L / f"mac-share/{machine}.tar").unlink(missing_ok=True)
    return f"{time.monotonic() - begin:.0f} s"


def run(tag, tokens):
    to = L / "reference" / tag; to.mkdir(parents=True, exist_ok=True); prepare()
    todo = [t for t in tokens if not (to / f"{t}.json").exists()]; machines = queue.Queue(); n = int(os.environ.get("MACHINES", "1"))
    for i in range(n): machines.put(f"ref{i + 1}")
    def work(token):
        m = machines.get()
        while m != "ref1" and (L / "share/pause").exists():  # the second place is wanted for something else (macOS allows two machines at a time)
            if (L / f"macos/{m}/pid").exists(): mac(m, "down", m)
            time.sleep(2)
        try: return one(m, token, to)
        except Exception as e: return f"{type(e).__name__}: {e}"[:300]
        finally: machines.put(m)
    with concurrent.futures.ThreadPoolExecutor(n) as pool:
        jobs = {pool.submit(work, t): t for t in todo}
        for i, j in enumerate(concurrent.futures.as_completed(jobs), 1): print(f"{i}/{len(todo)} {jobs[j]}: {j.result()}", flush=True)
    while not machines.empty(): mac(m := machines.get(), "down", m)


def pack(tag):
    at, out = L / "reference" / tag, HERE / "reference" / f"{tag}.tar.xz"; out.parent.mkdir(exist_ok=True)
    clean = lambda s: re.sub(r"0x[0-9a-f]{5,}", "0x", re.sub(r"\d{4}-\d\d-\d\d \d\d:\d\d:\d\d\.\d+[^ ]* ", "", s))
    with tarfile.open(out, "w:xz", preset=9) as t:
        for p in sorted(at.glob("*.json")):
            data = p.read_bytes()
            if not p.name.endswith(".seam.json"): seen = json.loads(data); seen["log"] = clean(seen.get("log", ""))[:20000]; data = re.sub(r"[\w.+-]+@[\w-]+(\.[\w-]+)+", "ADDRESS", json.dumps(seen, separators=(",", ":"))).encode()
            i = tarfile.TarInfo(p.name); i.size = len(data); t.addfile(i, io.BytesIO(data))
    print(out, out.stat().st_size // 1024, "KB")


if __name__ == "__main__":
    if sys.argv[1:2] == ["run"]: run(sys.argv[2], sys.argv[3:] or (L / "share/tokens90").read_text().split())
    elif sys.argv[1:2] == ["pack"]: pack(sys.argv[2])
    else: print(__doc__)
