#!/usr/bin/env python3
"""protocols.py: from recordings of real apps on macOS, programs that say what the system calls back inside a message, on whom, and with what: "in -[NSWindow setToolbar:], ask <argument 1>.delegate toolbarDefaultItemIdentifiers:(argument 1)".
A program is found by looking for a way along the ties between objects (world.py) that leads from what the message holds to who was called, the same way in many apps.

  protocols.py mine            learns from the work part, writes learned/protocols.json
  protocols.py test [far]      lays them on apps that they weren't learned from: how many of macOS's callbacks they foretell (receiver, selector, arguments), and how many they foretell wrongly
  protocols.py show WORD"""
import collections, json, os, re, sys
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent; sys.path[:0] = [str(HERE)]; sys.dont_write_bytecode = True
import api, traces
from world import World, node, text

LEARNED = HERE.parent / "learned"; AMBIENT = {"run", "sendEvent:", "nextEventMatchingMask:untilDate:inMode:dequeue:", "runModalForWindow:", "runModal", "runModalSession:", "runMode:beforeDate:", "runUntilDate:"}


def key(t, e):
    chain = [c for c in t.chain(e.cls)]; plus = "+" if e.cls[:1] == "+" else "-"; return f"{plus}[{api.declares(chain, e.sel, plus)} {e.sel}]"


def sources(e, old):
    out = [("self", e.who)] if e.who else []
    out += [(f"arg{i + 1}", n) for i, a in enumerate(e.args) for n in {node(a), text(a)} - {None}]
    out += [(f"was.{s}", o) for s, o in old.items() if o is not None]
    return out


def ways(world, srcs, want, deep=2):
    """The ways from what the message holds to one node, the shortest first. A step that is taken again and again is written once with a star"""
    found = [name for name, n in srcs if n == want]
    if found: return found
    seen = {}; edge = []
    for name, n in srcs:
        if isinstance(n, tuple) and n[0] == "cls": continue
        for h, m in world.hops(n):
            w = f"{name}{h}"
            if m == want: found.append(w)
            elif (m, h) not in seen and len(edge) < 400: seen[m, h] = 1; edge.append((w, h, m))
    if found or deep < 2: return found
    for w, h, n in edge:
        if isinstance(n, tuple): continue
        for h2, m in world.hops(n):
            if m == want: found.append(w + ("*" if h2 == h else h2))
    if found: return found
    # the same step any number of times: up or down a tree
    for h in {h for _, h, _ in edge if h[0] in ".^"}:
        front = [(w, n) for w, h1, n in edge if h1 == h]; been = set()
        for _ in range(12):
            nxt = []
            for w, n in front:
                if n in been or isinstance(n, tuple): continue
                been.add(n)
                for h2, m in world.hops(n):
                    if h2 != h: continue
                    if m == want: return [w + "*"]
                    nxt.append((w, m))
            front = nxt[:200]
            if not front: break
    return found


def value(world, srcs, e, c, a, selfnode):
    """How one argument of a callback can be said: a thing that the message holds, one step from it, or always the same"""
    out = []; n = node(a)
    if a[0] in ("nil", "num", "void"): out.append("=" + (a[0] if a[0] != "num" else f"{a[1]:g}"))
    if n is not None:
        if n == selfnode: out.append("receiver")
        out += ways(world, srcs, n, 1)
        for h, m in world.hops(selfnode)[:80] if selfnode and not isinstance(selfnode, tuple) else ():
            if m == n: out.append("receiver" + h)
    if (t := text(a)): out.append(("notification " if a[1].startswith("notif") else "=") + '"' + t[1] + '"')
    for i, b in enumerate(e.args):
        if a == b and a[0] in ("num", "other"): out.append(f"arg{i + 1}")
    if a[0] == "other" and not out: out.append("?" + a[1][:12])
    if a[0] == "obj" and not out: out.append("a " + a[1])
    if a[0] == "str" and not out: out.append("some " + a[1][:8])
    return out


