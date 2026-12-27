"""fetch.py FOLDER COUNT: the COUNT most installed Mac apps of Homebrew's public list, one after another: download, read what each needs of the system
(needs.py), keep only those names (FOLDER/needs/NAME.json), throw the app away. Goes on where it stopped. SEVENZIP: a 7-Zip that knows DMG and APFS.

The list and its install counts: https://formulae.brew.sh/api/cask.json, .../api/analytics/cask-install/homebrew-cask/90d.json"""
import concurrent.futures, json, os, shutil, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import needs

folder, count = Path(sys.argv[1]), int(sys.argv[2])
SEVEN, LIMIT, TIME = os.environ.get("SEVENZIP", "7zz"), int(os.environ.get("LIMIT_MB", "450")), int(os.environ.get("TIME", "150"))
casks = {c["token"]: c for c in json.loads((folder / "cask.json").read_text())}
installs = {k: int(v[0]["count"].replace(",", "")) for k, v in json.loads((folder / "installs.json").read_text())["formulae"].items()}
chosen, names = [], set()
for token in sorted(installs, key=installs.get, reverse=True):
    c = casks.get(token)
    if not c or "@" in token or c.get("deprecated") or c.get("disabled"):
        continue
    apps = [a["app"][0] for a in c["artifacts"] if "app" in a]
    if apps and isinstance(apps[0], str) and apps[0] not in names:
        names.add(apps[0])
        chosen.append(token)
    if len(chosen) == count:
        break
(folder / "needs").mkdir(exist_ok=True)


def one(token):
    c, out = casks[token], folder / "needs" / f"{token}.json"
    if out.exists():
        return f"have {token}"
    work = folder / "work" / token
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    try:
        url = c["url"]
        file = work / "download"
        agent = (c.get("url_specs") or {}).get("user_agent")
        r = subprocess.run(["curl", "-sSfL", "--retry", "2", "-m", str(TIME), "--max-filesize", str(LIMIT << 20), *(["-A", agent] if isinstance(agent, str) and agent[:1] != ":" else []), "-o", str(file), url], capture_output=True, text=True)
        if r.returncode:
            return f"NOT FETCHED {token}: {r.stderr.strip()[:160]}"
        todo, apps, rounds = [file], [], 0
        while todo and not apps and rounds < 6:  # an image in an archive, an app in an image
            rounds += 1
            f = todo.pop(0)
            to = work / f"x{rounds}"
            subprocess.run([SEVEN, "x", "-y", "-bso0", "-bsp0", f"-o{to}", str(f)], capture_output=True, timeout=200)
            if not to.exists():
                continue
            apps = [p for p in to.rglob("*.app") if p.is_dir() and ".app/" not in str(p.relative_to(to))]
            todo += [p for p in to.rglob("*") if p.is_file() and (p.suffix.lower() in (".dmg", ".zip", ".hfs", ".apfs", ".tar", ".img") or p.name.endswith("~"))]
        if not apps:
            return f"NO APP FOUND {token} ({file.stat().st_size >> 20} MB)"
        found = needs.needs(max(apps, key=lambda p: sum(1 for _ in p.rglob("*"))))
        found.update(token=token, version=c["version"], installs=installs[token], app=sorted(a.name for a in apps)[:3])
        if not found["files"]:
            return f"NO PROGRAM IN {token}"
        out.write_text(json.dumps(found))
        return f"ok {token} {file.stat().st_size >> 20} MB, {found['files']} programs, {len(found['libs'])} libraries"
    except Exception as e:
        return f"FAILED {token}: {type(e).__name__} {str(e)[:160]}"
    finally:
        shutil.rmtree(work, ignore_errors=True)


with concurrent.futures.ThreadPoolExecutor(int(os.environ.get("JOBS", "3"))) as pool:
    for line in pool.map(one, chosen):
        print(line, flush=True)
