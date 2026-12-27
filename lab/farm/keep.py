#!/usr/bin/env python3
"""keep.py: a run of farm.py, kept so that anybody can count it again, without this machine.

    keep.py pack TAG [PARTS]      farm/results/TAG.tar.xz in the repository: each app's result, functions.tsv (every function's verdict) and run.json (what ran: parts, source, settings, apps, recordings, rules).
                                  farm.py calls it at the end of each run. Pictures stay in the lab
    keep.py unpack TAG            back into LAB/farm/results/TAG, for functions.py, causes.py and ratchet.py
    keep.py compare OLD NEW       function by function: what NEW does that OLD didn't, and what it lost. Only apps that ran in both. Ends with 1 if something was lost. From the packs, without a lab
    keep.py steady A B [C...]     runs of the same Darling: how many functions come out alike each time. What differs there is luck; a change smaller than that says nothing

Why: until 25 December 2026 no number in STRATEGY.md could be computed again, because the runs behind them were never kept (bugs/discovery-measured-runs-not-committed)."""
import collections, hashlib, io, json, os, subprocess, sys, tarfile, time
from pathlib import Path

LAB, HERE = Path(os.environ.get("LAB", "/srv/lab")), Path(__file__).resolve().parent
SETTINGS = ("EXPLORE", "EXPLORE_ONLY", "EXPLORE_MOST", "EXPLORE_SECONDS", "EXPLORE_UNDO", "SEAM", "TEACH", "BEHIND", "EACH", "GROUP", "JOBS", "ARCH", "ONLY", "LOOK_ENV", "LOOK_SECONDS", "FRAME", "LIMIT_MB")
GOOD = {"same"}


def git(folder, *words):
    r = subprocess.run(["git", "-c", f"safe.directory={folder}", "-C", str(folder), *words], capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else None


def mark(folder):
    """One short sum over what a parts folder holds: names, sizes and contents of its libraries and programs"""
    whole = hashlib.sha256()
    for p in sorted(Path(folder).rglob("*")):
        if p.is_symlink(): whole.update(f"{p.relative_to(folder)}>{os.readlink(p)}\n".encode())
        elif p.is_file(): whole.update(f"{p.relative_to(folder)} {hashlib.sha256(p.read_bytes()).hexdigest()}\n".encode())
    return whole.hexdigest()[:16]


def verdicts(tag):
    """app -> [(function, verdict, cause, in a panel of the system's)]"""
    sys.path[:0] = [str(HERE)]
    import functions
    _, lines, _ = functions.table(tag, ())
    return {a: [(l["name"], l["verdict"], l.get("cause") or "", bool(l.get("panel"))) for l in some] for a, some in lines.items()}


def pack(tag, parts=None):
    results = LAB / "farm/results" / tag
    parts = Path(parts) if parts and parts != "none" else None
    note = next((p for p in ([Path(f"{parts}.commit"), parts / "commit.txt"] if parts else []) if p.exists()), None)
    says = {"tag": tag, "packed": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "machine": os.uname().machine, "processors": os.cpu_count(),
            "repository": git(HERE, "rev-parse", "HEAD"), "rules": {f: git(HERE, "hash-object", str(HERE / f)) for f in ("functions.py", "farm.py", "against.py")},
            "recordings": hashlib.sha256("".join(f"{p.name} {p.stat().st_size}\n" for p in sorted((HERE / "reference").glob("*.tar.xz"))).encode()).hexdigest()[:16],
            "parts": parts.name if parts else "none", "parts_sum": mark(parts) if parts else None, "source": note.read_text().strip() if note else None,
            "settings": {n: os.environ[n] for n in SETTINGS if n in os.environ}, "apps": sorted(p.stem for p in results.glob("*.json"))}
    table = "".join("\t".join((a, *(" ".join(str(x).split()) for x in line))) + "\n" for a, some in sorted(verdicts(tag).items()) for line in some)
    out = HERE / "results" / f"{tag}.tar.xz"
    with tarfile.open(out, "w:xz") as t:
        def put(name, text):
            data = text.encode(); m = tarfile.TarInfo(f"{tag}/{name}"); m.size = len(data); t.addfile(m, io.BytesIO(data))
        put("run.json", json.dumps(says, indent=1)); put("functions.tsv", table)
        for p in sorted(results.glob("*.json")): put(p.name, p.read_text(errors="replace"))
    print(f"kept: {out} ({out.stat().st_size >> 10} KB, {len(says['apps'])} apps, {table.count(chr(10))} functions)")


def kept(tag):
    with tarfile.open(HERE / "results" / f"{tag}.tar.xz") as t:
        text = t.extractfile(f"{tag}/functions.tsv").read().decode()
    out = collections.defaultdict(dict)
    for line in text.splitlines():
        app, name, verdict, cause, panel = line.split("\t")
        if verdict != "quiet on macOS": out[app][name] = (verdict, cause, panel == "True")
    return out


def share(run, apps):
    some = [v for a in apps for v, _, panel in run[a].values() if not panel]
    return sum(v in GOOD for v in some), len(some)


def compare(old, new):
    a, b = kept(old), kept(new); both = sorted(a.keys() & b.keys())
    for tag, run in ((old, a), (new, b)):
        good, all_ = share(run, both); print(f"{tag}: {good} of {all_} ({100 * good / max(all_, 1):.1f} %) in the {len(both)} apps of both")
    won, lost = [], []
    for app in both:
        for name in a[app].keys() & b[app].keys():
            was, now = a[app][name][0] in GOOD, b[app][name][0] in GOOD
            if was != now: (won if now else lost).append((app, name, a[app][name] if now else b[app][name]))
    for word, some in (("LOST", lost), ("won", won)):
        print(f"\n{word}: {len(some)} functions in {len({x[0] for x in some})} apps")
        for app, n in collections.Counter(x[0] for x in some).most_common(): print(f"  {n:4} {app}: " + "; ".join(f"{name[:70]} ({v[0]})" for x, name, v in some if x == app)[:260])
    only = sorted(a.keys() ^ b.keys())
    if only: print(f"\nin one of the two only, not counted: {', '.join(only)}")
    return bool(lost)


def steady(*tags):
    runs = [kept(t) for t in tags]; both = set.intersection(*(set(r) for r in runs)); alike = total = 0; shaky = collections.Counter()
    for app in both:
        for name in set.intersection(*(set(r[app]) for r in runs)):
            if runs[0][app][name][2]: continue
            total += 1
            if len({r[app][name][0] in GOOD for r in runs}) == 1: alike += 1
            else: shaky[app] += 1
    print(f"{alike} of {total} functions ({100 * alike / max(total, 1):.1f} %) come out alike in {len(tags)} runs of {len(both)} apps; {total - alike} are luck")
    for app, n in shaky.most_common(15): print(f"  {n:4} {app}")


def unpack(tag):
    with tarfile.open(HERE / "results" / f"{tag}.tar.xz") as t:
        t.extractall(LAB / "farm/results", members=[m for m in t.getmembers() if m.name.endswith(".json") and not m.name.endswith("/run.json")], filter="data")


if __name__ == "__main__":
    what = {"pack": pack, "unpack": unpack, "compare": compare, "steady": steady}.get(sys.argv[1] if len(sys.argv) > 1 else "")
    sys.exit(what(*sys.argv[2:]) if what else __doc__)