def look(job):
    app, path = job; t = traces.Trace(path); traces._memo.clear()
    if not t.numbered: return app, None
    got, blind, total = defaultdict(list), Counter(), Counter()
    def visit(w, e, old):
        if e.sel in AMBIENT or e.sup and False: return
        cs = [c for c in e.kids if c.k == "c"]
        if not cs: return
        srcs = sources(e, old); k = key(t, e)
        for c in cs:
            total[k] += 1; want = c.who or ("cls", c.cls[1:]); ws = ways(w, srcs, want)
            sel = [x for x in ways(w, srcs + ([("receiver", want)] if want else []), ("sel", c.sel), 1)] or [c.sel]
            if not ws: blind[k, c.sel] += 1; continue
            got[k, sel[0] if sel[0] != c.sel else c.sel].append((c.sel, ws[:12], [value(w, srcs, e, c, a, want) for a in c.args]))
    World(t).run(visit)
    return app, {k: v for k, v in got.items()}, blind, total


def mine():
    fs = traces.files("work"); rules = defaultdict(lambda: {"apps": set(), "n": 0, "ways": defaultdict(set), "args": None, "sels": Counter()}); blind, total = Counter(), Counter(); apps = 0
    with ProcessPoolExecutor(4) as pool:
        for r in pool.map(look, fs.items(), chunksize=2):
            if r[1] is None: continue
            app, got, b, tt = r; apps += 1; blind += b; total += tt
            for (k, s), cs in got.items():
                rule = rules[k, s]; rule["apps"].add(app); rule["n"] += len(cs)
                for sel, ws, args in cs:
                    rule["sels"][sel] += 1
                    for w in ws: rule["ways"][w].add(app)
                    if rule["args"] is None: rule["args"] = [defaultdict(set) for _ in args]
                    if len(args) == len(rule["args"]):
                        for i, a in enumerate(args):
                            for x in a: rule["args"][i][x].add(app)
    print(apps, "apps;", sum(total.values()), "callbacks inside messages,", sum(blind.values()), "on somebody no way leads to")
    out = []
    for (k, s), r in rules.items():
        n = len(r["apps"])
        if n < 3: continue
        ws = sorted(((len(a), -len(w), w) for w, a in r["ways"].items()), reverse=True); args = [max(((len(v), -len(x), x) for x, v in a.items()), default=(0, 0, "?")) for a in r["args"] or []]
        out.append({"in": k, "call": s, "apps": n, "n": r["n"], "on": [[w, c] for c, _, w in ws[:6]], "args": [[x, c] for c, _, x in args], "sels": len(r["sels"])})
    out.sort(key=lambda r: -r["apps"]); LEARNED.mkdir(exist_ok=True); (LEARNED / "protocols.json").write_text(json.dumps(out, indent=0)); print(len(out), "calls inside calls seen in three apps or more")
    return out


STEP = re.compile(r"([.^~][^.^~*]+)(\*?)")


def resolve(w, srcs, way, sel=None):
    """Everybody whom a way leads to"""
    head = re.match(r"was\.[^.^~]+|\w+", way)[0]; front = [n for name, n in srcs if name == head]
    for step, star in STEP.findall(way[len(head):]):
        def one(x):
            k = step[0]
            if k == ".": return ([w.now[x, step[1:]]] if (x, step[1:]) in w.now else []) + list(w.many.get((x, step[1:]), ()))
            if k == "^": return [o for (o, slot) in w.back.get(x, ()) if slot == step[1:]]
            m = RELATION.match(step); i, j = int(m[2]) if m[2] != "r" else "r", int(m[3]) if m[3] != "r" else "r"
            return [n for s, c, ns in w.rel.get(x, ()) if s == m[1] and c == i for q, n in ns if q == j]
        got, seen = [], set(); now = front
        while now:
            now = [y for x in now for y in one(x) if y is not None and y not in seen]; now = list(dict.fromkeys(now)); seen |= set(now); got += now
            if not star: break
        front = got
    return front


RELATION = re.compile(r"~(.*?)(\d+|r)>(\d+|r)$")


def called(c): return c.who or ("cls", c.cls[1:])


