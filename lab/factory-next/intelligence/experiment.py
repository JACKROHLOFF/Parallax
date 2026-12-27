#!/usr/bin/env python3
"""experiment.py: which of macOS's answers does an app need so that one of its functions does here what it does on macOS? Asked by experiment: the app gets the answer, or it doesn't, and what the function does is looked at.

    experiment.py lessons FOLDER [APP...]        macOS's answers to the 78 apps (or these), numbered, from the open border recordings: FOLDER/APP.txt for seam/teach.h, FOLDER/APP.tsv says what each number asks
    experiment.py plan FOLDER compare|parts|start|all     the same plan for every app: nothing given; within the functions only; at the start only; everywhere
    experiment.py judge CONTROL GIVEN [CONTROL2 GIVEN2]   what giving the answers mended and broke, function by function; with a second pair only what came out alike twice counts
    experiment.py search STATE FOLDER            the next round of the search by halves for every function in STATE (made by "judge --search STATE"): writes the plans and STATE.only for farm.py
    experiment.py learn STATE TAG                takes in what a round showed
    experiment.py causes STATE                   what has been found

A run of a plan (as root in the lab):  SEAM=20 TEACH=1 TEACH_FROM=FOLDER [ONLY=STATE.only] farm.py run TAG PARTS APP...
Recordings of the lists in farm/reference/BLIND are never opened here."""
import collections, json, os, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent; DEV = HERE.parent.parent
sys.path[:0] = [str(DEV / "farm"), str(DEV / "seam")]
sys.dont_write_bytecode = True
import seam

short_part = lambda name: re.sub(r" \[[^\]\[]*\]", "", re.sub(r"[\t\n]", " ", name)[:899])  # as without_actions() in teach.h


def recordings():
    blind = set((DEV / "farm/reference/BLIND").read_text().split("#")[0].split())
    return {f.name.removesuffix(".txt.xz"): f for f in sorted((DEV / "farm/reference").glob("seam-unseen-*/*.txt.xz")) if f.parent.name.split("-")[-1] not in blind}


def bench():
    return [t for l in (DEV / "farm/bench-78.txt").read_text().splitlines() if not l.startswith("#") for t in l.split()]


def lessons(path):
    """(the text for teach.h, [(number, function of the app or "" for everywhere, question, values, answers)]). A question that macOS always answered alike is one lesson for the whole app.
    One that it answered differently is a lesson for each function in which it was asked: the answers in their order"""
    mac = seam.Record(path); asked = collections.OrderedDict()
    for c in mac.calls:
        if c.kind not in "mf" or c.back is None or c.values == ["no such method"] or c.back[0].startswith("a new "): continue
        if c.kind == "f" or c.values and c.values[0].startswith("self "): whom = ("",)
        else:
            who = c.who.replace("super ", ""); plus = "+" if who.startswith("+") else ""
            whom = tuple(sorted({plus + who.lstrip("+"), plus + mac.public(who.lstrip("+"))}))
        asked.setdefault((whom, c.name, "".join("\t" + v for v in c.values)), []).append((short_part(c.part), c.back))
    out, table, number = ["\1".join(("K", name, "\t".join(line))) for name, line in mac.kinds.items()], [], 0
    for (whom, name, values), backs in asked.items():
        if all(seam.alike(backs[0][1], b, mac, mac) for _, b in backs[1:]): groups = {None: [backs[0][1]]}
        else:
            groups = collections.OrderedDict()
            for part, b in backs: groups.setdefault(part, []).append(b)
        for part, some in groups.items():
            number += 1; out.append(f"N\1{number}\1")
            if len(some) > 1 and all(seam.alike(some[0], b, mac, mac) for b in some[1:]): some = some[:1]
            for who in whom:
                out += ["\1".join(("L", ("" if part is None else part + "\2") + f"?{who} {name}", values, "\t".join(b))) for b in some]
            table.append((number, "*" if part is None else part, f"{whom[-1]} {name}".strip(), values.strip("\t").replace("\t", ", "), " | ".join(", ".join(b) for b in some)))
    return "\n".join(out) + "\n", table


def write_lessons(folder, apps):
    folder = Path(folder); folder.mkdir(parents=True, exist_ok=True); there = recordings(); total = 0
    for app in apps or bench():
        if app not in there: print(f"{app}: no open recording"); continue
        text, table = lessons(there[app]); total += len(table)
        (folder / f"{app}.txt").write_text(text); (folder / f"{app}.tsv").write_text("".join("\t".join(map(str, row)) + "\n" for row in table))
    print(f"{total} lessons for {len(list(folder.glob('*.txt')))} apps")


