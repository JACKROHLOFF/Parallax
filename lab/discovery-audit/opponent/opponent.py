#!/usr/bin/env python3
"""opponent.py: what does the count of working functions count as right for the wrong reason? It takes a kept run and argues against each function that counts.

    opponent.py DARLING_DEV TAG [--apps FILE] [--json OUT]     DARLING_DEV: lab of the source whose farm/functions.py counts; TAG: farm/results/TAG.tar.xz there

It counts nothing anew: functions.py gives the verdicts, and each "same" or "quiet on macOS" is put into the first of these that fits:
  silent on both   nothing that counts happened on macOS, and nothing here. functions.py leaves these out of its share ("functions that do something on macOS"), so they lift no number; but nobody judges them either: a dead button gets the same mark
  silent on macOS  nothing that counts happened on macOS, something did here: unknown, not right
  beside it lost   what counts is the same, but macOS also noted a setting, an undo, a title or a menu's state, and here it isn't there (functions.py notes these and doesn't count them)
  anything passes  what another function of the same app did here would have been taken for it too (at least half of the others): the check can't tell this one from its neighbours, e.g. "a window closes"
  shown            the rest: something happened that only this function does
TAG "mac": the recordings are held against themselves, so nothing is wrong and what comes out is the ruler's own weakness: how much it can't see, and how often one function would do for another.
Blind recordings stay closed (against.py leaves them out)."""
import argparse, collections, json, os, sys, tarfile, tempfile
from pathlib import Path

LOST = {"setting", "undo", "title", "menu on", "menu off", "menu says"}


def judge(F, there, here, lines):
    mac = {F.name_of(f): f for f in F.functions(there)}; ours = {f["name"]: f for f in F.functions(here)}; did = {n: F.facts(f)[0] for n, f in ours.items()}; out = []
    def passes(want, got): part, lost = F.share(want, got); return part >= 0.8 and not any(k in F.ESSENTIAL for k, _ in lost)
    for l in lines:
        if l["verdict"] not in F.GOOD: continue
        row = {"name": l["name"], "verdict": l["verdict"], "how": l["how"]}; f, g = mac.get(l["name"]), ours.get(l.get("ours"))
        if l["how"] == "eye": out.append({**row, "is": "by eye"}); continue
        if not f or not g: out.append({**row, "is": "unknown"}); continue
        (want, beside), (got, near) = F.facts(f), F.facts(g)
        if not want: out.append({**row, "is": "silent on macOS" if got else "silent on both", "beside": sorted(x for x in beside if x[0] in LOST)}); continue
        kinds = {k for k, _ in near}; lost = sorted(x for x in beside if x[0] in LOST and (x not in near if x[0] == "setting" else x[0] not in kinds))
        others = [v for n, v in did.items() if n != g["name"]]; same = sum(passes(want, v) for v in others)
        row["wrong ones that pass"] = [same, len(others)]
        out.append({**row, "is": "beside it lost" if lost else "anything passes" if others and same * 2 >= len(others) else "shown", "lost": lost})
    return out


def planted(F, mac, lines):
    """The recordings of macOS as if they were Darling's, with one kind of fact taken away everywhere: how many functions noted it, and for how many of them the verdict changes"""
    out = {}
    for kind in ("setting", "undo", "title", "menu on", "menu off", "menu says", "-", "mark", "value", "says", "copied", "outside", "window"):
        noted = changed = 0
        for app, there in mac.items():
            with_it = {F.name_of(f) for f in F.functions(there) if any(d[0] == {"says": "text", "window": "window comes"}.get(kind, kind) for d in f.get("did") or [])}
            if not with_it: continue
            here = json.loads(json.dumps(there))
            for f in F.functions(here): f["did"] = [d for d in f.get("did") or [] if d[0] != {"says": "text", "window": "window comes"}.get(kind, kind)]
            before = {l["name"]: l["verdict"] for l in lines[app]}
            for l in F.compare(there, here):
                if l["name"] in with_it and before.get(l["name"]) == "same": noted += 1; changed += l["verdict"] != "same"
        out[kind] = {"functions that did it": noted, "noticed when it is gone": changed}
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument("dev", type=Path); p.add_argument("tag"); p.add_argument("--apps", type=Path); p.add_argument("--json", type=Path); a = p.parse_args()
    with tempfile.TemporaryDirectory() as lab:
        folder = Path(lab) / "farm/results"; folder.mkdir(parents=True)
        if a.tag != "mac":
          with tarfile.open(a.dev / f"farm/results/{a.tag}.tar.xz") as t: t.extractall(folder, filter="data")
          (folder / a.tag / "run.json").unlink(missing_ok=True)
        os.environ["LAB"] = lab; sys.path[:0] = [str(a.dev / "farm")]; sys.dont_write_bytecode = True
        import functions as F
        apps = tuple(a.apps.read_text().split()) if a.apps else ()
        if a.tag == "mac": mac = {k: v for k, v in F.against.genuine().items() if F.functions(v) and (not apps or k in apps)}; looked = mac; lines = {k: F.compare(v, v) for k, v in mac.items()}
        else: mac, lines, looked = F.table(a.tag, apps)
    rows = {app: judge(F, mac[app], looked[app], some) for app, some in lines.items()}
    every = [r for some in rows.values() for r in some]; n = sum(len(x) for x in lines.values()); reached = sum(l["verdict"] != "not reached" for x in lines.values() for l in x); c = collections.Counter(r["is"] for r in every)
    lost = collections.Counter(x[0] for r in every for x in r.get("lost") or []); passed = [r["wrong ones that pass"] for r in every if "wrong ones that pass" in r]
    says = {"tag": a.tag, "apps": len(rows), "functions": n, "looked at": reached, "counted right": len(every), "of them": dict(c.most_common()), "lost beside it": dict(lost.most_common()),
            "chance that a wrong function passes": round(sum(x / y for x, y in passed if y) / max(1, sum(1 for _, y in passed if y)), 3), "verdicts": dict(collections.Counter(l["verdict"] for x in lines.values() for l in x).most_common())}
    if a.tag == "mac": says["taken away on purpose"] = planted(F, mac, lines)
    print(json.dumps(says, indent=1))
    if a.json: a.json.write_text(json.dumps({**says, "rows": rows}, indent=0, ensure_ascii=False) + "\n")


if __name__ == "__main__": main()
