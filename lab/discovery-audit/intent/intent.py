#!/usr/bin/env python3
"""intent.py: how often does a person get what they wanted, and what is the shortest way to a failure? Darling's own AppKit in parallel/bare (or any built program): no app, no recording, no Mac.

  intent.py find [--rows 40] [--json OUT]    rows of random steps in five scenes; each new kind of failure is made as short as it gets, then passed over so that what it hides comes out, until nothing new comes
  intent.py plants                            plants 18 faults that a person notices, one at a time, and says which of them the measure sees
  intent.py score [--rows 100]                only the share of rows in which everything was as wanted, by scene
  RUN="command" runs the built program some other way (on macOS: clang -framework Cocoa intent.m -o intent; RUN=./intent). Otherwise TREE, WORK as parallel/bare has them, and BARE=its folder

Rows are the same for the same number, on every system. A failure is a claim about the model in intent.m as much as about Darling: on macOS every row has to be ok first; what fails there is the model's fault.
What it can't see: programs beside each other, real drawing on a screen, sound, the window manager, anything outside the five scenes."""
import argparse, collections, concurrent.futures, json, os, re, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent; SCENES = ("text", "form", "list", "settings", "document")
HARM = {"exception": 3, "text-wrong": 3, "undo-loses": 3, "redo-loses": 3, "file-wrong": 3, "document-text-wrong": 3, "undo-past-file": 3, "save-fails": 3, "keys-dead": 2, "form-text-wrong": 2, "setting-not-kept": 2, "text-setting-not-kept": 2, "list-choice-wrong": 2}


def build():
    if os.environ.get("RUN"): return os.environ["RUN"].split()
    bare = Path(os.environ["BARE"]); subprocess.run([str(bare / "run.sh"), str(HERE / "intent.m"), "text", "=", ""], capture_output=True, timeout=120)  # compiles
    env = {**os.environ, "PYTHONPATH": str(bare), "PYTHONDONTWRITEBYTECODE": "1"}; os.environ["HOME"] = "/Users/bare"
    return [subprocess.run([sys.executable, str(bare / "world.py"), "/Users/bare/bin/intent", str(Path(os.environ["WORK"]) / "t/intent.o")], env=env, capture_output=True, text=True, check=True).stdout.strip()]  # put together once: four at once would write the same file


def ask(cmd, scene, first, count, known=(), plant=None, limit=60):
    """Rows of one process; a process that dies is a row that failed, and the rest is asked in a new one"""
    rows, env = [], {**os.environ, "KNOWN": ",".join(sorted(known)), "LIMIT": str(limit), "HOME": os.environ.get("HOME", "/")}
    if plant: env["PLANT"] = plant
    steps = first == "="; end = 1 if steps else first + count; at = first
    while steps or at < end:
        try: out = subprocess.run([*cmd, scene, "=" if steps else str(at), count if steps else str(end - at)], env=env, capture_output=True, timeout=limit + 20, errors="replace").stdout
        except subprocess.TimeoutExpired as e: out = (e.stdout or b"").decode(errors="replace")
        begun = None
        for line in out.splitlines():
            f = line.split("\t")
            if f[0] == "BEGIN" and len(f) > 3: begun = f
            elif f[0] in ("ok", "FAIL", "known") and len(f) == 7: rows.append(dict(zip(("state", "scene", "row", "steps", "kind", "says", "ms"), f))); begun = None
            elif f[0] == "PLANT": return None
        if begun: rows.append({"state": "FAIL", "scene": scene, "row": begun[2], "steps": begun[3], "kind": "ends", "says": "the app ends or hangs", "ms": "0"}); at = int(begun[2]) + 1
        elif steps or not rows or int(rows[-1]["row"]) + 1 <= at: break
        else: at = int(rows[-1]["row"]) + 1
        if steps: break
    if not rows: raise SystemExit(f"{scene}: the program says nothing: {out[-300:]!r}")  # never count silence as a success
    return rows