PLANS = {"compare": "", "parts": "*\1+\1\n", "start": "\1+\1\n", "all": "\1+\1\n*\1+\1\n"}


def write_plans(folder, how):
    for f in Path(folder).glob("*.txt"): f.with_suffix(".plan").write_text(PLANS[how])


# ---- what came out ----

def outcomes(tag):
    """{(app, function, which of that name): the line of functions.py}, without what does nothing on macOS and the system's own panels"""
    import functions
    out = {}
    for app, some in functions.table(tag, ())[1].items():
        seen = collections.Counter()
        for l in some:
            if l.get("panel") or l["verdict"] == "quiet on macOS": continue
            seen[l["name"]] += 1; out[app, l["name"], seen[l["name"]]] = l
    return out


def differing(tag, app):
    """{function of the app: {number of the question: was macOS's answer given}} in a run"""
    path = Path(os.environ.get("LAB", "/srv/lab")) / "farm/results" / tag / f"{app}.seam.txt.xz"; out, part, allowed = collections.defaultdict(dict), "", {}
    if not path.exists(): return out
    raised = collections.defaultdict(set)
    for line in seam.text_of(path).split("\n"):
        p = line.split("\t")
        if p[0] == "R": part = ""
        elif p[0] == "P" and len(p) > 2: part = short_part(p[2])
        elif p[0] == "x" and len(p) > 1: raised[part].add(p[1])
        elif p[0] == "n" and len(p) > 3: allowed[p[1]] = int(p[2]); out[part].setdefault(int(p[2]), False)
        elif p[0] == "!" and p[1] in allowed: out[part][allowed[p[1]]] = "instead of an exception" if p[1] in raised[part] else True
    return out


def judge(pairs, state=None):
    runs = [(outcomes(a), outcomes(b)) for a, b in pairs]
    keys = set.intersection(*(set(a) & set(b) for a, b in runs)); same = lambda l: l["verdict"] == "same"
    count, mended, broken = collections.Counter(), [], []
    for k in sorted(keys):
        before, after = [same(a[k]) for a, _ in runs], [same(b[k]) for _, b in runs]
        if len(set(before)) > 1 or len(set(after)) > 1: count["not steady"] += 1; continue
        count["lost without, and lost with" if not before[0] and not after[0] else "right without, and right with" if before[0] and after[0] else "MENDED" if after[0] else "BROKEN"] += 1
        if after[0] and not before[0]: mended.append(k)
        if before[0] and not after[0]: broken.append(k)
    lost = count["MENDED"] + count["lost without, and lost with"]; well = count["BROKEN"] + count["right without, and right with"]
    print(f"{len(keys)} functions in {len({k[0] for k in keys})} apps, {len(pairs)} pair{'s' * (len(pairs) > 1)}: " + "; ".join(f"{n} {w}" for w, n in count.most_common()))
    print(f"macOS's answers mend {count['MENDED']} of {lost} lost functions ({100 * count['MENDED'] / max(lost, 1):.1f} %) and break {count['BROKEN']} of {well} that work ({100 * count['BROKEN'] / max(well, 1):.1f} %)")
    for title, some, side in (("mended", mended, 0), ("broken", broken, 1)):
        by = collections.defaultdict(list)
        for k in some: by[k[0]].append(k)
        for app, ks in sorted(by.items(), key=lambda x: -len(x[1])):
            print(f"{title}: {app}: {len(ks)}")
            for k in ks[:int(os.environ.get('SHOW', '6'))]: print(f"    {k[1][:110]}   ({runs[0][side][k]['verdict']}: {str(runs[0][side][k].get('cause'))[:120]})")
    if state:
        tag = pairs[0][1]; given = {}; todo = {}
        for app, name, n in mended:
            if n > 1: continue
            here = given.setdefault(app, differing(tag, app)); l = runs[0][1][app, name, n]; part = short_part(l.get("ours") or name)
            todo[f"{app}\t{name}"] = {"app": app, "function": name, "part": part, "candidates": sorted(i for i, g in here.get(part, {}).items() if g), "exceptions": sorted(i for i, g in here.get(part, {}).items() if g == "instead of an exception"), "start": sorted(i for i, g in here.get("", {}).items() if g), "answers": []}
        Path(state).write_text(json.dumps(todo, indent=1, ensure_ascii=False)); print(f"{len(todo)} functions to search in {state}")


# ---- the search ----

