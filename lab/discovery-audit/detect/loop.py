#!/usr/bin/env python3
"""loop.py: every detector over the newest source and recordings, in one command. Leaves out what is known, false or repaired, and learns from what the testers say.

  loop.py run TREE WRITTEN --bugs FOLDER    runs all (about two minutes, the second time one), writes out/leads.json and out/leads.md, and says what is new and what is gone since the last run
  loop.py sample OUT.json [-n 20] [--only NAME]    draws leads by lot for somebody to judge, with their code
  loop.py judged FILE.json --by WHO    takes the judgements in ([{detector, key, verdict: yes|no|unsure, why}]) and says each detector's rate
  loop.py recall --bugs FOLDER    which bugs, found without the detectors, would they have found?
  loop.py file DETECTOR KEY SLUG --bugs FOLDER    writes one lead as a bug file in the shared format, for a person to finish

TREE     a folder with Darling's src (parallel/tools/combined-tree.sh, or tree/ of get_tree.sh)      WRITTEN  factory/objc/written/*.tar.xz unpacked, a folder each
A lead isn't a bug: read the code before filing. Order: apps that use it x the lowest rate that fits the detector's judged sample."""
import argparse, collections, importlib, json, random, re, sys, time
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent; OUT = HERE.parent / "out"
sys.path[:0] = [str(HERE), str(HERE / "detectors")]
import kit, verdicts


def load():
    for f in sorted((HERE / "detectors").glob("*.py")): importlib.import_module(f.stem)
    return kit.ALL


def weight(l): return l.get("count") or len(l["apps"])


def bugs_of(folder):
    out = {}
    for f in sorted(Path(folder).glob("*-*.md")):
        t = f.read_text()
        if not t.startswith("---"): continue
        head = dict(re.findall(r"^(\w+): *(.*)$", t.split("---")[1], re.M)); out[f.stem] = {"status": head.get("status", ""), "area": head.get("area", ""), "title": head.get("title", ""), "same": head.get("duplicates", ""), "text": t.split("## Test result")[0]}
    return out


def meets(l, bug):
    """Does the bug's text speak of the same thing? By name, else by place. The way it was met, or None."""
    t, key = bug["text"], l["key"]
    if m := re.match(r"([-+])\[(\w+) (.+)\]$", key):
        if key in t: return "method"
        s = m[3]; near = [x.start() for x in re.finditer(r"(?<![\w:])" + re.escape(s) + r"(?![\w:])", t)]
        if near and (":" in s or len(s) > 9) and re.search(rf"\b{m[2]}\b", t): return "method"
    elif re.match(r"\w+\.\w+$", key) and not key.startswith("com.") and re.search(rf"\b{re.escape(key.split('.')[0])}\b", t) and re.search(rf"\b{re.escape(key.split('.')[1])}\b", t): return "field"
    elif re.search(rf"(?<!\w){re.escape(key)}(?!\w)", t) and (len(key) > 7 or "_" in key): return "name"
    elif key.endswith("Notification") and re.search(rf"\b{re.escape(key.removesuffix('Notification').removesuffix('Did').replace('NSWorkspace', ''))}\b", t) and len(key) > 24: return "name"
    if ":" in l["place"]:
        path, line = l["place"].rsplit(":", 1); name = path.rsplit("/", 1)[1]
        for m in re.finditer(re.escape(name) + r"(?:`?:|`? line |`? \(line |`?,? | )(\d+)", t):
            if abs(int(m[1]) - int(line)) <= 6: return "place"
    return None


