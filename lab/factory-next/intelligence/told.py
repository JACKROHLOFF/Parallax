#!/usr/bin/env python3
"""told.py: what the system tells apps (the calls into their own methods: delegates, overrides, actions, notifications), in Darling and on genuine macOS.
seam.py and norms.py compare the answers that apps get. What the system says of itself, and with which values, nobody compared: a toolbar asked every app for its items "not to be inserted", and FSNotes heard it.

  told.py learn                    reads all open recordings of macOS once: told.json.xz {selector: {position: {value: apps}}} (values that mean the same in every app: numbers, nil, kinds of objects)
  told.py otherwise RESULTS [N]    values that Darling passes and macOS never did to any app, by the number of apps that got them. Needs no recording of the app itself, so it works for strangers
  told.py never SOURCE RESULTS...  what no app ever hears here and apps do hear on macOS in a step taken here too, by the number of apps that hear it there, and the places in Darling's source that would say it.
                                   "nowhere": Darling can't say it at all. A certain fault, found without looking into any app
  told.py silent RESULTS [N]       what an app hears on macOS in the same step and never here, in any step: by selector, with the number of apps, and how many apps do hear it here

Only calls that begin in the system count: the recorder writes those that cross the border into the app."""
import collections, concurrent.futures, glob, json, lzma, os, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent; DEV = HERE.parent.parent; sys.path[:0] = [str(HERE), str(DEV / "seam"), str(DEV / "farm")]; sys.dont_write_bytecode = True
import experiment, seam
STORE = HERE / "told.json.xz"; LAB = Path(os.environ.get("LAB", "/srv/lab"))
NUMBER = re.compile(r"-?\d+(?:\.0+)?$")


def kind(v, r):
    """A value, as far as it means the same in every app: small numbers and nil as they are, objects by their public class; None if it says nothing"""
    if v in ("nil", "void"): return "nil"
    if NUMBER.match(v): n = float(v); return str(int(n)) if abs(n) < 100000 and n == int(n) else None
    if m := re.match(r"<([^<>]*)>$", v): c = re.sub(r"^NSEvent_\w+", "NSEvent", r.public(m[1].split("NSKVONotifying_")[-1])); return f"<{c}>" if re.match(r"(NS|CA|WK|UI)[A-Z]", c) else "<own>"
    if v.startswith("notification "): return v.split(",")[0]
    return None


def selectors(r):
    for c in r.calls:
        if c.kind == "c" and c.values is not None: yield c


def one(path):
    out = {}
    try: r = seam.Record(path)
    except (EOFError, lzma.LZMAError): return {}
    for c in selectors(r):
        for i, v in enumerate(c.values):
            if k := kind(v, r): out.setdefault(c.name, {}).setdefault(str(i), {})[k] = 1
        out.setdefault(c.name, {})
    return out


def learn():
    rec = experiment.recordings(); all_ = {}
    with concurrent.futures.ProcessPoolExecutor(3) as pool:
        for app, said in zip(rec, pool.map(one, map(str, rec.values()), chunksize=4)):
            for sel, pos in said.items():
                e = all_.setdefault(sel, {"apps": 0, "at": {}}); e["apps"] += 1
                for i, vs in pos.items():
                    for v in vs: d = e["at"].setdefault(i, {}); d[v] = d.get(v, 0) + 1
    all_ = {s: e for s, e in all_.items() if e["apps"] >= 2}
    STORE.write_bytes(lzma.compress(json.dumps(all_, sort_keys=True).encode(), preset=9)); print(len(rec), "recordings,", len(all_), "methods that the system calls in two or more apps")


def runs(results): return {os.path.basename(p).split(".")[0]: p for p in sorted(glob.glob(f"{results if '/' in results else LAB / 'farm/results' / results}/*.seam.txt.xz"))}


def otherwise(results, most=40, quiet=False):
    known = json.loads(lzma.decompress(STORE.read_bytes())); found = collections.defaultdict(lambda: collections.defaultdict(set)); got = collections.defaultdict(set)
    R = runs(results)
    with concurrent.futures.ProcessPoolExecutor(3) as pool:
        for app, said in zip(R, pool.map(one, R.values(), chunksize=2)):
            for sel, pos in said.items():
                e = known.get(sel)
                if not e or e["apps"] < 3: continue
                for i, vs in pos.items():
                    mac = e["at"].get(i) or {}
                    if not mac or len(mac) > 8: continue  # many values: no rule
                    got[sel, i].add(app)
                    for v in vs:
                        if v not in mac: found[sel, i][v].add(app)
    rows = sorted(((len({a for x in vs.values() for a in x}), sel, i, vs) for (sel, i), vs in found.items()), key=lambda r: (-r[0], r[1]))
    if not quiet:
        print(f"{len(R)} apps; {len(rows)} places where Darling passes what macOS never did")
        for n, sel, i, vs in rows[:most]:
            e = known[sel]; mac = sorted(e["at"][i].items(), key=lambda x: -x[1])
            print(f"{n:3} of {len(got[sel, i])} apps  {sel} value {int(i) + 1}\n        macOS   {', '.join(f'{v} ({k})' for v, k in mac[:6])}\n        Darling {', '.join(f'{v} ({len(a)}: {sorted(a)[0]})' for v, a in sorted(vs.items(), key=lambda x: -len(x[1]))[:4])}")
    return rows


