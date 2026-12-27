#!/usr/bin/env python3
"""evidence.py: what runs of two Darlings show, and what they can't show. It takes the place of judge.judge() and turn.recheck(), which hid breakages (review of 26 December: a function that failed once in ten without the repair
and always with it was written off as luck in 28 of 100 cases, and the record was overwritten).

  1. What a run said is never changed. Every verdict is counted from all runs of both sides.
  2. Everything is accounted for: each fact ends in exactly one of better, worse, open, held, never right, not measured; what macOS's recording can't judge is counted aloud. The sums are checked.
  3. "Can't tell" is a result of its own. A fact that got worse perhaps is "open": it asks for more runs, and as long as it is open nothing is called harmless.
  4. How much can still be hidden is said with every verdict: the breakage that would have been missed, by how often it shows.
     An app that nobody ran on macOS is judged too: does it work (mill.seen), and does each of its functions still do something? That can show harm and an app that opens now, never that it does the right thing.
  5. Where something was won is said by distance from what the writer saw: shown < hidden (the same program) < another program < another app < an unseen app. Only the last two are generalisation over applications.
  6. A cause that is gone counts, though the function still fails: often the next cause stands behind it.

    evidence.py compare BASE,BASE,... NEW,NEW,... [SHOWN APP]     tags of the farm; prints the account
    evidence.py selftest                                           planted breakages, among them those that the old judge hid; and genuine noise
    evidence.py alarms TAG TAG TAG TAG...                          runs of one and the same Darling against each other: every "worse" is a false alarm"""
import collections, functools, hashlib, itertools, json, math, os, pickle, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent; DEV = HERE.parents[2]; sys.path[:0] = [str(HERE), str(DEV / "farm"), str(DEV / "factory-next/intelligence")]; sys.dont_write_bytecode = True
import against, farm, functions, mill

LAB = Path(os.environ.get("LAB", "/srv/lab")); STORE = LAB / "loop/facts"; VERSION = "4"
BAD = {"same": 0, "partly": 1, "other": 1, "off": 1, "complains": 1, "nothing": 2, "missing": 2, "not reached": 2, "behind another": 2, "raises": 3, "hangs": 4, "ends the app": 4}


@functools.lru_cache(None)
def genuine():
    """macOS's recordings, the blind ones shut; kept as one file, since reading 620 of them takes seconds"""
    packs = sorted((DEV / "farm/reference").glob("*.tar.xz")); key = hashlib.sha1("".join(f"{p.name}{p.stat().st_size}" for p in packs).encode()).hexdigest()[:12]; kept = LAB / f"loop/genuine-{key}.pickle"
    if kept.exists(): return pickle.loads(kept.read_bytes())
    g = against.genuine(blind=False); kept.parent.mkdir(exist_ok=True); new = kept.with_suffix(f".{os.getpid()}"); new.write_bytes(pickle.dumps(g)); new.replace(kept); return g


def causes(log):
    """What was complained of while the app ran, in words that are the same in every run"""
    out = {f"raised {m[0]}: {farm.plain(m[1])[:110]}" for m in re.findall(r"^WITNESS exception (\S+): (.*)$", log, re.M)}
    out |= {f"{kind}: {name}" for kind, name in farm.gaps(log)}; out |= {f"unfinished: {farm.plain(u)[:110]}" for u in re.findall(r"^WITNESS unfinished (.*)$", log, re.M)}
    return sorted(out)


def look(there, here):
    """{fact: word}: what the first window says and offers on macOS, and does it here? The only thing that recordings without tried functions tell, so the yardstick for hundreds of apps that no repair was made for"""
    tree = (here.get("use") or {}).get("tree") or here.get("tree"); mac = (there.get("use") or {}).get("tree") or there.get("tree"); out = {}
    if there.get("alive"): out["first look: goes on"] = "same" if here.get("alive") else "ends the app"
    if there.get("windows"): out["first look: a window"] = "same" if here.get("windows") else "missing"
    ours = [e for w in against.shown(tree) for e in w["in"]]; keys = {against.key(e) for e in ours}; says = {against.tidy(e.get("text")) for e in ours}
    for w in against.shown(mac):
        for e in w["in"]:
            k = against.key(e)
            if not k or against.bar(e, w) or k[0] not in ("says", "does"): continue
            text = against.tidy(e.get("text")); out[f"first look: {k[0]} {farm.plain(' '.join(k[1:]))[:90]}"] = "same" if k in keys or text and text in says else "missing"
    return out