def run(a):
    import context
    t = time.time(); c = context.Context(a.tree, a.written); print(f"read {c.src.files} files, {len(c.src.live)} methods, {len(c.src.functions)} functions: {time.time() - t:.0f} s", flush=True)
    judged = {**verdicts.read(), **(verdicts.from_bugs(a.bugs) if a.bugs else {})}; bugs = bugs_of(a.bugs) if a.bugs else {}; keep = OUT / "leads.json"; before = json.loads(keep.read_text()) if keep.exists() else {"leads": []}
    old = {(l["detector"], l["key"]) for l in before["leads"]}; leads, table = [], []
    for name, d in load().items():
        t = time.time(); seen = set()
        try: rows = [l for l in d["find"](c) if not (l["key"] in seen or seen.add(l["key"]))]
        except Exception as e: print(f"  {name}: BROKEN {type(e).__name__}: {e}"); table.append({"detector": name, "broken": str(e)}); continue
        p, low, high, yes, no, un = verdicts.rate(judged, name)
        for l in rows:
            l.update(detector=name, weight=weight(l), state=(v := judged.get((name, l["key"]), {})).get("verdict", "open")); l["known"] = [s for s, b in bugs.items() if meets(l, b)]; l["score"] = round(l["weight"] * (low if yes + no else 0.25), 1); leads.append(l)
        table.append({"detector": name, "about": d["about"], "learned from": d["learned"], "leads": len(rows), "used by apps": sum(l["weight"] > 0 for l in rows), "known": sum(bool(l["known"]) for l in rows), "right": p, "at least": round(low, 2), "at most": round(high, 2), "judged": yes + no, "unsure": un, "seconds": round(time.time() - t, 1)})
    now = {(l["detector"], l["key"]) for l in leads}; gone = sorted(old - now); leads.sort(key=lambda l: (-l["score"], l["detector"], l["key"]))
    OUT.mkdir(exist_ok=True); KEEP = {"source": c.src.sign, "detectors": table, "gone": gone, "leads": leads}
    asleep = {r["detector"] for r in table if r.get("judged", 0) >= 6 and r["right"] <= 0.2}  # wrong four times in five: still run, still judged, not shown to anybody
    for r in table: r["asleep"] = r["detector"] in asleep
    keep.write_text(json.dumps(KEEP, indent=0, ensure_ascii=False) + "\n"); fresh = [l for l in leads if l["detector"] not in asleep and l["state"] == "open" and not l["known"] and l["weight"]]
    (OUT / "leads.md").write_text(page(table, fresh, gone)); show(table); print(f"{len(leads)} leads, {len(fresh)} of them open, unknown and used by apps; {len(now - old)} new since the last run, {len(gone)} gone (repaired, or the detector changed)")


def show(table):
    for r in table:
        if "broken" in r: continue
        print(f"  {r['detector']:24}{r['leads']:5} leads {r['used by apps']:4} used {r['known']:4} known  " + (f"right {r['right']:.0%} of {r['judged']} judged ({r['at least']:.0%} to {r['at most']:.0%})" if r["judged"] else "not judged yet") + ("  asleep: too often wrong" if r.get("asleep") else ""))


def page(table, fresh, gone):
    o = ["# Leads of the detectors", "", "Written by `detect/loop.py run`. A lead is a claim about the source that nobody has checked: read the code first. `right`: share of a judged sample that held.", "", "| Detector | Finds | Leads | Used by apps | Right | Judged |", "|---|---|---|---|---|---|"]
    o += [f"| `{r['detector']}` | {r.get('about', 'BROKEN: ' + r.get('broken', ''))} | {r.get('leads', '')} | {r.get('used by apps', '')} | " + (f"{r['right']:.0%} ({r['at least']:.0%} to {r['at most']:.0%})" if r.get("judged") else "?") + f" | {r.get('judged', '')} |" for r in table]
    o += ["", "## Open, in no bug file, most used first", "", "| Apps | Detector | What | Where |", "|---|---|---|---|"]; shown = collections.Counter()
    for l in fresh:
        shown[l["detector"]] += 1
        if shown[l["detector"]] <= 15: o.append(f"| {l['weight']} | {l['detector']} | `{l['key']}`: {l['what'].replace('|', '/')[:150]} | {l['place']} |")
    return "\n".join(o + (["", "## Gone since the last run", ""] + [f"- {d}: `{k}`" for d, k in gone[:80]] if gone else [])) + "\n"


def code(tree, written, l, lines=26):
    if ":" not in l["place"]: return ""
    path, n = l["place"].rsplit(":", 1); f = (Path(tree) if path.startswith("src/") else Path(written).parent) / path; t = f.read_text(errors="replace").splitlines(); n = int(n)
    return "\n".join(t[max(0, n - 9):n + lines])