def trial(job):
    """How each rule does in one app: for every message that a rule speaks of, whom it foretells and who was called"""
    app, path, rules = job; t = traces.Trace(path); traces._memo.clear()
    if not t.numbered: return None
    kind = {}  # object -> the class under which the system called it
    for e in t.all:
        if e.k == "c": kind[called(e)] = e.cls
        elif e.who: kind.setdefault(e.who, None)
    hit, false, real, foretold = Counter(), Counter(), Counter(), Counter(); rest = Counter()
    def visit(w, e, old):
        if e.sel in AMBIENT: return
        k = key(t, e); rs = rules.get(k, ()); cs = [c for c in e.kids if c.k == "c"]
        if not rs and not cs: return
        srcs = sources(e, old); true = {(called(c), c.sel) for c in cs}; told = set()
        for r, (call, wayset) in rs:
            for way in wayset:
                for y in resolve(w, srcs, way):
                    if call[0] in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ_" and ">" not in call and not re.match(r"self[.^~]|receiver[.^~]|arg\d", call): sel = call
                    else:
                        ss = [n[1] for n in resolve(w, srcs + [("receiver", y)], call) if isinstance(n, tuple) and n[0] == "sel"]; sel = ss[-1] if ss else None
                    c = kind.get(y)
                    if sel is None or c is None or sel not in w.impl[c]: continue  # an app's class that doesn't have the method, as far as this run shows
                    ok = (y, sel) in true; told.add((y, sel)); (hit if ok else false)[r, way] += 1
        for y, s in true: real[k] += 1; foretold[k] += (y, s) in told; rest[k, s] += (y, s) not in told
        foretold["wrong"] += len(told - true); foretold["right"] += len(told & true)
    World(t).run(visit)
    return app, hit, false, real, foretold, rest


def lay(rules, which, ways_of):
    by = defaultdict(list)
    for i, r in enumerate(rules): by[r["in"]].append((i, (r["call"], ways_of(i, r))))
    with ProcessPoolExecutor(4) as pool: return [x for x in pool.map(trial, [(a, f, dict(by)) for a, f in traces.files(which).items()], chunksize=2) if x]


def fit():
    """Which of the candidate ways to keep: each has to be right in at least MINE of the cases in which it leads to somebody"""
    rules = json.loads((LEARNED / "protocols.json").read_text()); hit, false = Counter(), Counter(); apps = defaultdict(set)
    for app, h, f, *_ in lay(rules, "work", lambda i, r: [w for w, _ in r["on"]]):
        hit += h; false += f
        for k in h: apps[k].add(app)
    out = []; least = float(os.environ.get("LEAST", 0.7))
    for i, r in enumerate(rules):
        good = []
        for w, _ in r["on"]:
            h, f = hit[i, w], false[i, w]
            if h and h / (h + f) >= least and len(apps[i, w]) >= 3: good.append((h / (h + f), h, w))
        good.sort(key=lambda g: (-g[1] * g[0], len(g[2]))); r["keep"] = [w for _, _, w in good[:3]]; r["held"] = [[w, hit[i, w], false[i, w]] for w, _ in r["on"]]; out.append(r)
    (LEARNED / "protocols.json").write_text(json.dumps(out, indent=0)); print(sum(bool(r["keep"]) for r in out), "of", len(out), "have a way that holds in", least, "of its cases")


def test(which):
    rules = json.loads((LEARNED / "protocols.json").read_text())
    if os.environ.get("BASE"): rules = [dict(r, keep=[w for w in r.get("keep", []) if w in ("self", "arg1", "arg2")]) for r in rules]  # the simplest rival: only whom the message names itself
    real, foretold, rest = Counter(), Counter(), Counter(); n = 0
    for app, h, f, re_, fo, re2 in lay(rules, which, lambda i, r: r.get("keep", [])): real += re_; foretold += fo; rest += re2; n += 1
    r, w = foretold.pop("right"), foretold.pop("wrong"); total = sum(real.values())
    print(f"{which}: {n} apps, {total} calls into the app inside messages (each receiver and method once a message); foretold {r} ({100 * r / total:.1f} %), and {w} that didn't come (right in {100 * r / (r + w):.1f} % of what is foretold)")
    return real, foretold, rest


if __name__ == "__main__":
    if sys.argv[1] == "fit": fit()
    if sys.argv[1] == "test":
        for which in sys.argv[2:] or ["far"]:
            real, fo, rest = test(which)
        for (k, s), n in rest.most_common(int(os.environ.get("SHOW", 0))): print("  not foretold", n, k, s)
    if sys.argv[1] == "mine":
        for r in mine()[:int(os.environ.get("SHOW", 70))]: print(r["apps"], r["n"], r["in"], "->", r["call"], "ON", r["on"][:3], "ARGS", r["args"])