def facts(tag, app):
    """{"facts": {name: word}, "left out": {why: how many}, "causes": [...]}, or {"not measured": why}"""
    f, kept = LAB / "farm/results" / tag / f"{app}.json", STORE / tag / f"{app}.json"
    if not f.exists(): return {"not measured": "it never ran"}
    if kept.exists() and kept.stat().st_mtime >= f.stat().st_mtime and (r := json.loads(kept.read_text())).get("version") == VERSION: return r
    here, mac = json.loads(f.read_text()), genuine().get(app); out = {"version": VERSION, "facts": {}, "left out": {}, "causes": causes(here.get("log", ""))}
    lives = mill.seen(f.parent, app); word = "same" if lives["works"] else "ends the app" if lives["why"] == "crashes" else "nothing"  # does it work at all? The mill's word for it, for every app; with it "works" is a fact like the others
    if lives["works"] is None or mac and farm.grade(here)[0] == "none": out = {**out, "not measured": "it never got to a run: " + str(here.get("trouble"))[:120]}
    elif mac is None:  # nobody ran it on macOS: whether it works, and which functions do anything. Right or wrong can't be told, a loss can
        out["facts"] = {"works": word, **{f"does: {n}": "same" if did else "nothing" for n, did in lives["did"].items()}}; out["causes"] += [f"ends: {mill.cause(here)[:160]}"] if not lives["works"] else []; out["left out"] = {"no recording of macOS: whether it does the right thing": 1}
    else:
        out["facts"]["works"] = word
        out["facts"] |= look(mac, here); left = collections.Counter(); out["causes"] += [f"ends: {farm.judge(here)[1][:160]}"] if not here.get("alive") else []
        if functions.functions(mac) or ((mac.get("use") or {}).get("eye") or {}).get("clicks"):
            for l in functions.compare(mac, here):
                if l["verdict"] == "quiet on macOS": left["does nothing on macOS either"] += 1; continue
                name = ("panel: " if l.get("panel") else "") + l["name"]; word = l["verdict"]
                if name in out["facts"] and BAD.get(out["facts"][name], 2) >= BAD.get(word, 2): continue  # twice the same name: the worse one counts
                out["facts"][name] = word
        else: left["functions were never tried on macOS"] = 1
        out["left out"] = dict(left)
    kept.parent.mkdir(parents=True, exist_ok=True); new = kept.with_suffix(f".{os.getpid()}"); new.write_text(json.dumps(out, ensure_ascii=False)); new.replace(kept); return out


def sample(tag): return {f.stem: facts(tag, f.stem) for f in sorted((LAB / "farm/results" / tag).glob("*.json"))}


# ---- how sure? ----
GRID = [(i + 0.5) / 160 for i in range(160)]


@functools.lru_cache(None)
def belief(right, runs):
    """How often is it right, after RIGHT of RUNS? (Jeffreys: a rate near never or always is likelier than one in between, as it is for functions of apps)"""
    w = [math.exp((right - 0.5) * math.log(p) + (runs - right - 0.5) * math.log(1 - p)) for p in GRID]; s = sum(w); return [x / s for x in w]


@functools.lru_cache(None)
def less(b_right, b_runs, n_right, n_runs, by=0.0):
    """The probability that the new one is right more rarely, by more than BY"""
    b, n = belief(b_right, b_runs), belief(n_right, n_runs); below, total, j = 0.0, 0.0, 0
    for p, w in zip(GRID, b):
        while j < len(GRID) and GRID[j] < p - by: below += n[j]; j += 1
        total += w * below
    return total


@functools.lru_cache(None)
def weight(b_right, b_runs, n_right, n_runs):
    """How many times likelier are these runs if the new one is right more rarely than if nothing changed? Both worlds are asked with all rates that are possible"""
    raw = [(p * (1 - p)) ** -0.5 for p in GRID]; total = sum(raw); same = lower = share = done = mass = 0.0
    for p, w in zip(GRID, (r / total for r in raw)):
        b, n = p ** b_right * (1 - p) ** (b_runs - b_right), p ** n_right * (1 - p) ** (n_runs - n_right)
        same += w * b * n; lower += w * b * (done + w * n / 2); share += w * (mass + w / 2); done += w * n; mass += w
    return lower / share / same


