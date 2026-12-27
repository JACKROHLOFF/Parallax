"""Mac apps under the Darling being tested: install as the Store does, launch, and prove what ran."""
import hashlib, json, os, re, struct, subprocess, sys, time
from pathlib import Path
import checks as c
from desktop import OUT, until
sys.path.insert(0, "/source/desktop-config/nixos/maclab-store")
DARLING = Path(os.environ.get("MACLAB_DARLING", "/nonexistent"))
PREFIX = OUT / "darling"
APPS = {
    "vlc": {"file": "/cache/ourdesktop-mac-tests/vlc-3.0.24-arm64.dmg", "bundle": "org.videolan.vlc", "machine": "arm64"},
    "vlc-intel": {"file": "/cache/ourdesktop-mac-tests/vlc-3.0.24-intel64.dmg", "bundle": "org.videolan.vlc", "machine": "x86_64"},
    "firefox": {"file": "/cache/firefox/Firefox-162.0.dmg", "bundle": "org.mozilla.firefox", "machine": "arm64"},
    "steam": {"file": "/cache/ourdesktop-mac-tests/steam.dmg", "bundle": "com.valvesoftware.steam", "machine": None},
}


def setup():
    home = OUT / "home"
    os.environ |= {f"XDG_{k}_HOME": str(home / k.lower()) for k in ("STATE", "DATA", "CONFIG", "CACHE")}
    os.environ |= {"DPREFIX": str(PREFIX), "MACLAB_STORE_RUNTIME_CONFIG": str(OUT / "runtime.json")}
    (OUT / "runtime.json").write_text(json.dumps({"tools": {"darling": str(DARLING / "bin/darling"), "desktop-desktop": "", "ourdesktop-darling": ""}}))
    from maclab_store import macapp
    return macapp


def guest(path):
    return "/Volumes/SystemRoot" + str(Path(path).resolve())


def shell(*command, timeout=60, **options):
    return subprocess.run([str(DARLING / "bin/darling"), "shell", *command], capture_output=True, text=True, errors="replace", timeout=timeout, cwd="/", **options)


def install(app, case):
    macapp, spec = setup(), APPS[app]
    case.facts["app file"] = {"name": Path(spec["file"]).name, "sha256": hashlib.file_digest(open(spec["file"], "rb"), "sha256").hexdigest()}
    try:
        records = macapp.install(Path(spec["file"]), agree=("licence", "installer"))
    except (RuntimeError, subprocess.SubprocessError) as e:
        raise c.Wrong(f"installing failed: {e}") from None
    rec = next((r for r in records if r["bundle_id"] == spec["bundle"]), None)
    if not rec:
        raise c.Wrong(f"found {[r['name'] for r in records]}")
    rec["startup"] = macapp.PREFIX + rec["bundle_id"]
    plist = macapp._plist(PREFIX / "Applications" / rec["bundle"])
    main = PREFIX / "Applications" / rec["bundle"] / "Contents/MacOS" / plist["CFBundleExecutable"]
    rec["main"], rec["guest main"] = str(main), f"/Applications/{rec['bundle']}/Contents/MacOS/{plist['CFBundleExecutable']}"
    case.facts["app"] = {"version": rec["version"], "slices": c.slices(main.read_bytes()[:512]), "architectures in the Store": rec["architectures"]}
    return rec


def by_hand(app, case):
    """Only when installing failed: copy the same app, unpacked on Linux, into place, to learn how far the rest gets."""
    macapp, spec = setup(), APPS[app]
    source = next(Path("/apps", {"vlc": "arm64", "vlc-intel": "x86_64"}.get(app, app)).glob("*/*.app"))
    target = PREFIX / "Applications" / source.name
    shell("/usr/bin/true")  # makes the prefix
    target.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["cp", "-r", "--reflink=auto", "--preserve=mode,timestamps,links", str(source), str(target)], check=True, capture_output=True)
    subprocess.run(["chmod", "-R", "u+w", str(target)], capture_output=True)
    plist = macapp._plist(target)
    run = target / "Contents/MacOS" / plist["CFBundleExecutable"]
    rec = {"bundle": source.name, "bundle_id": plist["CFBundleIdentifier"], "startup": macapp.PREFIX + plist["CFBundleIdentifier"],
           "main": str(run), "guest main": f"/Applications/{source.name}/Contents/MacOS/{run.name}"}
    case.facts["app"] = {"version": plist.get("CFBundleShortVersionString"), "slices": c.slices(run.read_bytes()[:512]), "put in place": "by hand"}
    return rec


