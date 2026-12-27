#!/usr/bin/env python3
"""laws.py: what macOS calls back while it does what an app asked for. A border recording (seam/) holds each callback inside the call of the system that made it, so many apps together show rules of the system that no single app has.

    laws.py mine [LAWS.tsv]        from all open recordings of genuine macOS (farm/reference/seam-*; never the lists in BLIND): one line per law. 10 s
    laws.py check RECORDING...     recordings of the same kind from Darling (LAB/farm/results/TAG/*.seam.txt.xz, farm.py with SEAM=20): the laws that Darling doesn't keep, by apps
    laws.py world [WORD]           runs world.m, an app that does what apps do, on Darling's own AppKit in parallel/bare (TREE and WORK as there) and says which laws it breaks. 5 s, no Darling, no app
    laws.py show WORD              the laws with WORD in the call or in the callback

A law: while the system does CALL on an object of CLASS, it sends CALLBACK to an object of the app: "self" is the object that was called, "other" another one (delegate, data source, subview, observer).
It is counted only where the app could have been called: "self" where the object's own class (or one it inherits from, inside the app) answers the callback somewhere in the recording, "other" where any class of the app does.
always: in how many of 100 such calls it came. first: which place it took among the callbacks of the same call that are laws too (the middle one over all calls).
What it can't know: a callback that is made later from the run loop, and calls that a place no longer reported (seam.m lets each place speak 20 times for each function)."""
import collections, concurrent.futures, lzma, os, re, statistics, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REFERENCE = HERE.parents[1] / "farm/reference"
WHICH = re.compile("\2([0-9a-f]+)")
OWN = {"dealloc", "retain", "release", "hash", "isEqual:", "description", "class", "self", "respondsToSelector:", "autorelease", ".cxx_destruct", "allocWithZone:", "retainCount", "methodSignatureForSelector:", "forwardInvocation:", "conformsToProtocol:", "isKindOfClass:"}
APPS, ALWAYS = 3, 85  # a law needs so many apps; and "strong" is a law that holds in so many of 100 calls


def files():
    blind = {int(x) for x in re.findall(r"\d+", (REFERENCE / "BLIND").read_text().split("#")[0])}
    for d in sorted(REFERENCE.glob("seam-*")):
        n = re.search(r"unseen-(\d+)", d.name)
        if not n or int(n[1]) not in blind:
            yield from (p for p in sorted(d.glob("*.txt.xz")) if not re.search(r"\.\d+\.txt", p.name))


def known(chain):
    """The name that the documentation has for a class: without what the runtime or macOS puts in front."""
    return next((c for c in chain if not c.startswith(("_", "NSKVONotifying_")) and "." not in c), chain[0] if chain else "")


def read(path):
    """app -> [(class, call, [(callback, "self"|"other", implementer)...] in order)], and which callbacks each class of the app answers"""
    text, kinds, stacks, calls, answers, by = lzma.open(path).read().decode("utf-8", "replace"), {}, collections.defaultdict(list), [], collections.defaultdict(set), {}
    for line in text.split("\n"):
        f = line.split("\t")
        if f[0] == "R":
            stacks.clear()
        elif f[0] == "K" and len(f) > 1:
            kinds[f[1]] = f[1:]
        elif f[0] in ("m", "c") and len(f) > 5:
            name = WHICH.sub("", f[4])
            stack, node = stacks[f[2]], (f[0], f[1], name, "", f[5], [])
            if f[0] == "c" and f[5] not in OWN and not f[5].startswith((".", "_")) and name.startswith("-"):
                answers[name[1:]].add(f[5])
                around = next((x[2][1:] for x in reversed(stack) if x[0] == "c"), "")
                for up in reversed(stack):  # everything below a call belongs to it, until the app's own call to another object of the system stands between: that has a law of its own
                    own = around if up[2].startswith("super ") else up[2]  # the recorder doesn't write which object was called back: its class tells
                    up[5].append((f[5], "self" if name[1:] in kinds.get(own, [own]) else "other", name[1:]))
                    if up[0] == "m" and not (up[2].startswith("super ") and up[4] == f[5]):
                        break
            stack.append(node); by[f[1]] = f[2]
        elif f[0] == "=" and len(f) > 1 and f[1] in by:
            stack = stacks[by.pop(f[1])]
            at = next((i for i in range(len(stack) - 1, -1, -1) if stack[i][1] == f[1]), None)
            if at is not None:
                node = stack[at]; del stack[at:]
                if node[0] == "m" and not node[2].startswith("+"):
                    calls.append((node[2], node[4], node[5], next((x[2][1:] for x in reversed(stack) if x[0] == "c"), "")))
    return path.name.split(".")[0], kinds, calls, answers


def counted(path):
    """app, {(class, call, callback, role): [calls in which it could have come, in which it came, [its places]]}"""
    app, kinds, calls, answers = read(path)
    every = set().union(*answers.values()) if answers else set()
    came = collections.defaultdict(set)  # call -> callbacks that ever came in it here
    rows = []
    for who, call, below, around in calls:
        sup = who.startswith("super "); name = who.removeprefix("super "); chain = kinds.get(name, [name])
        mine = set().union(*(answers.get(c, set()) for c in kinds.get(around if sup else name, [name])))
        order = {}
        for s, role, _ in below:
            order.setdefault((s, role), len(order))
        rows.append((known(chain) if not sup else name, chain, call, order, mine))
        for k in order:
            came[call].add(k)
    out = {}
    for name, chain, call, order, mine in rows:
        system = next((c for c in chain if c not in answers and re.match(r"(NS|WK|CA|SC|MK|AV|PDF|QL|IK|UN|MTK|CN|PH|SPU|SU)[A-Z]", c) and not c.startswith("NSKVO")), name)
        for s, role in came[call]:
            if s not in (mine if role == "self" else every):
                continue
            x = out.setdefault((system, call, s, role), [0, 0, []]); x[0] += 1
            if (s, role) in order:
                x[1] += 1; x[2].append(order[s, role])
    return app, out