def shorter(cmd, scene, steps, kind, known, plant=None):
    """Leaves out steps as long as the same kind of failure comes, each time in a new process"""
    def fails(s): r = ask(cmd, scene, "=", " ".join(s), known, plant, 20); return bool(r) and r[0]["kind"] == kind and r[0]
    now = steps.split(); got = fails(now)
    if not got: return None
    again = True
    while again:
        again = False
        for i in range(len(now)):
            if r := fails(now[:i] + now[i + 1:]): now, got, again = now[:i] + now[i + 1:], r, True; break
    return {"steps": " ".join(now), "says": got["says"]}


def search(cmd, scene, rows, known0=(), plant=None, turns=12):
    known, found = set(known0), []
    for _ in range(turns):
        got = ask(cmd, scene, 1, rows, known, plant) or []; new = collections.defaultdict(list)
        for r in got:
            if r["state"] == "FAIL": new[r["kind"]].append(r)
        if not new: break
        for kind, some in new.items():
            r = min(some, key=lambda r: len(r["steps"].split())); s = shorter(cmd, scene, r["steps"], kind, known, plant)
            found.append({"scene": scene, "kind": kind, "rows": len(some), "of": len(got), "steps": s["steps"] if s else r["steps"], "says": s["says"] if s else r["says"], "alone": bool(s), "harm": HARM.get(kind, 3 if kind == "ends" else 1)}); known.add(kind)
        if "ends" in new: break  # nothing passes over a process that is gone
    return found


def score(cmd, rows):
    with concurrent.futures.ThreadPoolExecutor(4) as pool: got = dict(zip(SCENES, pool.map(lambda s: ask(cmd, s, 1, rows) or [], SCENES)))
    return {s: {"rows": len(r), "as wanted": sum(x["state"] == "ok" for x in r)} for s, r in got.items()}


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument("do", choices=("find", "plants", "score")); p.add_argument("--rows", type=int, default=40); p.add_argument("--json"); a = p.parse_args(); cmd = build(); pool = concurrent.futures.ThreadPoolExecutor(4)
    if a.do == "score": out = score(cmd, a.rows)
    elif a.do == "find":
        found = [x for part in pool.map(lambda s: search(cmd, s, a.rows), SCENES) for x in part]; found.sort(key=lambda r: (-r["harm"], -r["rows"] / max(1, r["of"]))); out = {"score": score(cmd, a.rows), "found": found}
        for r in found: print(f"{r['scene']:9} {r['kind']:22} {r['rows']:3} of {r['of']:3}  [{r['steps']}]  {r['says'][:150]}" + ("" if r["alone"] else "  (only after other rows)"))
    else:
        rows = min(a.rows, 15); base = dict(pool.map(lambda s: (s, set(k["kind"] for k in search(cmd, s, rows))), SCENES)); names = subprocess.run([*cmd, "text", "1", "1"], env={**os.environ, "PLANT": "list"}, capture_output=True, text=True).stdout; names = re.findall(r"^PLANT\t([\w-]+)$", names, re.M)
        def kinds(s, known, n=None): got = ask(cmd, s, 1, rows, known, n, 25); return got if got is None else collections.Counter(r["kind"] for r in got if r["state"] == "FAIL")
        usual = dict(pool.map(lambda s: (s, kinds(s, ())), SCENES))
        def one(job):  # seen: a kind that isn't there without the plant, or one that is there much more often with it
            n, s = job; new, all_ = kinds(s, base[s], n), kinds(s, (), n)
            return n, s, None if new is None else sorted(set(new) | {k for k, c in all_.items() if c >= usual[s][k] + 4})
        seen = {n: [] for n in names}
        for n, s, got in pool.map(one, [(n, s) for n in names for s in SCENES]):
            if got is None: seen[n] = None
            elif seen[n] is not None: seen[n] += [f"{s}: {k}" for k in got]
        out = {"baseline": {s: sorted(k) for s, k in base.items()}, "plants": seen}
        for n, seen in out["plants"].items(): print(f"{n:24} " + ("can't be planted" if seen is None else "seen: " + "; ".join(seen) if seen else "NOT SEEN"))
    if a.do != "plants":
        for s, r in (out if a.do == "score" else out["score"]).items(): print(f"{s:9} {r['as wanted']} of {r['rows']} rows as wanted")
    if a.json: Path(a.json).write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")


if __name__ == "__main__": main()