def heard(path):
    """{step: {(class, selector)}} of one recording; steps without the private names of actions, and without spaces at the end of a name"""
    out = collections.defaultdict(set)
    try: r = seam.Record(path)
    except (EOFError, lzma.LZMAError): return {}
    for c in selectors(r): out[re.sub(r"\s+'", "'", re.sub(r" \[[^\]\[]*\]", "", c.part))].add((c.who.lstrip("-+"), c.name))
    return dict(out)


def silent(results, most=60):
    R, M = runs(results), experiment.recordings(); lost, does, where, steps = collections.defaultdict(set), collections.defaultdict(set), {}, collections.defaultdict(int)
    both = [a for a in R if a in M]
    with concurrent.futures.ProcessPoolExecutor(3) as pool:
        for a, here, mac in zip(both, pool.map(heard, [R[a] for a in both]), pool.map(heard, [str(M[a]) for a in both])):
            ever = set().union(*here.values()) if here else set(); also = {s for _, s in ever}
            for s in also: does[s].add(a)
            for part, calls in mac.items():
                if part not in here: continue  # not tried here: says nothing
                for who, s in calls - ever:
                    lost[s].add(a); where.setdefault((s, a), (who, part)); steps[s] += 1
    rows = sorted(((len(v), s, v) for s, v in lost.items()), key=lambda r: (-r[0], r[1]))
    print(f"{len(both)} apps on both; {len(rows)} methods that some app hears on macOS in a step taken here too, and never here")
    for n, s, v in rows[:most]:
        a = sorted(v)[0]; print(f"{n:3} apps never, {len(does[s] - v):3} do  {s}\n        {', '.join(sorted(v)[:7])}   e.g. {where[s, a][0]} in {where[s, a][1][-90:] or 'the start'!r}")
    return rows


def said_in(source, names):
    """{selector: places where Darling's source sends or names it, other than defining it}"""
    out, first = collections.defaultdict(list), collections.defaultdict(set)
    for s in names: first[s.split(":")[0]].add(s)
    word = re.compile(r"[A-Za-z_]\w*")
    for d in ("external/cocotron", "external/foundation/src", "external/corefoundation", "frameworks", "private-frameworks"):
        for f in (Path(source) / "src" / d).rglob("*"):
            if f.suffix not in (".m", ".mm", ".c", ".swift") or "/test" in str(f): continue
            text = f.read_text(errors="replace")
            if not (first.keys() & set(word.findall(text))): continue
            for n, line in enumerate(text.split("\n"), 1):
                if re.match(r"\s*(?:[-+]\s*\(|//|\*|/\*|@dynamic|@synthesize)", line): continue
                for w in set(word.findall(line)) & first.keys():
                    for s in first[w]:
                        if re.search(rf"@selector\({re.escape(s)}\)", line) or re.search(rf"[\]\w)]\s+{re.escape(w)}{':' if ':' in s else chr(92) + 's*[];]'}", line) or re.search(rf"\.{re.escape(w)}\b", line) and ":" not in s: out[s].append(f"{f.relative_to(Path(source) / 'src')}:{n}")
    return out


def never(source, *results):
    known = json.loads(lzma.decompress(STORE.read_bytes())); M = experiment.recordings(); lost, does, where = collections.defaultdict(set), collections.defaultdict(set), {}
    for res in results:
        R = runs(res)
        with concurrent.futures.ProcessPoolExecutor(3) as pool:
            for a, here in zip(R, pool.map(heard, R.values())):
                for _, s in set().union(*here.values()) if here else (): does[s].add(a)
                if a not in M: continue
                for part, calls in heard(str(M[a])).items():
                    if part in here:
                        for who, s in calls: lost[s].add(a); where.setdefault(s, (who, part, a))
    gone = {s: v for s, v in lost.items() if s not in does and not s.startswith("_") and known.get(s, {}).get("apps", 0) >= 3}
    said = said_in(source, gone); rows = sorted(gone, key=lambda s: (bool(said.get(s)), -known[s]["apps"]))
    print(f"{len(gone)} methods that apps hear on macOS and no app ever here; {sum(s not in said for s in gone)} of them Darling says nowhere in its source")
    for s in rows: print(f"{known[s]['apps']:4} apps on macOS, {len(gone[s])} here  {s:55} {'NOWHERE' if s not in said else ', '.join(said[s][:2])}   e.g. {where[s][2]}: {where[s][0]}")
    return rows


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["learn"]: learn()
    elif len(a) >= 3 and a[0] == "never": never(*a[1:])
    elif len(a) >= 2 and a[0] in ("otherwise", "silent"): globals()[a[0]](a[1], *(int(x) for x in a[2:3]))
    else: sys.exit(__doc__)