def sample(a):
    d = json.loads((OUT / "leads.json").read_text()); judged = verdicts.read(); by = collections.defaultdict(list); dice = random.Random(a.seed); out = []
    for l in d["leads"]:
        if (not a.only or l["detector"] in a.only) and (l["detector"], l["key"]) not in judged: by[l["detector"]].append(l)
    for name, rows in sorted(by.items()):  # half by lot among those that apps use, half among all
        used = [l for l in rows if l["weight"]]; pick = dice.sample(used, min(len(used), a.n * 3 // 4)); rest = [l for l in rows if l not in pick]; pick += dice.sample(rest, min(len(rest), a.n - len(pick))); out += [{k: l[k] for k in ("detector", "key", "what", "place", "weight")} | {"code": code(a.tree, a.written, l) if a.tree else ""} for l in pick]
    Path(a.out).write_text(json.dumps(out, indent=1, ensure_ascii=False)); print(len(out), "leads for", len(by), "detectors")


def judged(a):
    verdicts.add([(r["detector"], r["key"], r["verdict"], a.by, r.get("why", "")) for r in json.loads(Path(a.file).read_text())], turn=a.round); v = verdicts.read()
    for name in sorted({d for d, _ in v}): p, low, high, yes, no, un = verdicts.rate(v, name); print(f"{name:24} {yes:3} right {no:3} false {un:3} unsure  " + (f"{p:.0%} ({low:.0%} to {high:.0%})" if p is not None else ""))


def recall(a):
    d = json.loads((OUT / "leads.json").read_text()); bugs = bugs_of(a.bugs); taught = {x["learned"] for x in load().values()}; rows = []
    for s, b in bugs.items():
        hits = [(l["detector"], l["key"], h) for l in d["leads"] if (h := meets(l, b))]; rows.append({"bug": s, "area": b["area"], "taught": s in taught, "hits": hits[:6]})
    (OUT / "recall.json").write_text(json.dumps(rows, indent=1, ensure_ascii=False) + "\n")
    for area in sorted({r["area"] for r in rows}):
        some = [r for r in rows if r["area"] == area and not r["taught"]]; print(f"{area:10} {sum(bool(r['hits']) for r in some)} of {len(some)} met (bugs that taught a detector left out)")


def file(a):
    d = json.loads((OUT / "leads.json").read_text()); l = next(l for l in d["leads"] if l["detector"] == a.detector and l["key"] == a.key); t = Path(a.bugs) / f"discovery-{a.slug}.md"
    if t.exists(): sys.exit(f"{t} is there already")
    t.write_text(f"---\ntitle: TITLE\narea: discovery\nstatus: new\ncertainty: measured\napps: {l['weight']}\nfunctions: \ncounted: upper bound: surveyed or recorded apps that use it\nneeds: NEEDS\nduplicates:\n---\n\n## Expected\nEXPECTED\n\n## Actual\n{l['what']}\n`{l['place']}`\n\n## Evidence\nDetector: `{a.detector}`, `{a.key}`\n\n## Reproduce\nSTEPS\n\n## Affected\n{', '.join(l['apps'][:12])}\n\n## Suggested repair\nREPAIR\n\n## Test result\n"); print(t)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); s = p.add_subparsers(dest="do", required=True)
    q = s.add_parser("run"); q.add_argument("tree"); q.add_argument("written"); q.add_argument("--bugs"); q.set_defaults(f=run)
    q = s.add_parser("sample"); q.add_argument("out"); q.add_argument("-n", type=int, default=20); q.add_argument("--only", nargs="*"); q.add_argument("--seed", type=int, default=1); q.add_argument("--tree"); q.add_argument("--written"); q.set_defaults(f=sample)
    q = s.add_parser("judged"); q.add_argument("file"); q.add_argument("--by", required=True); q.add_argument("--round", type=int, default=1); q.set_defaults(f=judged)
    q = s.add_parser("recall"); q.add_argument("--bugs", required=True); q.set_defaults(f=recall)
    q = s.add_parser("file"); q.add_argument("detector"); q.add_argument("key"); q.add_argument("slug"); q.add_argument("--bugs", required=True); q.set_defaults(f=file)
    a = p.parse_args(); a.f(a)


if __name__ == "__main__": main()
