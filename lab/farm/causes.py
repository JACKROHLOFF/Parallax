#!/usr/bin/env python3
"""causes.py: which answer of the system stands at the beginning of each function of an app that does something else in Darling than on a genuine macOS?

    causes.py TAG [APP...]        a run of farm.py with SEAM=N, held against recordings of macOS with BORDER=N (reference.py). Without APP: the methods that stand first, by the functions and apps behind them.
                                  With APP: each failing function with its first places

The explorer (explore.h) does each function by itself, the border recorder (seam/) writes down what the app asks meanwhile, what the system answers and what the system calls in the app. The app's code is the same on both
systems and does the same as long as it gets the same answers. So the first answer that differs, or the first call of the app that never comes, is where a function parts from macOS: nothing has to be read or guessed.
What isn't seen here: a fault that never reaches the app's code, like a window that is drawn wrong. REFERENCE=FOLDER: the recordings (APP.json, APP.seam.txt.xz); NOISE=FOLDER: a second one of the same apps:
an answer that macOS itself gives differently the second time says nothing.

A difference that functions live with is not what breaks others: each kind of difference is weighed by how often a function that has it does the same as on macOS all the same (over all apps of the run). The first one in a
function that mostly comes with failure is its suspect (>); the others before it are shown in brackets with that share."""
import collections, json, os, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "seam")]
sys.dont_write_bytecode = True
import functions as fn, seam

LAB, SHOW = Path(os.environ.get("LAB", "/srv/lab")), int(os.environ.get("SHOW", "40"))
# Answers that name this one run, or things that nobody promised
IDLE = re.compile(r"^(?:hash|description|debugDescription|retainCount|timeIntervalSince\w+|date|now|processIdentifier|globallyUniqueString|UUID|UUIDString|windowNumber|timestamp|eventNumber|systemUptime|zone|currentThread|locationInWindow|mouseLocation"
                  r"|CFAbsoluteTimeGetCurrent|mach_absolute_time|getpid|CFHash|CFRunLoopGetCurrent|dispatch_time|arc4random\w*|\w*[Cc]allStack\w*)$")


def key(verdict, call, record):
    if call.kind == "m":
        sign, name = seam.public_who(call.who, record)
        return f"{sign}[{name} {call.name}]"
    return f"{call.name}()" if call.kind in "fw" else f"calls {call.name} of the app" if verdict == "not called" else call.name


def begins(mac, dar, noise=None, most=6):
    """[(verdict, call on macOS, call here)]: where this part of a run leaves macOS's way, in order. Verdicts: answer, lost, raised (seam.compare), not called: a method of the app that the system calls on macOS and never here"""
    out, again = [], {(c.kind, c.place) for c in noise.calls} if noise else None
    for verdict, c, o in seam.compare(mac, dar, noise):
        if verdict == "never":
            if c.kind != "c" or c.at in {x.at for _, x, _ in out} or again is not None and (c.kind, c.place) not in again: continue
            verdict = "not called"
        elif verdict not in ("answer", "lost", "raised") or IDLE.match(c.name): continue
        out.append((verdict, c, o))
        if len(out) >= most: break
    return out


def explained(line, mac, dar, noise):
    part = lambda record, name: record.during(name[:899]) if record else None
    a = part(mac, line["name_there"])
    if "ours" not in line or not a or not a.calls: return []
    out, had = [], set()
    for v, c, o in begins(a, part(dar, line["ours"]), part(noise, line["name_there"]), 400):
        k = (key(v, c, mac), kind(v, c, o))
        if k not in had: had.add(k); out.append((k, v, c, o))
    return out


def kind(verdict, c, o):
    """What sort of difference: nil here, nil there, another number, another class..."""
    if verdict != "answer": return verdict
    a, b = " ".join(c.back), " ".join(o.back)
    if a in ("nil", "0", "NO", "{}", "[]", '""') or b in ("nil", "0", "NO", "{}", "[]", '""'): return f"{a if len(a) < 6 else 'something'} there, {b if len(b) < 6 else 'something'} here"
    if a[:1] in "{-0123456789" and b[:1] in "{-0123456789": return "another place" if a.startswith("{{") and a.split("},")[-1] == b.split("},")[-1] else "another number"
    return "another object" if "<" in a or "<" in b else "another text"


def tell(verdict, c, o, mac, most=170):
    if verdict == "not called": return f"the system never calls {c.who} {c.name}"
    return f"{str(c)[:most]}\n{'':24}macOS   {seam.short(c.back)[:most]}\n{'':24}Darling {seam.short(o.back)[:most]}"


def main(tag, *apps):
    reference = Path(os.environ["REFERENCE"]); second = os.environ.get("NOISE")
    genuine, lines, _ = fn.table(tag, apps)
    looked = []  # (app, line, found, mac)
    for app, some in lines.items():
        path, ours = reference / f"{app}.seam.txt.xz", LAB / "farm/results" / tag / f"{app}.seam.txt.xz"
        if not path.exists() or not ours.exists(): continue
        mac, dar = seam.Record(path), seam.Record(ours); noise = seam.Record(p) if second and (p := Path(second) / path.name).exists() else None
        names = {fn.name_of(f): f["name"] for f in fn.functions(genuine[app])}
        print(f"{app}: {len(mac.calls)} calls on macOS, {len(dar.calls)} here", file=sys.stderr, flush=True)
        for line in some:
            if line.get("how") == "eye": continue
            line["name_there"] = names.get(line["name"], line["name"])
            looked.append((app, line, explained(line, mac, dar, noise), mac))
    good, bad = collections.Counter(), collections.Counter()
    for app, line, found, _ in looked:
        for k in {f[0] for f in found}: (good if line["verdict"] in fn.GOOD else bad)[k] += 1
    harmless = lambda k: good[k] / (good[k] + bad[k])
    suspect = lambda found: next((f for f in found if harmless(f[0]) < 0.34), None)
    first, example, no_place, failing, had = collections.defaultdict(lambda: collections.defaultdict(list)), {}, [], 0, 0
    for app, line, found, mac in looked:
        if line["verdict"] in fn.GOOD: continue
        failing += 1; s = suspect(found)
        if s: had += 1; first[s[0]][app].append(line); example.setdefault(s[0], (*s[1:], mac))
        else: no_place.append((app, line))
        if apps:
            print(f"{line['verdict']:>16}  {app}: {line['name'][:150]}\n{'':18}{line.get('cause')}")
            for k, v, c, o in found[:found.index(s) + 3 if s else 4]: print(f"{'':20}{'> ' if s and k == s[0] else f'({100 * harmless(k):.0f} %) '}{k[0]}, {k[1]}: {tell(v, c, o, mac)}")
    print(f"{failing} functions fail, {had} of them with a place where the app got another answer that mostly comes with failure")
    if apps: return
    for k, where in sorted(first.items(), key=lambda x: (-len(x[1]), -sum(map(len, x[1].values()))))[:SHOW]:
        print(f"{len(where):4} apps {sum(map(len, where.values())):4} functions  {k[0]}, {k[1]}   {', '.join(where)[:90]}\n{'':20}{tell(*example[k])}")
    rest = collections.Counter(l.get("cause") or l["verdict"] for _, l in no_place)
    print("\nwithout such a place: " + "; ".join(f"{n} {c}" for c, n in rest.most_common(25)))


if __name__ == "__main__":
    if len(sys.argv) < 2: sys.exit(__doc__)
    main(*sys.argv[1:])
