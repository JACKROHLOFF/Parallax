#!/usr/bin/env python3
"""fetch.py FOLDER APP...: the recorded version of an app (farm/pins.json, Intel half), downloaded, checked against its sum and unpacked, FOLDER/APP/*.app. Runs nothing of it."""
import hashlib, json, os, re, shutil, subprocess, sys, tempfile
from pathlib import Path
from urllib.parse import quote

DEV = Path(__file__).resolve().parents[3]; pins = json.loads((DEV / "farm/pins.json").read_text()); SEVEN = os.environ.get("SEVENZIP") or next((p for p in map(str, Path("/nix/store").glob("*-7zz-*/bin/7zz"))), "7zz")

BLIND = {f"unseen-{n}" for n in re.findall(r"\d+", re.sub(r"#.*", "", (DEV / "farm/reference/BLIND").read_text()))}


def get(token, folder):
    if BLIND & set(pins[token].get("lists", [])): return "on a blind list: not touched"
    to = Path(folder, token).resolve()
    if list(to.glob("*.app")): return next(to.glob("*.app"))
    pin = pins[token]["x86_64"]; url = pin["url"]; files = to / "got"; files.mkdir(parents=True, exist_ok=True); f = files / "file"
    r = subprocess.run(["curl", "-fsSL", "-m", "400", "--max-filesize", "400000000", "-o", str(f), url], capture_output=True, text=True)
    if r.returncode: return f"not to be had: {r.stderr.strip()[:200]}"
    if hashlib.sha256(f.read_bytes()).hexdigest() != pin["sha256"]: return "another file than the one that macOS recorded"
    out = to / "in"; out.mkdir(exist_ok=True)
    for turn in range(3):  # a disk image in an archive, an archive in a disk image
        subprocess.run([SEVEN, "x", "-y", "-snld", f"-o{out}", str(f)], capture_output=True)
        apps = [a for a in out.rglob("*.app") if (a / "Contents/Info.plist").exists() and not any(p.suffix == ".app" for p in a.relative_to(out).parents)]
        if apps: break
        f = next((x for x in sorted(out.rglob("*"), key=lambda p: -p.stat().st_size) if x.suffix in (".dmg", ".zip", ".img", ".hfs", ".tar", ".apfs", ".pkg") or x.name == "Payload~"), None)
        if not f: return "no app inside"
    app = next((a for a in apps if a.name == pin["app"]), apps[0]); shutil.move(str(app), to / app.name); shutil.rmtree(files); shutil.rmtree(out)
    return to / app.name


if __name__ == "__main__":
    for t in sys.argv[2:]: print(t, get(t, sys.argv[1]), flush=True)
