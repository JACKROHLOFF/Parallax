#!/usr/bin/env python3
"""launch.py: runs a Mac app whose engine also exists for Linux on that engine. The app's folder is only read; everything made here lies in
~/.local/share/mac-app-engines (or $MAC_APP_ENGINES):  engines/ELECTRON-VERSION/  apps/ID/{record.json, overlay/}  data/ID/ (what the app saves)

    launch.py add APP.app            judge it (engine_swap.py), check its code against its own Info.plist, fetch the Linux builds of its native modules
    launch.py engine VERSION [DIST]  make the engine: from an unpacked Electron for Linux (DIST), or from Electron's release, checked against its SHASUMS256
    launch.py which APP.app|ID       "engine" or "darling": what an opener should use
    launch.py run ID [FILE|URL...]   start it
    launch.py plan ID [...]          the same, but only print what would be started
    launch.py bring-data ID          copy what the app saved in Darling (sign-ins don't come along: each engine locks them with its own key)
    launch.py forget ID              back to Darling; what the app saved stays

Darling stays the default: an app is only ever started here after "add" said that it moves, and any change of the app makes it be judged again."""
import argparse, hashlib, json, os, platform, re, shutil, sys, tempfile, urllib.request, zipfile
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import bundle, engine_swap, natives, trees

