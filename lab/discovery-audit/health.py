#!/usr/bin/env python3
"""health.py: do the measuring instruments themselves still work? Run it before any number is believed or committed (a few seconds; nothing of Darling needed).

    health.py [--json OUT] [--allow NAME,...]     each check says ok or broken; ends with 1 if one that isn't allowed is broken

Every check here stands for a silence that once looked like a result: a recorder whose list wasn't on the machine wrote no C functions and said nothing, a newer recording lay hidden behind an older one, a baseline couldn't be read by the
command that compares with it. A new one is a function here that gives (fine?, what it saw)."""
import argparse, collections, io, json, os, re, subprocess, sys, tarfile, tempfile
from pathlib import Path

os.environ.setdefault("LAB", "/nonexistent")
from common import DEV, recordings, seams, text
sys.path[:0] = [str(DEV / "farm"), str(DEV / "seam")]
import functions as fn


def packs(P):
    """The recording that farm/against.py uses knows as much as the best one"""
    best = {}
    for some in P.values():
        for app, seen in some.items():
            if not seen.get("trouble"): best[app] = max(best.get(app, 0), len(fn.functions(seen)))
    with tempfile.TemporaryDirectory() as t:  # the real genuine(), over these recordings only: it would open the blind lists too
        Path(t, "reference").mkdir(); Path(t, "reference/BLIND").write_text("")
        for pack, some in P.items():
            with tarfile.open(Path(t, "reference", f"{pack}.tar.xz"), "w:xz", preset=0) as out:
                for app, seen in some.items(): data = json.dumps(seen).encode(); i = tarfile.TarInfo(f"{app}.json"); i.size = len(data); out.addfile(i, io.BytesIO(data))
        was, fn.against.HERE = fn.against.HERE, Path(t); env = os.environ.pop("REFERENCE", None)
        try: used = fn.against.genuine()
        finally:
            fn.against.HERE = was
            if env: os.environ["REFERENCE"] = env
    worse = {a: n - len(fn.functions(used.get(a, {}))) for a, n in best.items() if len(fn.functions(used.get(a, {}))) < n}
    return not worse, f"{len(worse)} apps lose {sum(worse.values())} recorded functions behind another file"


def kinds_of(record): return collections.Counter(re.findall(r"^([mcfw])\t", record, re.M))


def border_c(P):
    """The border recordings hold calls of C functions, which the recorder was built to write down"""
    kinds = collections.Counter()
    for _, _, p in seams()[::3]: kinds.update(kinds_of(text(p)))  # every third recording: a second instead of ten; api_coverage.py reads all
    return bool(kinds["m"] and kinds["f"] + kinds["w"]), f"every third recording: {kinds['m']} messages, {kinds['c']} calls into the app, {kinds['f'] + kinds['w']} C functions"


def usable(P):
    """At least four of five drawn apps have a usable recording in each list"""
    share = {pack: sum(not s.get("trouble") for s in some.values()) / len(some) for pack, some in P.items() if pack.startswith("unseen")}
    return all(x >= 0.8 for x in share.values()), "; ".join(f"{k} {100 * v:.0f} %" for k, v in share.items())


def places(P):
    """Elements have places of their own, not their window's"""
    out = {}
    for pack, some in P.items():
        n = own = 0
        for s in some.values():
            for w in ((s.get("use") or {}).get("tree") or s.get("tree") or {}).get("windows", []):
                for e in w.get("in", []): n += 1; own += e.get("at") != w["at"]
        if n: out[pack] = own / n
    return all(x > 0.9 for x in out.values()), "; ".join(f"{k} {100 * v:.0f} % of their own" for k, v in out.items())


def itself(P):
    """functions.py gives macOS held against itself 100 %"""
    count = collections.Counter(l["verdict"] for some in P.values() for s in some.values() if fn.functions(s) for l in fn.compare(s, s))
    bad = sum(n for v, n in count.items() if v not in fn.GOOD)
    return not bad, f"{bad} of {sum(count.values())} functions differ from themselves"


def baseline(P):
    """compat/regressions.py can read the table that is committed for it"""
    t = str(DEV / "compat/results-x86_64.tsv")
    r = subprocess.run([sys.executable, "-B", str(DEV / "compat/regressions.py"), "x86_64", t, t], capture_output=True, text=True)
    return r.returncode == 0, (r.stderr.strip().splitlines() or ["reads it"])[-1].replace(str(DEV) + "/", "")[:200]


def whole_records(P):
    """Saved results aren't cut off: as many apps listed as the first line says"""
    bad = []
    for f in sorted((DEV / "farm/results").glob("functions-*.txt")):
        s = f.read_text(errors="replace"); said = re.search(r": (\d+) apps", s); rows = len(re.findall(r"^  \S+\s+\d+ of\s+\d+", s, re.M))
        if said and rows != int(said[1]): bad.append(f"{f.name}: {rows} of {said[1]} apps")
    return not bad, "; ".join(bad) or "whole"


def explored_runs(P):
    """A run in Darling with the explorer in it is in the repository, so that the one number can be computed again"""
    good = []
    for f in sorted((DEV / "farm/results").glob("*.tar.xz")):
        with tarfile.open(f) as t:
            if any(b'"explored"' in t.extractfile(m).read() for m in t if m.name.endswith(".json")): good.append(f.name)
    return bool(good), ", ".join(good) or "none: 20.3 % and 21.0 % can't be computed again from the repository"


CHECKS = [packs, border_c, usable, places, itself, baseline, whole_records, explored_runs]


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--json"); p.add_argument("--allow", default=""); a = p.parse_args(); allow = set(filter(None, a.allow.split(",")))
    P, out = recordings(), []
    for check in CHECKS:
        try: fine, saw = check(P)
        except Exception as e: fine, saw = False, f"the check itself failed: {type(e).__name__}: {e}"
        out.append({"check": check.__name__, "asks": check.__doc__, "ok": fine, "saw": saw})
        print(f"{'ok    ' if fine else 'known ' if check.__name__ in allow else 'BROKEN'}  {check.__name__:14} {check.__doc__}\n{'':24}{saw}")
    if a.json: open(a.json, "w").write(json.dumps(out, indent=1, ensure_ascii=False) + "\n")
    return int(any(not o["ok"] and o["check"] not in allow for o in out))


if __name__ == "__main__": sys.exit(main())
