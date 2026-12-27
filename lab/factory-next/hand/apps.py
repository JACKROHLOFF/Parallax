#!/usr/bin/env python3
"""apps.py VERSION TIMES APP...: run applications on a version of Darling (a folder of exp/parts), just as the mill does, and say what became of them, beside what the mill has seen on the last kept version.

Nothing is written into the mill's own table: these runs are chosen, so they count for nothing but the question at hand. BASE=v55 names another version to set beside, AGAIN=1 asks anew what was asked before.
Three sandboxes at once (JOBS); with the mill's three that is all this machine takes."""
import json, os, re, subprocess, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE.parent / "intelligence")); import mill  # noqa: E402

LAB = mill.LAB


def main(version, times, *apps):
    parts = LAB / "exp/parts" / version
    if not (parts / "libexec").is_dir(): sys.exit(f"no version {version}")
    specs = json.loads((mill.MILL / "specs.json").read_text()); unknown = [a for a in apps if a not in specs]; apps = [a for a in apps if a in specs]
    if unknown: print("no address for", *unknown)
    listed = LAB / f"scratch/list-{version}.json"; listed.write_text(json.dumps({a: specs[a] for a in apps})); begin = time.time(); base = os.environ.get("BASE") or mill.states()[-1]["name"]
    env = {**os.environ, "FARM_LIST": str(listed), "LIMIT_MB": "600", "FETCH_SECONDS": "400", "KEEP_MB": "3000", "JOBS": os.environ.get("JOBS", "3"), "GROUP": "1", "EXPLORE": "1", "SHUT": "1"}
    for k in range(1, int(times) + 1):
        tag = f"x-{version}-{k}"
        if os.environ.get("AGAIN"): [(mill.RESULTS / tag / f"{a}.json").unlink(missing_ok=True) for a in apps]
        with (LAB / f"scratch/apps-{version}.log").open("a") as log: subprocess.run(["nice", str(LAB / "tools/bin/python3"), "-B", str(LAB / "src/work/lab/farm/farm.py"), "run", tag, str(parts), *apps], env=env, stdout=log, stderr=log, cwd=LAB)
    word = lambda r: "not run" if r is None else {True: "works", False: "doesn't: " + r["why"], None: "not judged: " + r["why"]}[r["works"]]
    for a in apps:
        before = [r for k in range(1, 9) if (r := mill.seen(f"m-{base}-{k}", a))]; now = [mill.seen(f"x-{version}-{k}", a) for k in range(1, int(times) + 1)]
        print(f"{a:26} {base}: {', '.join(map(word, before)) or 'never met'}   ->   {version}: {', '.join(map(word, now))}")
        for r in [r for r in now if r and not r["works"]][:1]:
            log = json.loads(next(f for k in range(1, int(times) + 1) if (f := mill.RESULTS / f"x-{version}-{k}" / f"{a}.json").is_file()).read_text()).get("log") or ""; lines = log.split("\n")
            at = next((i for i, l in enumerate(lines) if re.search(r"WITNESS fault signal|Fatal error|terminating app|LLVM ERROR|panic:", l, re.I)), None)
            for l in lines[at:at + 6] if at is not None else [l for l in lines if l.strip() and "refused" not in l][-4:]: print("      ", l[:200])
    print(f"{time.time() - begin:.0f} s")


if __name__ == "__main__":
    if len(sys.argv) < 4: sys.exit(__doc__)
    main(*sys.argv[1:])
