"""survey.py APPS.tsv FOLDER [--again]: judges many apps, one after another, and writes FOLDER/facts/TOKEN.json and FOLDER/table.md. APPS.tsv has a line per app: name, address of
its download (or a path to an .app, .zip or .dmg), version, installs (the last two may be missing). Each download is thrown away once read; nothing of an app is run or kept.
CASKS: a clone of Homebrew/homebrew-cask, and NATIVE: native_first.py's table, to say which apps have a Linux version of their own. JOBS: how many at once (3)."""
import concurrent.futures, functools, json, os, re, subprocess, sys, tempfile, urllib.request
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import engine_swap, natives, trees

NATIVE = {}  # what native_first.py found: {app: (processor, package)}
if os.environ.get("NATIVE"):
    NATIVE = {r[0]: (r[1], r[2]) for r in (x.split("\t") for x in Path(os.environ["NATIVE"]).read_text().splitlines()[1:])}


@functools.lru_cache(None)
def there(url):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, method="HEAD", headers={"User-Agent": "engines"}), timeout=30):
            return True
    except OSError:
        return False


def own_linux(token, url, version):
    """The app's own Linux version, by processor: from Homebrew's recipe, and from files lying beside the Mac download in a GitHub release."""
    found, casks = {}, os.environ.get("CASKS")
    recipe = next(iter(Path(casks).glob(f"Casks/**/{token}.rb")), None) if casks else None
    text = recipe.read_text() if recipe else ""
    if "on_linux" in text:
        if "arm64_linux" in text:
            found["arm64"] = "Homebrew's recipe"
        if "x86_64_linux" in text:
            found["x64"] = "Homebrew's recipe"
    if token in NATIVE:
        kind, package = NATIVE[token]
        for arch in ("arm64", "x64") if kind == "arm64" else ("x64",) if kind == "x64" else ():
            found.setdefault(arch, f"nixpkgs: {package}" if package else "Homebrew's recipe")
    if re.match(r"https://github\.com/[^/]+/[^/]+/releases/download/", url):
        folder, file = url.rsplit("/", 1)
        for arch, words in (("arm64", ("linux-arm64", "linux_arm64", "arm64", "aarch64", "linux-aarch64")), ("x64", ("linux-x64", "linux-x86_64", "linux_x86_64", "x86_64", "amd64", "linux", "linux-amd64", "x64", ""))):
            stem = re.sub(r"[-_. ]?(darwin|macos|mac|osx)?[-_. ]?(arm64|aarch64|universal|x64)?[-_. ]?(darwin|macos|mac|osx)?\.(dmg|zip)$", "", file)
            tries = [f"{folder}/latest-linux{'-arm64' if arch == 'arm64' else ''}.yml"] + [f"{folder}/{name}{sep}{w}.{x}" for name in dict.fromkeys((stem, stem.replace(".", "-"), re.sub(r"[-_]?\d[\d.]+$", "", stem))) for w in words for sep in ("-", "_") for x in ("AppImage", "deb", "tar.gz")]
            if arch not in found:
                with concurrent.futures.ThreadPoolExecutor(12) as pool:
                    hit = next((t for t, yes in zip(tries, pool.map(there, tries)) if yes), None)
                if hit:
                    found[arch] = hit.rsplit("/", 1)[1]
    return found


def one(line, folder, again):
    token, url, version, installs = (line.rstrip("\n").split("\t") + ["", ""])[:4]
    out = folder / "facts" / f"{token}.json"
    if out.exists() and not again:
        return token, json.loads(out.read_text())
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        file = Path(url)
        if "://" in url:
            file = Path(tmp) / "download"
            r = subprocess.run(["curl", "-sSfL", "--retry", "2", "-m", "600", "-o", str(file), url], capture_output=True, text=True)
            if r.returncode:
                return token, {"token": token, "verdict": "not read", "why": [r.stderr.strip().split("\n")[-1][-90:]], "installs": installs, "linux": own_linux(token, url, version)}
        try:
            f = engine_swap.judge(trees.open_tree(file), page=16384, offline=False)
        except trees.Unreadable as e:
            return token, {"token": token, "verdict": "not read", "why": [str(e)], "installs": installs, "linux": own_linux(token, url, version)}
    f.update(token=token, url=url, installs=installs, linux=own_linux(token, url, version))
    out.write_text(json.dumps(f, separators=(",", ":")))
    return token, f


def row(f):
    w = f.get("work", {})
    cell = lambda items: "; ".join(dict.fromkeys(str(i).split("/")[-1] if "/bin/" in str(i) or "Resources/" in str(i) else str(i) for i in items)) or "-"
    linux = " and ".join(sorted(f.get("linux", {}))) or "none found"
    parts = [f"{n} {m['version']}" for n, m in w.get("modules", {}).items()] + [f"{b} (to build)" for b in w.get("build", [])]
    return f"| {f['token']} | {f.get('installs') or '-'} | {f.get('engine_version') or '-'} | **{f['verdict']}** | {cell(f.get('why', []))} | {cell(f.get('loss', []))} | {cell(w.get('darling', []))} | {cell(parts)} | {linux} |"


HEAD = "| App | Installs in 90 days | Engine | Verdict | Why it stays | What is lost | Mac programs that Darling would have to run | Modules with a Linux build | Its own Linux version |\n|---|---|---|---|---|---|---|---|---|"
if __name__ == "__main__":
    folder, again = Path(sys.argv[2]), "--again" in sys.argv
    folder.mkdir(parents=True, exist_ok=True)
    lines = [x for x in Path(sys.argv[1]).read_text().splitlines() if x.strip()]
    natives.abis()
    with concurrent.futures.ThreadPoolExecutor(int(os.environ.get("JOBS", "3"))) as pool:
        found = [f for _, f in pool.map(lambda x: one(x, folder, again), lines)]
    (folder / "table.md").write_text(HEAD + "\n" + "\n".join(row(f) for f in found) + "\n")
    count = {}
    for f in found:
        count[f["verdict"]] = count.get(f["verdict"], 0) + 1
    print(len(found), "apps:", count)