RARE, HOPED, SURE, DOUBT, STAYS = 0.003, 0.2, 0.95, 0.003, 0.05  # a change breaks about 3 of 1,000 functions, and wins 1 in 5 of those it was made for; worse is said from 19 to 1, looked at again as long as the runs point towards harm at all, and when no more runs are made a doubt above 1 to 20 stands in the way


def harm(br, bn, nr, nn, rare=RARE):
    """The probability that this fact is right more rarely than before, when a change harms RARE of all facts (turned round: the probability of a gain). By Ville's bound, looking again and again can't raise the false alarms above RARE / (1 - RARE) * (1 - SURE) / SURE for each fact"""
    w = weight(br, bn, nr, nn) * rare / (1 - rare); return w / (1 + w)


def alike(b, n):
    """(right before, runs, right now, runs). What was never right on either side is counted by whether it ends the app"""
    good = (lambda w: w == "same") if "same" in b or "same" in n else (lambda w: BAD.get(w, 2) < 4); return sum(map(good, b)), len(b), sum(map(good, n)), len(n)


def state(b, n, hoped=RARE):
    """better, perhaps better, worse, open, held or never right, for the words of a fact in all runs of each side"""
    br, bn, nr, nn = alike(b, n); never = "same" not in b and "same" not in n
    if (h := harm(br, bn, nr, nn)) >= SURE: return "worse"
    if h >= DOUBT: return "open"
    if never: return "never right"
    g = harm(nr, nn, br, bn, hoped); return "better" if g >= SURE else "perhaps better" if g >= DOUBT else "held"


def compare(base, new, shown=(), unseen=()):
    """base, new: lists of {app: facts()}. The whole account"""
    apps = sorted({a for r in base + new for a in r}); out = {k: [] for k in ("better", "perhaps better", "worse", "open", "held", "never right", "not measured")}; left = collections.Counter(); why = {}; gone, came, doubt = {}, {}, {}; total = 0
    for a in apps:
        b, n = [r[a] for r in base if a in r and "not measured" not in r[a]], [r[a] for r in new if a in r and "not measured" not in r[a]]
        names = sorted({f for r in b + n for f in r["facts"]})
        if not b or not n:
            why[a] = next((r[a]["not measured"] for r in base + new if a in r and "not measured" in r[a]), "ran on one side only"); names = names or ["(the whole app)"]; total += len(names); out["not measured"] += [(a, f) for f in names]; continue
        for k in {k for r in b for k in r["left out"]}: left[k] += max(r["left out"].get(k, 0) for r in b)
        for f in names:  # a fact that a run doesn't name wasn't reached there
            total += 1; bw, nw = tuple(r["facts"].get(f, "missing") for r in b), tuple(r["facts"].get(f, "missing") for r in n); out[k := state(bw, nw, HOPED if a in shown else RARE)].append((a, f))
            if k in ("worse", "open"): doubt[a, f] = harm(*alike(bw, nw))
        always, ever = set.intersection(*(set(r["causes"]) for r in b)), {c for r in b for c in r["causes"]}
        if c := sorted(always - {c for r in n for c in r["causes"]}): gone[a] = c
        if c := sorted(set.intersection(*(set(r["causes"]) for r in n)) - ever): came[a] = c
    assert total == sum(map(len, out.values())), "something was left out without a word"
    where = {"shown app": [], "another app": [], "an unseen app": []}
    for a, f in out["better"]: where["shown app" if a in shown else "an unseen app" if a in unseen else "another app"].append((a, f))
    runs = {a: (sum(a in r and "not measured" not in r[a] for r in base), sum(a in r and "not measured" not in r[a] for r in new)) for a in apps}; least = min((n for a, (b, n) in runs.items() if a not in why), default=0)
    return {**out, "won in": where, "left out, macOS can't say": dict(left), "why not measured": why, "causes gone": gone, "causes new": came, "doubt": doubt, "facts": total, "runs": runs,
            "a breakage would be missed": {f"that shows in {q:.0%} of the runs": f"{(1 - q) ** least:.0%}" for q in (1, .5, .25)} if least else {"any": "100%"}}


