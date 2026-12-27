"""engine_swap.py APP [--json] [--arch arm64|x64] [--page 16384|4096] [--offline]: can this Mac app run on its engine's own Linux version instead of in Darling?

APP is an .app folder, a .zip or a .dmg. Read only: nothing of the app is run. Verdicts:
  moves             everything the app loads exists for Linux, or it doesn't ask for it there
  moves with loss   it can start; what is lost is listed
  stays             it stays with Darling, with the reason
With --json everything found is printed, which is also what the launcher (launch.py) keeps beside its engine as the app's record.

Never moved: apps from the App Store (receipt), and apps whose maker switched on Electron's integrity check: the check belongs to the Mac engine and is not gone around."""
import argparse, json, re, subprocess, sys, tempfile
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import bundle, natives, trees

# Command line programs that are the same program on Linux: what an app brings as a Mac program under these names is taken from the system there.
PROGRAMS = set("""7za 7zz aapt adb aria2c bun bzip2 cwebp deno esbuild ffmpeg ffprobe fd gh git git-lfs go helm jq kubectl lz4 node npm nvim optipng pandoc php pngquant python3 qpdf rclone
restic rg ripgrep rsync ruby sqlite3 ssh terraform tesseract uv uvx wget yt-dlp zstd""".split())
OPTIONAL_FOLDERS = re.compile(r"\.(appex|xpc|qlgenerator|mdimporter|saver|prefPane|systemextension|kext)/|LaunchServices/|LoginItems/|Installer")


def names_of(facts):
    """What the app's code could call its native parts: package names, and file names where no package is around them."""
    out = set()
    for n in facts.get("native", []) + facts.get("beside", []):
        file = n["path"].split("/")[-1]
        if file.endswith(".node"):
            out |= {n["package"]} if n.get("package") else {file}
        if n.get("package"):
            out.add(natives.MAC.split(n["package"])[0].rstrip("-/") or n["package"])
    return sorted(x for x in out if len(x) > 3)


def asks_of(tree, facts):
    """asks.mjs on the app's code, and on any second archive that is a program of its own (Obsidian keeps its real code in one)."""
    root = bundle.app_root(tree)
    res, answers = root + "Contents/Resources/", []
    with tempfile.TemporaryDirectory() as tmp:
        for name in [facts["code"]] + [a for a in facts["asars"] if a != "app.asar" and "/" not in a]:
            to = Path(tmp) / name.rstrip("/")
            wanted = [res + name] if name.endswith(".asar") else []
            wanted += [p for p in tree.files if p.startswith((res + name + ".unpacked/", res + name if name.endswith("/") else "\0")) and re.search(r"\.([cm]?js|json)$", p)]
            for p in wanted:
                q = Path(tmp) / p[len(res):]
                q.parent.mkdir(parents=True, exist_ok=True)
                q.write_bytes(tree.read(p))
            if not to.exists():
                continue
            r = subprocess.run(["node", "--expose-internals", str(HERE / "asks.mjs"), str(to), "--names", ",".join(names_of(facts))], capture_output=True, text=True, timeout=600)
            if r.returncode == 0 and r.stdout:
                answers.append(json.loads(r.stdout))
    return answers


WORDS = ("start", "called", "guarded")


def reach(asks, name, system="linux"):
    """How the app's main process gets to a package on a system: start, called, guarded, or None."""
    ways = [a[system]["packages"][name]["how"] for a in asks if name in a[system]["packages"]]
    return min(ways, key=WORDS.index) if ways else None


def judge_electron(f, asks, known, arch, page, lookup=None):
    """(verdict, reasons, losses, work): work is what has to be fetched, built or bridged before the first start."""
    why, loss, work = [], [], {"modules": {}, "build": [], "programs": {}, "darling": [], "flags": []}
    version = f["engine_version"]
    major = int(version.split(".")[0])
    if f["store"]:
        return "stays", ["it comes from the App Store and checks its receipt there"], loss, work
    if f.get("fuses", {}).get("AsarIntegrity") == "1":
        return "stays", ["its maker switched on the integrity check of the Mac engine"], loss, work
    if not f["code"]:
        return "stays", ["its code isn't where Electron keeps it"], loss, work
    if f["asar_hash"] == "DIFFERS":
        return "stays", ["its code isn't what its own Info.plist says it is"], loss, work
    if page > 4096 and major < 19:
        why.append(f"Electron {version} is too old for {page >> 10} KB memory pages on Linux (Chromium before 102)")
    chrome = [int(x) for x in f.get("chrome", "0").split(".")]
    if page > 4096 and [132] <= chrome < [133, 0, 6943, 141]:
        work["flags"].append("--js-flags=--nodecommit_pooled_pages")
    inside = "+" in version
    if inside:
        work["engine"] = "castlabs"
    parts, bridged = natives.parts(f), set()
    for n in parts:
        name, tag = n["name"], n["name"] or n["path"].split("/")[-1]
        calls = {t for t in [name] + n["files"] if t}
        family = natives.MAC.split(name)[0].rstrip("-/") if name and natives.MAC.search(name) else None  # @img/sharp of @img/sharp-darwin-arm64
        how, mac = (min((w for t in ways if (w := reach(asks, t, P))), key=WORDS.index, default=None) for P in ("linux", "darwin")
                    for ways in [calls | {x for a in asks for x in a[P]["packages"] if (n["guess"] or not name) and x.split("/")[-1] in n["files"]}])
        if mac and not how:
            continue  # asked for on a Mac and not on Linux
        a = {"verdict": "private", "why": "the app's own"} if not name else known.get(natives.key(name, n["version"], version, n["stable"])) or (
            lookup and lookup(name, n["version"], version)) or {"verdict": "?", "why": "not looked up"}
        if a["verdict"] == "ready" and arch in a:
            work["modules"][name] = {"version": n["version"], "from": a[arch], **({"files": n["files"]} if n["guess"] else {})}
            bridged.add(name)
            continue
        if a["verdict"] == "build":
            work["build"].append(f"{name}@{n['version']}")
            bridged.add(name)
            continue
        reason = {"ready": f"no Linux build for {arch}", "mac": "macOS only"}.get(a["verdict"], a["why"])
        if how == "start":
            why.append(f"it loads {tag} when it starts ({reason})")
        elif how != "guarded" or not family:
            loss.append(f"{tag} ({reason}{', the app copes without it' if how == 'guarded' else ''})")
    code = "Resources/" + ("app.asar.unpacked/" if f["code"] == "app.asar" else "app/")
    for n in [{**n, "path": code + n["path"]} for n in f["native"]] + f["beside"]:
        name = n["path"].split("/")[-1]
        if OPTIONAL_FOLDERS.search(n["path"]):
            loss.append(f"{OPTIONAL_FOLDERS.search(n['path'])[0].strip('/.')}: {name}")
        elif n["program"] and name != "spawn-helper" and n.get("package") not in bridged:
            plain = re.sub(r"[-_](darwin|mac(os)?|arm64|x64|universal|aarch64|x86_64).*$", "", name)
            if plain in PROGRAMS:
                work["programs"][n["path"]] = plain
            elif "/libexec/git-core/" not in n["path"]:
                work["darling"].append(n["path"])
    loss = sorted(set(loss))
    return "stays" if why else "moves with loss" if loss or work["darling"] else "moves", why, loss, work