HOME = Path(os.environ.get("MAC_APP_ENGINES") or Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share") / "mac-app-engines")
ARCH = {"aarch64": "arm64", "arm64": "arm64", "x86_64": "x64"}[platform.machine()]
RELEASES = os.environ.get("ELECTRON_RELEASES", "https://github.com/electron/electron/releases/download")
NAME = "mac-app-engine"  # not "electron": Electron takes a program of that name for a developer's and says so to the app


def say(*a):
    print(*a, file=sys.stderr)


def record_of(name):
    if name.endswith(".app") or "/" in name:
        plist = bundle.plist(trees.Folder(name), "Contents/Info.plist") if Path(name, "Contents/Info.plist").exists() else {}
        name = plist.get("CFBundleIdentifier") or name
    file = HOME / "apps" / name / "record.json"
    return json.loads(file.read_text()) if re.fullmatch(r"[\w.-]+", name) and file.exists() else None


def stamp(app):
    """What changes when the app is replaced or its code touched: size and time of the files that hold code, and the hash of the archive's list."""
    root, out = Path(app) / "Contents", []
    for p in [root / "Info.plist", root / "Resources/app.asar", root / "Resources/app/package.json", root / "Frameworks/Electron Framework.framework/Versions/A/Electron Framework"]:
        if p.exists():
            s = p.stat()
            out.append([str(p.relative_to(app)), s.st_size, s.st_mtime_ns])
    return out


def add(app, offline=False):
    app = Path(app).resolve()
    tree = trees.Folder(app)
    found = engine_swap.judge(tree, ARCH, os.sysconf("SC_PAGE_SIZE"), offline)
    if found["verdict"] == "stays" or found["engine"] != "electron":
        sys.exit(f"{found.get('app') or app.name} stays with Darling: {'; '.join(found['why']) or 'only Electron apps are started here so far'}")
    if not re.fullmatch(r"[\w.-]+", found["id"] or ""):
        sys.exit("its identifier isn't one")
    res = app / "Contents/Resources"
    if found["code"] == "app.asar" and found["asar_hash"] == "agrees" and (bad := bundle.Asar(tree, "Contents/Resources/app.asar").broken()):
        sys.exit(f"{app.name} stays with Darling: {len(bad)} of its files aren't what the app itself says they are ({bad[0]})")
    place, work = HOME / "apps" / found["id"], found["work"]
    place.mkdir(parents=True, exist_ok=True)
    overlay, files = place / "overlay", {}
    shutil.rmtree(overlay, ignore_errors=True)
    for name, m in work["modules"].items():
        got = []
        if not offline:
            os.environ["ELECTRON"] = found["engine_version"]
            got = natives.fetch(name, m["version"], overlay, ARCH)
            say("fetched", ", ".join(got))
        for file in m.get("files", []):  # a module that a bundler took apart: its library alone takes the place of the Mac one
            hits = [p for g in dict.fromkeys([name, *got]) for p in (overlay / "node_modules" / g).rglob("*.node") if natives.processor(p.read_bytes()[:20]) == ARCH and "musl" not in str(p)]
            if len(hits) == 1:
                files[file] = str(hits[0])
    record = {"id": found["id"], "name": found["name"], "version": found["version"], "window": "mac." + found["id"], "app": str(app), "resources": str(res), "code": str(res / found["code"].rstrip("/")),
              "engine": found["engine_version"], "source": work.get("engine", "electron"), "data": str(HOME / "data" / found["id"]), "overlay": str(overlay), "files": files, "programs": work["programs"],
              "darling": shutil.which("darling") or "darling", "programPath": True, "windowsNeedSystem": bool(work["modules"] or work["build"]), "flags": work["flags"],
              "verdict": found["verdict"], "loss": found["loss"], "to_build": work["build"], "through_darling": work["darling"], "stamp": stamp(app)}
    (place / "record.json").write_text(json.dumps(record, indent=1))
    say(engine_swap.line(found))
    return record


def engine(version, dist=None):
    """engines/VERSION: Electron for Linux with our first program in it. The app's own files never go there, so all apps of one version share it."""
    to = HOME / "engines" / version
    work = Path(tempfile.mkdtemp(dir=to.parent if to.parent.exists() else (to.parent.mkdir(parents=True), to.parent)[1]))
    try:
        if dist is None:
            file, base = f"electron-v{version}-linux-{ARCH}.zip", f"{RELEASES}/v{version}/"
            with urllib.request.urlopen(base + "SHASUMS256.txt") as r:
                sums = dict(reversed(line.split(" *", 1)) for line in r.read().decode().splitlines() if " *" in line)
            with urllib.request.urlopen(base + file) as r, open(work / "zip", "wb") as f:
                shutil.copyfileobj(r, f)
            with open(work / "zip", "rb") as f:
                if hashlib.file_digest(f, "sha256").hexdigest() != sums.get(file):
                    sys.exit(f"{file} is not what Electron's release says it is; nothing was installed")
            dist = work / "dist"
            with zipfile.ZipFile(work / "zip") as z:
                for i in z.infolist():
                    p = Path(z.extract(i, dist))
                    if p.is_file():
                        p.chmod(i.external_attr >> 16 & 0o755 or 0o644)
            (work / "zip").unlink()
        new = work / "engine"
        shutil.copytree(dist, new, symlinks=True)
        (new / "electron").rename(new / NAME)
        shim = new / "resources/app"
        shutil.copytree(HERE / "shim", shim)
        shutil.copy(HERE / "tables/mac-api.json", shim)
        pack = json.loads((shim / "package.json").read_text())
        pack["main"] = "boot.mjs" if int(version.split(".")[0]) >= 28 else "boot.js"
        (shim / "package.json").write_text(json.dumps(pack))
        shutil.rmtree(to, ignore_errors=True)
        new.rename(to)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    return to


def plan(record, args):
    """(command, environment) or None if the app has changed or the engine is missing."""
    program = HOME / "engines" / record["engine"] / NAME
    flags = [f"--class={record['window']}", *record["flags"]]
    if os.environ.get("WAYLAND_DISPLAY"):
        flags += ["--ozone-platform-hint=auto", "--enable-wayland-ime"]
    env = {"MAC_APP_RECORD": str(HOME / "apps" / record["id"] / "record.json"), "CHROME_DESKTOP": record["window"] + ".desktop"}
    return [str(program), *flags, *args], env


def run(record, args, only_print=False):
    if not Path(record["app"]).exists():
        sys.exit(f"{record['name']} isn't there any more: {record['app']}")
    if stamp(record["app"]) != record["stamp"]:
        say(f"{record['name']} has changed, so it is looked at again")
        record = add(record["app"])
    command, env = plan(record, args)
    if only_print:
        print(json.dumps({"command": command, "env": env}, indent=1))
        return
    if not Path(command[0]).exists():
        sys.exit(f"The engine is missing: launch.py engine {record['engine']}")
    Path(record["data"]).mkdir(parents=True, exist_ok=True)
    clean = {k: v for k, v in os.environ.items() if not k.startswith(("ELECTRON_", "NODE_"))}
    os.execve(command[0], command, {**clean, **env})


def bring_data(record):
    name = json.loads((Path(record["code"]) / "package.json").read_text()) if Path(record["code"]).is_dir() else json.loads(bundle.Asar(trees.Folder(record["app"]), "Contents/Resources/app.asar").read("package.json"))
    name = name.get("productName") or name.get("name")
    darling = Path(os.environ.get("DPREFIX") or Path.home() / ".darling")
    here = [p for p in darling.glob("Users/*/Library/Application Support") if (p / name).is_dir()]
    if len(here) != 1:
        sys.exit(f"{name} has saved nothing in Darling" if not here else "more than one person's data is in Darling")
    to = Path(record["data"]) / name
    if to.exists() and any(to.iterdir()):
        sys.exit(f"{name} already has data here; nothing was copied")
    shutil.copytree(here[0] / name, to, symlinks=True, dirs_exist_ok=True, ignore=shutil.ignore_patterns("Singleton*", "GPUCache", "Code Cache", "DawnCache", "*.lock"))
    say(f"copied to {to}")


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__.split("\n")[0], usage=__doc__)
    a.add_argument("what", choices=("add", "engine", "which", "run", "plan", "bring-data", "forget"))
    a.add_argument("app")
    a.add_argument("rest", nargs=argparse.REMAINDER)
    o = a.parse_args()
    if o.what == "add":
        print(add(o.app, "--offline" in o.rest)["id"])
    elif o.what == "engine":
        print(engine(o.app, o.rest[0] if o.rest else None))
    else:
        r = record_of(o.app)
        if o.what == "which":
            print("engine" if r and Path(r["app"]).exists() and stamp(r["app"]) == r["stamp"] and (HOME / "engines" / r["engine"] / NAME).exists() else "darling")
        elif not r:
            sys.exit("not added: it stays with Darling")
        elif o.what == "forget":
            shutil.rmtree(HOME / "apps" / r["id"])
        elif o.what == "bring-data":
            bring_data(r)
        else:
            run(r, o.rest, o.what == "plan")