def level(account, answers=None, program=None):
    """How far from the shown case has something been won? ANSWERS: {program: lines won} of questions.py"""
    a = {k: v for k, v in (answers or {}).items() if v}; w = account["won in"]
    if w["an unseen app"]: return "4 unseen app"
    if w["another app"] or program and w["shown app"]: return "3 another app"
    if any(k not in (program, f"{program} (hidden)") for k in a): return "2 another program"
    if a.get(f"{program} (hidden)"): return "1 the same program, hidden answers"
    return "0 what was shown" if a or w["shown app"] else "nothing won"


def judge(account, wanted, cause=None, clean=True, answers=None, program=None):
    """(verdict, why). WANTED: the shown app, or None for a program whose answers were won already"""
    why = []
    if (w := whole(account))[0] != "harmless": return w
    if gone := account["why not measured"]: why.append(f"never looked at: {', '.join(sorted(gone)[:8])}")
    won = bool(account["won in"]["shown app"]) if wanted else bool(answers); step = wanted and cause and any(cause in c for c in account["causes gone"].get(wanted, []))
    if not won and step: return "step", why + ["its cause is gone in every run and the function still fails: another cause stands behind it"]
    if not won: return "useless", why + ["wins nothing that was shown, and its cause is still there"]
    if not clean: return "read first", why + ["the second reader didn't clear it"]
    return "right and harmless", why


def whole(account):
    """(verdict, why) over everything that was looked at, whatever a case won"""
    say = lambda some: "; ".join(f"{a} {f[:60]} ({account['doubt'][a, f]:.0%})" for a, f in sorted(some, key=lambda x: -account["doubt"][x])[:8]); stays = [x for x in account["open"] if account["doubt"][x] >= STAYS]; small = [x for x in account["open"] if x not in stays]
    if account["worse"]: return "harmful", [f"{len(account['worse'])} worse: {say(account['worse'])}"]
    if stays: return "open", [f"{len(stays)} may be worse: {say(stays)}"]
    return "harmless", [f"{len(small)} small doubts: {say(small)}"] if small else []


# ---- is this account itself to be trusted? ----
def show(c):
    n = {k: len(c[k]) for k in ("better", "perhaps better", "worse", "open", "held", "never right", "not measured")}; print(f"{c['facts']} facts: " + ", ".join(f"{v} {k}" for k, v in n.items()))
    print("won in:", {k: len(v) for k, v in c["won in"].items()}, "| macOS can't say:", c["left out, macOS can't say"], "| a breakage would be missed", c["a breakage would be missed"])
    for k in ("worse", "open", "better"):
        for a, f in c[k][:25]: print(f"  {k:6} {a}: {f[:150]}")
    for a, w in list(c["why not measured"].items())[:12]: print(f"  not measured {a}: {w}")
    for k in ("causes gone", "causes new"):
        for a, some in list(c[k].items())[:12]: print(f"  {k} {a}: {'; '.join(some)[:260]}")