def processes():
    """Every process in the sandbox: what it was started as, its page size, and what it has mapped that tells how it runs."""
    boot, out = time.clock_gettime(time.CLOCK_BOOTTIME) - time.monotonic(), []
    for p in Path("/proc").glob("[0-9]*"):
        try:
            argv = [a.decode(errors="replace") for a in (p / "cmdline").read_bytes().split(b"\0") if a]
            stat = (p / "stat").read_text().rsplit(")", 1)[1].split()
            maps = (p / "maps").read_text()
            aux = (p / "auxv").read_bytes()
        except OSError:
            continue
        values = dict(struct.iter_unpack("<QQ", aux[:len(aux) // 16 * 16]))
        files = sorted({line.split(None, 5)[5].strip() for line in maps.splitlines() if len(line.split(None, 5)) == 6 and "/" in line})
        out.append({"pid": int(p.name), "parent": int(stat[1]), "argv": argv, "exe": os.readlink(p / "exe") if os.access(p / "exe", os.R_OK) else "",
                    "started": int(stat[19]) / os.sysconf("SC_CLK_TCK") - boot, "page size": values.get(6), "files": files})
    return out


HINTS = re.compile(r"fex|box64|libLLVM|libvulkan|libGL|libEGL|_dri\.so|gallium|libdrm|render|muvm|krun|qemu", re.I)


def proof(rec, wanted, launched):
    """Which program ran: the slice, the machine it ran as, its age and its helpers. For checks.ran."""
    everything = processes()
    inside = f"/Applications/{rec['bundle']}/"
    mine = [p for p in everything if p["argv"] and any(a.startswith(inside) for a in p["argv"][:3])]
    main = next((p for p in mine if rec["guest main"] in p["argv"][:3]), None)
    if not main:
        raise c.Invalid(f"no process of {rec['bundle']} found; running: {sorted({(p['argv'] or ['?'])[0] for p in everything})[:12]}")
    translators = sorted({f for f in main["files"] if re.search(r"fex|box64|qemu", f, re.I)})
    vm = [p["argv"][0] for p in everything if p["argv"] and re.search(r"muvm|krun|qemu-system|crosvm", " ".join(p["argv"][:2]))]
    return {"executable": rec["guest main"], "loader": main["exe"], "slices": c.slices(Path(rec["main"]).read_bytes()[:512]),
            "machine": "x86_64" if translators else "arm64", "translator": translators or "none mapped", "virtual machine": vm or "no VM process; the app is an ordinary process of this kernel",
            "page size": main["page size"], "host page size": os.sysconf("SC_PAGESIZE"), "started": main["started"], "launched": launched, "pid": main["pid"],
            "helpers": sorted({(p["argv"][0].rsplit("/", 1)[-1], p["page size"]) for p in mine if p is not main}),
            "graphics and compiler libraries": sorted({f for f in main["files"] if HINTS.search(f)}), "wanted": wanted}


def put(app, case):
    return case.step("installs as the Store does", lambda: install(app, case)) or case.step("put in place by hand, to test the rest", lambda: by_hand(app, case))


def open_app(app, desk, case, args=(), log="app.log", rec=None):
    launched = time.monotonic()
    job = desk.start([str(DARLING / "bin/darling"), "shell", rec["guest main"], *args], log, cwd="/")
    case.facts["route"] = "direct"
    rec["launched"] = launched
    case.app = rec
    until("the app's process didn't start", lambda: any(rec["guest main"] in p["argv"][:3] for p in processes()), 60, 0.5)
    time.sleep(3)
    if job.poll() is not None:
        said = [l.strip() for l in (OUT / log).read_text(errors="replace").splitlines() if l.strip()]
        why = next((l for l in said if "Symbol not found" in l or "unrecognized selector" in l or "Library not loaded" in l), said[-1] if said else "")
        raise c.Wrong(f"it stopped by itself at the start (exit {job.returncode}): {why[:200]}")
    case.facts["what ran"] = c.ran(proof(rec, APPS[app]["machine"], launched), APPS[app]["machine"] or "arm64")
    return rec


def stop():
    """Only reaches the Darling of this run: its own prefix, in its own process space."""
    try:
        subprocess.run([str(DARLING / "bin/darling"), "shutdown"], capture_output=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired):
        pass