def gather(paths):
    total = collections.defaultdict(lambda: [set(), 0, 0, []])
    per = {}
    with concurrent.futures.ProcessPoolExecutor() as pool:
        for app, some in pool.map(counted, paths, chunksize=4):
            per[app] = some
            for k, (could, did, places) in some.items():
                x = total[k]; x[1] += could; x[2] += did; x[3] += places
                if did:
                    x[0].add(app)
    return total, per


def mine(out):
    total, per = gather(list(files()))
    rows = [(cls, call, s, role, len(a), could, round(100 * did / could), int(statistics.median(places))) for (cls, call, s, role), (a, could, did, places) in total.items() if len(a) >= APPS]
    rows.sort(key=lambda r: (r[0], r[1], r[7], r[2]))
    with open(out, "w") as f:
        print("class", "call", "callback", "to", "apps", "calls", "always", "first", sep="\t", file=f)
        for r in rows:
            print(*r, sep="\t", file=f)
    print(f"{len(per)} apps, {len(rows)} laws in {len({r[:2] for r in rows})} calls, {sum(r[6] >= ALWAYS for r in rows)} hold in {ALWAYS} of 100 calls and more: {out}")


def laws():
    for l in (HERE / "laws.tsv").read_text().splitlines()[1:]:
        f = l.split("\t"); yield (*f[:4], *map(int, f[4:]))


def check(paths):
    """A law is broken by a call that could have called back and didn't. Told only where macOS nearly always does; and where the same app has a recording from macOS, only if the call was made there with the callback."""
    here, per = gather([Path(p) for p in paths]); book = {r[:4]: r for r in laws()}
    macos = {p.name.split(".")[0]: p for p in files()}; found = collections.defaultdict(list)
    with concurrent.futures.ProcessPoolExecutor() as pool:
        there = dict(pool.map(counted, [macos[a] for a in per if a in macos]))
    for app, theirs in there.items():
        ours = per[app]; done = {(k[0], k[1]) for k in ours} | {("", k[1]) for k in ours}
        for k, (could, did, _) in theirs.items():
            if did * 100 < could * ALWAYS or k not in book:
                continue
            x = ours.get(k)
            if x and x[1] * 100 < x[0] * 50:
                found[k].append((app, f"{x[1]} of {x[0]}"))
            elif not x and (k[0], k[1]) in done:
                found[k].append((app, "never"))
    for k, some in sorted(found.items(), key=lambda t: (-len(t[1]), t[0])):
        print(len(some), "apps", f"[{k[0]} {k[1]}] doesn't call {k[2]} ({k[3]});", f"macOS: {book[k][4]} apps, {book[k][6]} %;", ", ".join(f"{a} {n}" for a, n in some[:4]), sep="\t")
    print(f"{len(there)} apps with a recording from macOS; {len(found)} laws broken")


def world(word=""):
    """The laws of macOS that Darling's code breaks for the app of world.m, the surest and most frequent first"""
    bare, work = HERE.parent / "bare", Path(os.environ["WORK"]); names = work / "t/laws-names.txt"
    names.write_text("".join(f"{s}\n" for s in sorted({r[2] for r in laws()})))
    r = subprocess.run([str(bare / "run.sh"), str(HERE / "world.m"), str(names)], capture_output=True, text=True, errors="replace", env={**os.environ, "LIMIT": "60"})
    (work / "laws-world.txt").write_text(r.stdout + r.stderr)
    if "\nEND" not in r.stdout:
        sys.exit("world.m didn't come to its end: " + (r.stderr or r.stdout)[-600:])
    did, watch, now = collections.defaultdict(list), collections.defaultdict(set), None
    for line in r.stdout.split("\n"):
        f = line.split("\t")
        if f[0] == "CALL": now = did[f[1], f[2]]
        elif f[0] == "WATCH": watch[f[2]].add(f[1])
        elif f[0] == "" and len(f) == 4 and now is not None: now.append((f[3], f[1], f[2]))
    kept = 0; broken = []
    for cls, call, s, role, apps, calls, always, place in laws():
        if (cls, call) not in did or s not in watch or word not in f"{cls} {call} {s}" or role == "self" and not any(w == f"Our{cls}" for w in watch[s]):
            continue
        came = any(x == s and (role == "other" or r == "self") for x, r, _ in did[cls, call])
        if came: kept += 1
        else: broken.append((apps * always / 100, cls, call, s, role, apps, always))
    for w, cls, call, s, role, apps, always in sorted(broken, reverse=True):
        print(f"{apps:4} apps {always:3} %  [{cls} {call}] doesn't call {s} ({role})")
    print(f"{len(did)} calls; of the laws that this app could see {kept} are kept, {len(broken)} are broken. Everything that was called: {work}/laws-world.txt")


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else ""
    if what == "mine": mine(sys.argv[2] if len(sys.argv) > 2 else HERE / "laws.tsv")
    elif what == "check": check(sys.argv[2:])
    elif what == "world": world(*sys.argv[2:3])
    elif what == "show":
        for r in laws():
            if any(sys.argv[2] in x for x in r[:3]): print(f"{r[4]:4} apps {r[6]:3} %  {r[7]:3}  [{r[0]} {r[1]}] -> {r[2]} ({r[3]})")
    else: sys.exit(__doc__)