def selftest():
    import random
    rnd = random.Random(7); wrong = 0; run = lambda p: "same" if rnd.random() < p else "nothing"
    def often(before, after, nb, nn, times=1500):
        """The share of functions that are called worse, open"""
        got = collections.Counter(state(tuple(run(before) for _ in range(nb)), tuple(run(after) for _ in range(nn))) for _ in range(times)); return got["worse"] / times, got["open"] / times
    print("really worse; found, or at least left open (the old judge wrote off 28 to 66 of 100 of these):")
    for b, n in ((1, 0), (.9, 0), (.8, 0), (.7, 0), (.9, .3), (1, .5)):
        few, many = often(b, n, 3, 2), often(b, n, 14, 20); ok = few[0] + few[1] > (.6 if n < .4 else .4) and many[0] + many[1] > .9; wrong += not ok
        print(f"{'ok   ' if ok else 'WRONG'} right {b:.0%} before, {n:.0%} after: 3+2 runs {few[0]:.0%} worse, {few[1]:.0%} open; 14+20 runs {many[0]:.0%} worse, {many[1]:.0%} open")
    print("the same Darling, functions that come and go:")
    for p in (1, .97, .9, .5, 0):
        few, many = often(p, p, 3, 2), often(p, p, 14, 20); ok = few[0] < .001 and many[0] < .003; wrong += not ok
        print(f"{'ok   ' if ok else 'WRONG'} right {p:.0%} on both: 3+2 runs {few[0]:.1%} false alarms, {few[1]:.0%} open; 14+20 runs {many[0]:.1%}, {many[1]:.0%} open")
    F = lambda causes=(), **k: {"facts": {f.replace("_", " "): w for f, w in k.items()}, "left out": {"does nothing on macOS either": 3}, "causes": list(causes)}
    base = [{"a": F(["raised X: no file"], f="missing", g="same"), "b": F(h="same", i="nothing")} for _ in range(12)]
    def case(name, new, want, **k):
        nonlocal wrong
        c = compare(base, new, shown=["a"], unseen=["z"]); v, w = judge(c, "a", "raised X", **k); ok = v == want; wrong += not ok; print("ok   " if ok else "WRONG", f"{name}: {v}", "" if ok else (w, c)); return c
    case("won, nothing lost", [{"a": F(f="same", g="same"), "b": F(h="same", i="nothing")}] * 8, "right and harmless")
    case("won, and another app loses", [{"a": F(f="same", g="same"), "b": F(h="nothing", i="nothing")}] * 8, "harmful")
    case("won, another app loses in half of the runs", [{"a": F(f="same", g="same"), "b": F(h=w, i="nothing")} for w in ("same", "nothing", "nothing", "same", "same", "nothing", "same", "nothing")], "open")
    case("what failed before now ends the app", [{"a": F(f="same", g="same"), "b": F(h="same", i="ends the app")}] * 8, "harmful")
    case("a fact is no longer named at all", [{"a": F(f="same", g="same"), "b": F(i="nothing")}] * 8, "harmful")
    case("the cause is gone, the next one stands behind it", [{"a": F(["raised Y: no key"], f="missing", g="same"), "b": F(h="same", i="nothing")}] * 8, "step")
    case("the cause is still there", [{"a": F(["raised X: no file"], f="missing", g="same"), "b": F(h="same", i="nothing")}] * 8, "useless")
    c = compare(base, [{"a": F(f="same", g="same"), "b": {"not measured": "the sandbox ended"}}] * 8, ["a"]); ok = "b" in c["why not measured"] and len(c["not measured"]) == 2; wrong += not ok; print("ok   " if ok else "WRONG", "an app that didn't run is told, not dropped")
    none = {"won in": {"shown app": [], "another app": [], "an unseen app": []}}
    for name, acc, ans, want in [("hidden answers of the same program are no other app", none, {"p": 3, "p (hidden)": 2}, "1"), ("another program", none, {"p": 3, "q": 1}, "2"), ("another app", {"won in": {**none["won in"], "another app": [("x", "f")]}}, {"p": 3}, "3"), ("only what was shown", none, {"p": 3}, "0")]:
        got = level(acc, ans, "p"); ok = got[0] == want; wrong += not ok; print("ok   " if ok else "WRONG", f"{name}: {got}")
    return wrong


def alarms(tags):
    """The same Darling on both sides: 2 runs against 2 (or 3), every way to split them"""
    runs = {t: sample(t) for t in tags}; seen = collections.Counter(); n = 0
    for some in itertools.combinations(tags, 2):
        rest = [t for t in tags if t not in some][:3]
        if len(rest) < 2: continue
        c = compare([runs[t] for t in some], [runs[t] for t in rest]); n += 1; print(some, "against", rest, {k: len(c[k]) for k in ("worse", "open", "better", "held")}); seen.update((a, f) for a, f in c["worse"])
    print(f"{sum(seen.values()) / max(n, 1):.1f} false alarms in each comparison"); [print("  ", k, v) for k, v in seen.most_common(15)]


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["selftest"]: sys.exit(bool(selftest()))
    elif a[:1] == ["alarms"] and len(a) > 4: alarms(a[1:])
    elif a[:1] == ["compare"] and len(a) > 2: show(compare([sample(t) for t in a[1].split(",")], [sample(t) for t in a[2].split(",")], shown=a[3:4]))
    else: sys.exit(__doc__)