def halves(all_of_them):
    """A generator: gives sets to try, is told whether the function came out right with it; returns a set that is enough and of which nothing can be left out, as long as more answers never do harm;
    some log2(suspects) rounds for each cause. The found set is tried again at the end, and so is nothing at all"""
    some = list(all_of_them)
    if (yield []): return {"found": [], "why": "it also comes out right without any of them: not steady, or something before it"}
    if not (yield some): return {"found": None, "why": "these alone aren't enough: something from the start, or not steady"}
    need, pool = [], some  # the shortest beginning of the row that is enough ends with one that is needed; the same again with what stands before it
    while pool and not (need and (yield need)):
        low, high = 0, len(pool)
        while high - low > 1:
            middle = (low + high) // 2
            if (yield need + pool[:middle]): high = middle
            else: low = middle
        need, pool = need + [pool[high - 1]], pool[:high - 1]
    some = need
    again = (yield some), not (yield [])
    return {"found": some, "why": "sure" if all(again) else "came out otherwise the second time"}


def step(todo):
    """(the next set to try or None, the end or None), by playing what is known through the generator"""
    g = halves(todo["candidates"])
    try:
        ask = next(g)
        for a in todo["answers"]: ask = g.send(a)
        return ask, None
    except StopIteration as e: return None, e.value


def search(state, folder):
    todo, folder = json.loads(Path(state).read_text()), Path(folder); plans, only, open_ = collections.defaultdict(list), collections.defaultdict(list), 0
    for t in todo.values():
        ask, end = step(t)
        if end is not None: t["end"] = end; continue
        open_ += 1; t["asked"] = ask; only[t["app"]].append(t["function"]); plans[t["app"]].append(f"{t['part']}\1-\1{' '.join(map(str, ask))}\n")
    for f in folder.glob("*.txt"): f.with_suffix(".plan").write_text("".join(plans.get(f.stem, [])))
    Path(state).write_text(json.dumps(todo, indent=1, ensure_ascii=False)); Path(f"{state}.only").write_text(json.dumps(only, ensure_ascii=False)); print(f"{open_} functions of {len(only)} apps in the next round"); return open_


def learn(state, tag):
    todo, now = json.loads(Path(state).read_text()), outcomes(tag); told = 0
    for t in todo.values():
        if "asked" not in t: continue
        l = now.get((t["app"], t["function"], 1)); ask = t.pop("asked")
        if l is None: t["unseen"] = t.get("unseen", 0) + 1; continue  # it never got its turn: asked again
        t["answers"].append(l["verdict"] == "same"); told += 1; t.setdefault("tries", []).append([len(ask), t["answers"][-1]])
    Path(state).write_text(json.dumps(todo, indent=1, ensure_ascii=False)); print(f"{told} answers")


def causes(state, folder):
    todo = json.loads(Path(state).read_text()); tables = {}; by = collections.defaultdict(list)
    for t in todo.values():
        _, end = step(t); f = Path(folder) / f"{t['app']}.tsv"
        table = tables.setdefault(t["app"], {int(l.split("\t")[0]): l.split("\t") for l in f.read_text().splitlines()})
        if not end or not end["found"]: by[end["why"] if end else "still open"].append((t, "")); continue
        for i in end["found"]: by[f"{table[i][2]}  ->  {table[i][4][:100]}"].append((t, f"{end['why']}, {len(end['found'])} together" + (", takes the place of an exception" if i in t["exceptions"] else "") + f"; asked {table[i][3][:100]}"))
    for what, some in sorted(by.items(), key=lambda x: (-len({t['app'] for t, _ in x[1]}), -len(x[1]))):
        print(f"{len(some):3} functions in {len({t['app'] for t, _ in some})} apps: {what}")
        for t, how in some[:4]: print(f"        {t['app']}: {t['function'][:90]}   ({how})")


def main(a):
    if len(a) >= 2 and a[0] == "lessons": write_lessons(a[1], a[2:])
    elif len(a) == 3 and a[0] == "plan": write_plans(a[1], a[2])
    elif len(a) >= 3 and a[0] == "judge":
        state = a[a.index("--search") + 1] if "--search" in a else None; tags = a[1:a.index("--search")] if state else a[1:]
        judge([tuple(tags[i:i + 2]) for i in range(0, len(tags), 2)], state)
    elif len(a) == 3 and a[0] in ("search", "learn", "causes"): {"search": search, "learn": learn, "causes": causes}[a[0]](*a[1:])
    else: sys.exit(__doc__)


if __name__ == "__main__": main(sys.argv[1:])
