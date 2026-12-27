#!/usr/bin/env python3
"""during.py: in which order do things happen? What the system calls in an app while a call into the system is still running, on genuine macOS and in Darling.
All other tools compare answers. An answer can be right and come at the wrong moment: Darling told an app "you are active now" inside the call that asks for it, macOS tells it later, from the event loop. A program in Java (AGI)
was still building the object that heard it, and ended. Nothing in the answers shows that.

  during.py learn                        reads all open recordings of macOS once: during.json.xz (lists in BLIND are never opened)
  during.py ask METHOD [HEARD]           what macOS calls in apps while METHOD (selector, or part of "Class selector") runs, in how many apps; HEARD: only this method of the app, and when it comes instead
  during.py otherwise RESULTS [N]        what Darling calls inside of a system's call and macOS never did, though it had the occasion in N apps or more (3): too early. And what macOS says inside, and Darling not: too late or never
"""
import collections, concurrent.futures, glob, json, lzma, os, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent; DEV = HERE.parent.parent; sys.path[:0] = [str(HERE), str(DEV / "seam")]; sys.dont_write_bytecode = True
import seam
SYSTEM = re.compile(r"(NS|CA|WK|UI|CL|AV|SK|MTK|SC|MK|CN|EK|UN|PDF|QL)[A-Z][A-Za-z0-9]*$"); STORE = HERE / "during.json.xz"; LAB = Path(os.environ.get("LAB", "/srv/lab"))


def lines(path):
    with lzma.open(path, "rt", encoding="utf-8", errors="replace") as f: yield from (seam.WHICH.sub("", x.rstrip("\n")).split("\t") for x in f)  # which object it was says nothing here


def one(path):
    """{"asked": methods of the system it called, "heard": its own methods that the system called, "within": [[asked, heard]]}. The innermost system's call that is still open on the same thread counts: that is who said it"""
    parents, open_, asked, heard, within = {}, collections.defaultdict(list), set(), set(), set()
    def public(c):
        plus = "+" if c.startswith("+") else ""; c = c.replace("super ", "").lstrip("+").split("NSKVONotifying_")[-1]
        return plus + next((k for k in [c, *parents.get(c, [])] if SYSTEM.match(k)), c)
    try:
        for x in lines(path):
            if x[0] == "R": open_.clear()  # started again
            elif x[0] == "K" and len(x) > 1: parents[x[1]] = x[2:]
            elif x[0] in "mfc" and len(x) > (4 if x[0] == "f" else 5):
                name = x[4] if x[0] == "f" else x[5] if x[0] == "c" else f"{public(x[4])} {x[5]}"; stack = open_[x[2]]
                if x[0] == "c":
                    heard.add(name)
                    if stack and stack[-1][1] != "c": within.add((stack[-1][2], name))
                else: asked.add(name)
                stack.append((x[1], x[0], name))
            elif x[0] == "=" and len(x) > 1:
                for stack in open_.values():
                    at = next((i for i in range(len(stack) - 1, -1, -1) if stack[i][0] == x[1]), None)
                    if at is not None: del stack[at:]; break  # what lay above it was left by an exception
    except (EOFError, lzma.LZMAError): pass
    return {"asked": sorted(asked), "heard": sorted(heard), "within": sorted(within)}


def learn():
    import experiment
    there = experiment.recordings(); names = {}; number = lambda n: names.setdefault(n, len(names)); out = {}
    with concurrent.futures.ProcessPoolExecutor(3) as pool:
        for app, r in zip(there, pool.map(one, map(str, there.values()), chunksize=4)): out[app] = [[number(n) for n in r["asked"]], [number(n) for n in r["heard"]], [[number(a), number(b)] for a, b in r["within"]]]
    STORE.write_bytes(lzma.compress(json.dumps({"names": list(names), "apps": out}, separators=(",", ":")).encode(), preset=9)); print(len(out), "recordings,", len(names), f"names, {STORE.stat().st_size / 1e6:.1f} MB")


def known():
    d = json.loads(lzma.decompress(STORE.read_bytes())); n = d["names"]
    return {a: ({n[i] for i in q}, {n[i] for i in h}, {(n[i], n[j]) for i, j in w}) for a, (q, h, w) in d["apps"].items()}


def ask(method, only=None):
    apps = known(); names = {m for q, _, _ in apps.values() for m in q if m == method or m.split(" ")[-1] == method or " " in method and method in m}
    for m in sorted(names):
        had = [a for a, (q, _, _) in apps.items() if m in q]; inside = collections.Counter(h for a in had for o, h in apps[a][2] if o == m)
        print(f"{m}: called by {len(had)} apps")
        for h, n in inside.most_common(25 if not only else None):
            if not only or h == only: print(f"   {n:4} apps hear {h} inside of it")
        if only:
            later = [a for a in had if only in apps[a][1] and (m, only) not in apps[a][2]]; print(f"   {len(later):4} apps call it and hear {only} at other times only: " + ", ".join(f"{k or 'from the event loop or from nowhere known'} ({n})" for k, n in collections.Counter(next((o for o, h in apps[a][2] if h == only), "") for a in later).most_common(6)))


def tables():
    calls, hears, nested = (collections.defaultdict(set) for _ in range(3))
    for a, (q, h, w) in known().items():
        for m in q: calls[m].add(a)
        for m in h: hears[m].add(a)
        for p in w: nested[p].add(a)
    return calls, hears, nested


def moments(path, least=3, t=None):
    """([(call, what was heard inside of it, apps with the occasion on macOS)], [the same for what macOS says inside and this recording at another time]) for one recording made in Darling. It needs none of this app from macOS"""
    calls, hears, nested = t or tables(); r = one(path); inside = {tuple(p) for p in r["within"]}; asked, heard = set(r["asked"]), set(r["heard"]); had = lambda o, h: calls.get(o, set()) & hears.get(h, set())
    early = [(o, h, len(had(o, h))) for o, h in inside if not nested.get((o, h)) and len(had(o, h)) >= least]
    late = [(o, h, len(who)) for (o, h), who in nested.items() if o in asked and h in heard and (o, h) not in inside and len(who) >= least and len(who) >= .8 * len(had(o, h))]
    return sorted(early, key=lambda x: -x[2]), sorted(late, key=lambda x: -x[2])


def otherwise(results, least=3):
    t = tables(); files = sorted(glob.glob(f"{results if '/' in results else LAB / 'farm/results' / results}/*.seam.txt.xz")); found = [collections.defaultdict(list), collections.defaultdict(list)]
    for f in files:
        for table, rows in zip(found, moments(f, least, t)):
            for o, h, n in rows: table[o, h, n].append(os.path.basename(f).split(".")[0])
    for title, table in zip(("TOO EARLY: Darling says it inside of the call, macOS never", "LATER HERE: macOS says it inside of the call, Darling at another time"), found):
        print(title)
        for (o, h, n), who in sorted(table.items(), key=lambda x: (-len(x[1]), -x[0][2])): print(f"  {len(who):3} apps here, {n:3} on macOS   {o}  ->  {h}   ({', '.join(who[:3])})")
    print(len(files), "recordings of Darling")


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["learn"]: learn()
    elif a and a[0] == "ask" and len(a) in (2, 3): ask(*a[1:])
    elif a and a[0] == "otherwise" and len(a) in (2, 3): otherwise(a[1], *(int(x) for x in a[2:]))
    else: sys.exit(__doc__)
