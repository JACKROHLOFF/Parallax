#!/usr/bin/env python3
"""task.py APP: a whole task of a recorded app on Darling's code: launch, open a file, click, type, Cmd+S, undo, close, open again. In env.sh's setting. No program of the app runs: its nibs and Info.plist (nibs/take.py) and its recording do.
  WORD=... TEXT=... : other input than on macOS, so that a right file can't come out of the recording    BREAK=insert,write,...: with this broken in Darling it must say no    SHOW=1: the player's lines stay in WORK/player/APP.task"""
import json, os, plistlib, re, shutil, subprocess, sys, threading
from pathlib import Path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import play  # noqa: E402

TEXT = "One line about quartz42.\n\nAnother line, so that there is more than one.\n"; TASKS = {"macdown-3000": {"at": 2738, "end": 2790, "nibs": "macdown-3000/MacDown 3000.app", "file": "sample 42.md", "text": "# Heading\n\n" + TEXT, "click": "Heading", "word": "izebrafish"}}
STANDINS = [["WebView", "NSView", "NSResponder", "NSObject"]]  # frameworks that aren't here: the app's web view is an empty view, and nothing is said about it


def build():
    out = play.HOME / "task.o"; play.build() if not (play.HOME / "protocols.inc").exists() else None; new = max((play.HERE / n).stat().st_mtime for n in ("player.m", "task.h", "task.inc"))
    if not out.exists() or out.stat().st_mtime < new:
        r = subprocess.run(["bash", play.BARE / "guest.sh", play.HERE / "player.m", out, f"-I{play.HOME}", f"-I{play.HERE}"], capture_output=True, text=True, errors="replace")
        if r.returncode: sys.exit("\n".join(l for l in r.stderr.split("\n") if "error" in l)[:3000])
    return out


def lay(what, to):
    """The app's window files at their place in the guest. play.py writes an Info.plist of its own there, so the real one is looked at each time; a run beside this one may be reading, so nothing is written that is the same."""
    for f in sorted(what.rglob("*")):
        g = Path(to, f.relative_to(what))
        if f.is_file() and not (g.is_file() and g.read_bytes() == f.read_bytes()): g.parent.mkdir(parents=True, exist_ok=True); part = Path(f"{g}.{os.getpid()}.{threading.get_ident()}"); part.write_bytes(f.read_bytes()); part.rename(g)


def run(app, word=None, text=None, broken="", nibs=None, tries=4):
    t = TASKS[app]; o = build(); p = play.Play(play.recordings()[app]); script = play.HOME / f"{app}.taskplay{broken}"; house = "/Users/" + re.sub(r"\W", "", app) + "Task" + re.sub(r"\W", "", broken); p.script(script, house); own = plistlib.load(open(Path(nibs, t["nibs"], "Contents/Info.plist"), "rb"))
    old = script.read_text(); script.write_text("".join("\t".join(["k", *k]) + "\n" for k in STANDINS) + old); name = own["CFBundleExecutable"]; home = f"{play.WORK}/root/Applications/{name}.app"; lay(Path(nibs, t["nibs"]), home); os.makedirs(home + "/Contents/MacOS", exist_ok=True); p.id = own["CFBundleIdentifier"]
    program = play.world.program(f"/Applications/{name}.app/Contents/MacOS/{name}", [o]); root = Path(play.WORK, "root"); place = f"/private/var/tmp/work-{app}{broken}"; os.makedirs(f"{root}{place}", exist_ok=True); skip = []; env = {k: v for k, v in os.environ.items() if k.startswith(("BARE_", "PLAY_WHY")) or k == "PATH"}
    env.update(HOME=house, PLAY=str(script), PLAY_LIMIT="25", BARE_SCREEN="1728x1117x2", TASK=str(t["at"]), TASK_END=str(t["end"]), TASK_FILE=f"{place}/{t['file']}", TASK_WORD=word or t["word"], TASK_CLICK=t["click"], TASK_BREAK=broken)
    for turn in range(tries):
        env["SKIP"] = ",".join(map(str, skip)); p.home(f"{root}{house}"); Path(f"{root}{place}", t["file"]).write_text(text or t["text"])
        try: r = subprocess.run([program], capture_output=True, env=env, cwd="/", timeout=40, stdin=subprocess.DEVNULL); said, err = (x.decode("utf-8", "replace") for x in (r.stdout, r.stderr))
        except subprocess.TimeoutExpired as e: said, err = (e.stdout or b"").decode("utf-8", "replace"), "no end"
        lines = said.split("\n"); Path(play.HOME, f"{app}.task{broken}").write_text(said + "\n--- err\n" + err)
        if any(l in ("end", "limit") for l in lines[-3:]) or any(l.startswith("T ") for l in lines): break
        at = [int(l[1:]) for l in lines if re.fullmatch(r"@\d+", l)]
        if not at or at[-1] in skip: break
        skip.append(at[-1])
    steps = [l[2:].split("\t") for l in lines if l.startswith("T ")]; notes = [l[3:] for l in lines if l.startswith("T# ")]
    came = {k: sum(l.startswith(k + " ") and int(l.split(" ")[1]) >= t["at"] for l in lines) for k in "clu"} if lines else {}
    return {"app": app, "broken": broken, "steps": steps, "notes": notes, "skipped": skip, "came": came, "borrowed": sum(l.startswith("b ") for l in lines), "ended": [l for l in lines if l][-1:], "err": err.strip().split("\n")[-6:]}


if __name__ == "__main__":
    nibs = os.environ.get("NIBS", "/tmp/mdnib"); o = run(sys.argv[1], os.environ.get("WORD"), os.environ.get("TEXT"), os.environ.get("BREAK", ""), nibs); print(f"{o['app']}{' with ' + o['broken'] + ' broken' if o['broken'] else ''}: skipped {o['skipped']}, callbacks in the task {o['came']}, borrowed {o['borrowed']}, last {o['ended']}")
    for n in o["notes"]: print("   #", n[:200])
    for s in o["steps"]: print(f"  {s[1]:4} {s[0]}: {(s + [''])[2][:140]}")
    if not o["steps"] or os.environ.get("ERR"): print("\n".join(o["err"])[:1500])
