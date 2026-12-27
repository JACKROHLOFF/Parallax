#!/usr/bin/env python3
"""discover.py: one command that asks every tool here and writes one worklist that an agent can take from. No person and no Mac needed.

    discover.py                    what can be asked without a lab: instruments, planted faults, findings, gates of all recorded apps, coverage. About a minute, 4 processors. -> out/queue.json, out/queue.md
    discover.py lab TAG [OLD]      after a run of farm.py with the explorer: lost and gained functions against OLD, the rate with its interval, the honest grades, the informative score of answers if there are any -> out/lab-TAG.json; ends with 1 if a function was lost
    discover.py next [N]           the first N (10) open items of the queue, as JSON

Each item has a lasting id, `state` (new, known; what no longer shows up moves to `gone`), `sort` (instrument: a number can't be trusted before it is repaired; gate: Darling does otherwise than macOS where real apps ask), `status` (measured or
hypothesis), how to see it again, and what to do. Instruments stand first, because everything behind them is chosen by those numbers; then gates by the rank that gates.py gives them. An item is a lead, not a proof: read `limits`."""
import concurrent.futures, json, os, subprocess, sys, tarfile, tempfile, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
OFFLINE = [("findings_answers.py",), ("findings_gates.py",), ("findings_functions.py",), ("health.py", "--json", "out/health.json"), ("findings_tests.py",), ("findings_grades.py",)]
FIRST = {"can't be checked": 0, "too good": 1, "blind to": 2, "too sure": 3, "too bad": 4}


def ask(line, env=None):
    begin = time.monotonic(); r = subprocess.run([sys.executable, "-B", str(HERE / line[0]), *line[1:]], cwd=HERE, env={**os.environ, "PYTHONHASHSEED": "0", **(env or {})}, capture_output=True, text=True)
    return {"tool": " ".join(line), "code": r.returncode, "seconds": round(time.monotonic() - begin, 1), "said": (r.stdout + r.stderr)[-3000:]}


def order(items, before):
    """The queue with what changed since the last one: pure, so that it can be tested"""
    had = {i["id"]: i for i in before.get("items", [])}
    for n, i in enumerate(items, 1): i["place"] = n; i["state"] = "known" if i["id"] in had else "new"
    now = {i["id"] for i in items}
    return {"items": items, "gone": sorted({k for k in had if k not in now} | {g for g in before.get("gone", []) if g not in now})}


def queue(findings, gates, before):
    instruments = [{"id": f["id"], "sort": "instrument", "status": f["status"], "what": f["title"], "misleads": f["misleads"], "reach": f.get("reach"), "see": f["reproduce"], "do": f["repair"], **({"settle": f["settle"]} if f.get("settle") else {}), **({"late": "its tool failed this time; this is the last answer"} if f.get("late") else {})}
                   for f in findings if "are-strong" not in f["id"] and (f.get("repaired") or {}).get("state") != "done"]
    for i in instruments:
        if r := next((f["repaired"] for f in findings if f["id"] == i["id"] and f.get("repaired")), None): i |= {"repaired": r["state"], "do": f"Written in {r['where']} ({r['state']}). Left: {r['left']}"}
    instruments.sort(key=lambda i: (i["status"] != "measured", FIRST.get(i["misleads"], 5), -((i["reach"] or {}).get("apps") or 0), i["id"]))
    leads = [{"id": "gate " + g["gate"], "sort": "gate", "status": "hypothesis", "what": f"{g['gate']}: {g['kind']} ({g['from']})", "reach": {"apps": g.get("app_count") or len(g["apps"]), "functions behind, at most": g.get("functions_behind")}, "apps": g["apps"][:12], "see": f"python3 -B gates.py --app {g['apps'][0]}", "do": "Look whether the merged source still has it so; if yes, write the test from macOS's answer, repair, run ratchet.py.",
              "settle": "The method in the merged source or one lab call."} for g in gates if g.get("state") == "open" and g["apps"]]
    return order(instruments + leads, before)


def offline():
    with tempfile.TemporaryDirectory(prefix="discover-") as t, concurrent.futures.ThreadPoolExecutor(min(4, os.cpu_count() or 1)) as pool:
        runs = Path(t, "farm/results"); runs.mkdir(parents=True)  # the committed runs of the farm, as a lab has them
        for f in sorted((HERE.parent / "farm/results").glob("*.tar.xz")):
            with tarfile.open(f) as packed: packed.extractall(runs, filter="data")
        ran = list(pool.map(lambda line: ask(line, {"LAB": t}), OFFLINE))
    broken = [r for r in ran if r["code"] and not (r["tool"].startswith("health") and r["code"] == 1 and "BROKEN" in r["said"])]
    for r in ran: print(f"{r['seconds']:6.1f} s  {'FAILED ' if r in broken else ''}{r['tool']}")
    for r in broken: print(r["said"][-800:], file=sys.stderr)
    # what a failed tool found the last time stays in the queue, marked: a list from half the tools would look like fewer problems
    late = {r["tool"].split(".")[0].removeprefix("findings_") for r in broken}
    findings = [f | ({"late": True} if p.stem in late else {}) for p in sorted((HERE / "findings").glob("*.json")) for f in json.loads(p.read_text())["findings"]]
    old = OUT / "queue.json"; got = queue(findings, json.loads((OUT / "gates.json").read_text())["gates"], json.loads(old.read_text()) if old.exists() else {})
    got = {"about": "discover.py; place 1 first", "limits": "gate items are predictions from static lists of 24 December: good for what an app meets (precision 0.58 to 0.75), no good for which function fails", **got}
    old.write_text(json.dumps(got, indent=1, ensure_ascii=False) + "\n")
    (OUT / "queue.md").write_text("# Worklist, written by discover.py\n\n" + "".join(f"{i['place']}. **{i['id']}** ({i['sort']}, {i['status']}, {i['state']}): {i['what']}. {i['do']}\n" for i in got["items"]))
    print(f"{len(got['items'])} items, {sum(i['state'] == 'new' for i in got['items'])} new, {len(got['gone'])} gone -> out/queue.json")
    return 2 if broken else 0


def lab(tag, *old):
    place = Path(os.environ.get("LAB", "/srv/lab")); jobs = [("ratchet.py", "--rate", tag), ("grade_audit.py", tag)] + ([("ratchet.py", tag, old[0])] if old else [])
    if any(place.glob("factory/objc/*/here-real.jsonl")): jobs.append(("null_baseline.py", "real", "--answers", str(place / "factory/objc")))
    with concurrent.futures.ThreadPoolExecutor(3) as pool: ran = list(pool.map(ask, jobs))
    (OUT / f"lab-{tag}.json").write_text(json.dumps(ran, indent=1, ensure_ascii=False) + "\n")
    for r in ran: print(f"== {r['tool']} ({r['code']})\n{r['said']}")
    return max((r["code"] for r in ran if r["tool"].startswith("ratchet")), default=0)


if __name__ == "__main__":
    args = sys.argv[1:]
    if args[:1] == ["lab"] and len(args) in (2, 3): sys.exit(lab(*args[1:]))
    if args[:1] == ["next"]: print(json.dumps(json.loads((OUT / "queue.json").read_text())["items"][:int((args[1:] or ["10"])[0])], indent=1, ensure_ascii=False)); sys.exit()
    if args: sys.exit(__doc__)
    sys.exit(offline())