def judge_other(f, arch, page):
    e, v = f["engine"], f.get("engine_version") or ""
    if f.get("store"):
        return "stays", ["it comes from the App Store and checks its receipt there"], [], {}
    if e == "godot":
        mac = [x for x in f["extensions"] if x.endswith(".dylib")]
        if v.startswith("3.") and arch == "arm64":
            return "stays", ["Godot 3 has no official Linux version for ARM"], [], {}
        return ("stays", [f"it brings native extensions ({len(mac)})"], [], {}) if mac else ("moves", [], [], {"engine": f"godot {v}" + (" mono" if f["mono"] else "")})
    if e == "love":
        return ("moves", [], [], {"engine": f"love {v}"}) if f["game"] else ("stays", ["no .love file in it"], [], {})
    if e == "renpy":
        want = {"arm64": "aarch64", "x64": "x86_64"}[arch]
        own = [x for x in f["linux_inside"] if x.endswith(want)]
        return "moves", [], [], {"engine": f"renpy {v}" + (f", its Linux half is in the bundle ({own[0]})" if own else "")}
    if e == "nwjs":
        return ("stays", ["NW.js publishes no Linux version for ARM"], [], {}) if arch == "arm64" else ("moves with loss", [], ["not looked into: native modules"], {"engine": f"nwjs {v}"})
    if e == "java":
        bad = [f"{j} (no Linux library)" for j, c in f["jar_native"].items() if not (c["linux_arm64"] if arch == "arm64" else c["linux"])]
        loose = [x.split("/")[-1] for x in f["loose_native"]]
        return "moves with loss" if bad or loose else "moves", [], bad + loose, {"engine": f"java {v}"}
    if e == "dotnet":
        if f["mac_ui"] or not f["portable_ui"]:
            return "stays", ["its windows are made with macOS's own toolkit" if f["mac_ui"] else "no portable toolkit found in it"], [], {}
        return "moves with loss" if f["loose_native"] else "moves", [], [x.split("/")[-1] for x in f["loose_native"]], {"engine": f"dotnet {v}"}
    return "stays", [{"flutter": "Flutter apps are compiled Mac code", "cef": "a Mac program around Chromium", "unity": "Unity's Linux player isn't free to pass on", "qt": "a Mac program that uses Qt"}.get(e, "a Mac program")], [], {}


def judge(tree, arch="arm64", page=16384, offline=False, known=None):
    f = bundle.facts(tree)
    if f["engine"] is None:
        return {**f, "verdict": "stays", "why": [f["why"]]}
    known = natives.table() if known is None else known
    if f["engine"] != "electron":
        f["verdict"], f["why"], f["loss"], f["work"] = judge_other(f, arch, page)
        return f
    f["asks"] = asks_of(tree, f) if f["code"] else []
    f["verdict"], f["why"], f["loss"], f["work"] = judge_electron(f, f["asks"], known, arch, page, None if offline else natives.linux)
    f["arch"] = arch
    return f


def line(f):
    text = f"{f.get('app') or f.get('name')}: {f['engine']} {f.get('engine_version') or ''}: {f['verdict']}"
    for label, items in (("because", f["why"]), ("lost", f.get("loss", [])), ("programs through Darling", f.get("work", {}).get("darling", [])), ("to build", f.get("work", {}).get("build", []))):
        if items:
            text += f"\n  {label}: " + "; ".join(str(i).split("/")[-1] if label.startswith("prog") else str(i) for i in items)
    return text


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    a.add_argument("app")
    a.add_argument("--json", action="store_true")
    a.add_argument("--offline", action="store_true")
    a.add_argument("--arch", default="arm64", choices=("arm64", "x64"))
    a.add_argument("--page", type=int, default=16384)
    o = a.parse_args()
    try:
        found = judge(trees.open_tree(o.app), o.arch, o.page, o.offline)
    except trees.Unreadable as e:
        sys.exit(f"{o.app}: can't be read here: {e}. Unpack it first and give the .app folder.")
    print(json.dumps(found, indent=1) if o.json else line(found))
