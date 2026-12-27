#!/usr/bin/env python3
"""null_baseline.py: how much of "the answers are macOS's" would an implementation get that does nothing? A share of right answers says little as long as nobody says what an empty shell would score.

  null_baseline.py [calls] [factory] [fresh] [real] [--frameworks N] [--json OUT]     only macOS's committed answers are needed: total, what each shell scores, how many questions are left that say something
  null_baseline.py calls   --answers GROUP=ANSWERS.tsv [--cases GROUP=GROUP.cases]    Darling's answers (cloud/truth.sh: $LAB/scratch/truth/GROUP-ARCH.tsv, GROUP.cases): the informative score beside the raw one.
                           Without them: the numbers of the calls that agreed (compat/calls/agree). With the cases also by class, and calls with odd values are left out as against.py does
  null_baseline.py factory|fresh|real --answers $LAB/factory/objc [--says=-real]      the same for FRAMEWORK/here{SAYS}.jsonl (factory/objc/ask.py here, retrace.py)

The shells (each has every class and method that macOS has, so names are no part of it):
  nil     every initializer and method gives nil, 0, NO, a struct of zeros; setters do nothing; blocks are never called; constants are nil
  shell   the same, but an initializer gives an object of the class that was asked, whose properties are all nil or 0 (an empty text or list where the class is one)
  echo    shell, and a setter's value is what its property then says
A question is informative if none of them answers it as macOS does. Comparing is done by the metrics' own code (ask.score, ask.differences, retrace.faults, against.clean).
For compat/calls only the text of the answer is committed, so there it is: nil = the text of a zero; loose = also empty lists and texts, a bare "<Class>", and a setter after which one property changed (more than any one shell can get)."""
import argparse, collections, contextlib, hashlib, importlib, io, json, lzma, os, re, runpy, sys, tempfile
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
DEV = HERE.parent
CALLS, OBJC = DEV / "compat/calls", DEV / "factory/objc"
MODELS = ("nil", "shell", "echo")
share = lambda a, b: round(100 * a / b, 1) if b else None


def module(name, **env):
    """ask or retrace of the factory, with the environment that they read while they are loaded"""
    for k in ("RECORDING", "SAYS", "SCORES"): os.environ.pop(k, None)
    os.environ.update(env); sys.path[:0] = [p for p in (str(OBJC), str(DEV / "seam")) if p not in sys.path]
    return importlib.reload(sys.modules[name]) if name in sys.modules else importlib.import_module(name)


# ---- compat/calls: one text for each call

ZERO = re.compile(r"(?:nil|0|NULL|void |void|\{[{} ]*0(?:[{} ]|0(?![\d.]))*\}|)(?: error: nil)?")
LOOSE = re.compile(r'(?:""|c""|(?:array|set|dictionary)0\(\)|data 0 |<\w+>|void \w+=(?:(?!; \w+=).)*)(?: error: nil)?')


def kind(answer):
    """nil: a shell of nils says the same; loose: perhaps one that is a little more; the others say something"""
    if ZERO.fullmatch(answer): return "nil"
    if LOOSE.fullmatch(answer) and not answer.startswith("void  now"): return "loose"
    for word, name in (("raises", "exception"), ("throws", "exception"), ("ends (", "ends"), ("no end", "ends"), ("absent", "absent"), ("no receiver", "absent"), ("no class", "absent"), ("other arguments", "absent"), ("void  now", "receiver shown"), ("void ", "several changed")):
        if answer.startswith(word): return name
    return "value"


def lines(path):
    path = Path(path); data = lzma.open(path).read() if path.suffix == ".xz" else path.read_bytes()
    return dict(l.split("\t", 1) for l in data.decode("utf-8", "replace").splitlines() if "\t" in l)


def agreed(path):
    head, _, rest = Path(path).read_text().partition("\n")
    return int(head.split()[0]), {n for r in rest.split() for a, _, b in [r.partition("-")] for n in range(int(a), int(b or a) + 1)}


def against(group, answers, cases, macos):
    """compat/calls/against.py itself: (numbers that agree, numbers that it asks, {number: class}, differences that are fine)"""
    old, argv = dict(os.environ), sys.argv
    for k in ("ACCEPT", "AGREE", "CLASS", "ODD", "ALL"): os.environ.pop(k, None)
    os.environ.update(TOP="0", MACOS=str(macos)); sys.argv = ["against.py", group, str(answers), str(cases)]; sys.path.insert(0, str(CALLS))
    try:
        with contextlib.redirect_stdout(io.StringIO()): g = runpy.run_path(str(CALLS / "against.py"))
    finally: os.environ.clear(); os.environ.update(old); sys.argv = argv; sys.path.remove(str(CALLS))
    asked = {int(n) for n, c in g["cases"].items() if not any(g["odd"](g["said"](a)) for a in c[4:]) and (n in g["mac"] or n in g["dar"])}
    assert len(asked) == g["count"]["asked"], "against.py leaves out other calls than this does"
    return g["agree"], asked, {int(n): c[0] for n, c in g["cases"].items()}, g["count"]["fine"]


def parts_of(kinds, numbers): return collections.Counter(kinds[n] for n in numbers)


def calls(group, answers=None, cases=None, macos=None, agree=None):
    macos = macos or CALLS / f"macos/{group}.tsv.xz"
    mac = {int(n): a for n, a in lines(macos).items()}; kinds = {n: kind(a) for n, a in mac.items()}; every = collections.Counter(kinds.values())
    trivial = every["nil"] + every["loose"]
    out = {"questions": len(mac), "nil": every["nil"], "loose": trivial, "informative": len(mac) - trivial, "nil %": share(every["nil"], len(mac)), "loose %": share(trivial, len(mac)), "kinds": dict(every.most_common()), "darling": {}}
    top = collections.Counter(mac.values()).most_common(5); out["commonest answers"] = [[a, n] for a, n in top]
    if answers and cases:
        right, asked, cls, fine = against(group, answers, cases, macos)
        out["darling"][Path(answers).stem] = held(kinds, right, asked) | {"fine": fine, "raw %": share(len(right) + fine, len(asked))}
        rows = collections.defaultdict(lambda: [0, 0, 0, 0])  # asked, right, informative, of these right
        for n in asked:
            if n not in kinds: continue
            r = rows[cls[n]]; say = kinds[n] not in ("nil", "loose"); r[0] += 1; r[1] += n in right; r[2] += say; r[3] += say and n in right
        out["classes"] = {c: dict(zip(("asked", "right", "informative", "informative right"), r)) for c, r in sorted(rows.items())}
    elif answers:
        other = {int(n): a for n, a in lines(answers).items()}
        sys.path.insert(0, str(CALLS)); clean = clean_of(); out["darling"][Path(answers).stem] = held(kinds, {n for n, a in mac.items() if clean(a) == clean(other.get(n))}, set(mac))
    else:
        for f in agree if agree is not None else sorted((CALLS / "agree").glob(f"{group}-*.txt")): out["darling"][f.stem] = held(kinds, agreed(f)[1])
    return out


def clean_of():
    """against.py compares while it is loaded; only its cleaning is wanted here"""
    text = (CALLS / "against.py").read_text(); g = {"re": re}
    exec(text[text.index("OUTSIDE = ["):text.index("def lines(")] + text[text.index("def clean("):text.index("def odd(")], g)
    return g["clean"]


def held(kinds, right, asked=None):
    p = parts_of(kinds, (n for n in right if n in kinds)); out = {"right": len(right), "right nil": p["nil"], "right loose": p["nil"] + p["loose"], "right informative": len(right) - p["nil"] - p["loose"], "of what is right, %, an empty shell gives": share(p["nil"], len(right)), "or a loose one": share(p["nil"] + p["loose"], len(right)),
           "right by kind": dict(p.most_common())}
    if asked is not None:
        a = parts_of(kinds, (n for n in asked if n in kinds)); say = sum(a.values()) - a["nil"] - a["loose"]
        out |= {"asked": len(asked), "raw %": share(len(right), len(asked)), "nil %": share(a["nil"], len(asked)), "informative": say, "informative %": share(out["right informative"], say)}
    return out


def between(kinds_all, right, asked):
    """Without the list of calls nobody knows which of macOS's answers against.py leaves out (odd values), only how many. (lowest, highest) informative score that fits; kinds_all: {informative, trivial}, right: the same of what agrees"""
    left = kinds_all["informative"] + kinds_all["trivial"] - asked
    most = min(kinds_all["informative"], asked - right["trivial"]); least = max(right["informative"], kinds_all["informative"] - left)
    return share(right["informative"], most), share(right["informative"], least)


# ---- the factory's questions: sessions with steps

def struct(v): return isinstance(v, list) and any(isinstance(x, (bool, int, float)) or isinstance(x, dict) and "f" in x or struct(x) for x in v)  # an object that is a number is {"n": 1}


def zero(v):
    """What a method gives that gives nothing, said as probe.m says it. v: macOS's answer, for the type of it"""
    if isinstance(v, (bool, int, float)): return 0
    if struct(v): return [zero(x) for x in v]
    if v == "void": return v
    if isinstance(v, dict):
        if "f" in v: return 0
        if v.keys() & {"union", "struct", "unknown", "none"}: return v  # what the runtime says of the method's type, or that there is none
        if "result" in v and "errors" in v: return {"result": zero(v["result"]), "errors": [None] * len(v["errors"])}
    return None


def bare(cls, v):
    """A new object of a class that knows nothing"""
    if isinstance(v, str): return ""
    if isinstance(v, list): return []
    if isinstance(v, dict):
        for k in ("dict", "set", "ordered"):
            if k in v: return {k: []}
        if "data" in v: return {"data": 0, "hex": ""}
        if "url" in v: return {"url": ""}
        if "c" in v: return {"c": cls, **({"text": ""} if "text" in v else {}), **({"value": zero(v["value"])} if "value" in v else {}), **({"has": {k: zero(x) for k, x in v["has"].items()} if isinstance(v["has"], dict) else v["has"]} if "has" in v else {})}
    return {"c": cls}


def told(arg, label, like):
    """An argument as the property says it afterwards; like: macOS's value"""
    if arg is None: return None
    if isinstance(arg, dict) and "slot" in arg: return {"is": arg["slot"]}
    if isinstance(arg, (bool, int, float)): return {"n": arg} if isinstance(like, dict) and "n" in like else arg
    return arg if struct(like) else {"is": label}


def empty_shell(session, model, getters={}):
    """What this shell says to a session's steps, in probe.m's words"""
    out, slots = [], {}
    for k, (s, mac) in enumerate(zip(session["steps"], session["said"])):
        do, on = s["do"], s.get("on"); o = slots.get(on)
        slot = isinstance(on, str) and (on in slots or on[:1].islower())  # classes are written with a capital
        names = s.get("look") if do == "call" else s.get("names") if do == "look" else None
        names = getters.get(names, []) if isinstance(names, str) else names or []
        if do == "value": slots[s["as"]] = {} if mac else None; said = mac  # the questioner's own argument
        elif do == "has": said = mac  # names only
        elif do == "wait": said = []
        elif do == "const": said = {n: zero(v) for n, v in mac.items()} if isinstance(mac, dict) else mac
        elif do == "fn": said = zero(mac)
        elif do == "new":
            if model == "nil" or isinstance(mac, dict) and "none" in mac: said = zero(mac) if mac != "void" else None
            else:
                inner = mac["result"] if isinstance(mac, dict) and "result" in mac else mac
                said = bare(s["on"], inner); slots[s["as"]] = {}
                if inner is not mac: said = {"result": said, "errors": [None] * len(mac["errors"])}
        elif slot and o is None: said = {"none": "class" if do == "call" else "object"}
        elif do == "look": said = {n: o.get(n, zero(v)) for n, v in mac.items()} if isinstance(mac, dict) and "none" not in mac else {}
        elif do == "call":
            whole = isinstance(mac, dict) and "said" in mac and "now" in mac; given = mac["said"] if whole else mac; now = {}
            said, sel = zero(given), s["sel"]
            if model == "echo" and o is not None and not s.get("args") and sel in o: said = o[sel]
            if model == "echo" and o is not None and (m := re.fullmatch(r"set([A-Z]\w*):", sel)) and len(s.get("args") or ()) == 1:
                x = m[1][0].lower() + m[1][1:]; seen = mac["now"] if whole and isinstance(mac["now"], dict) else {}
                at = next((n for n in (x, "is" + m[1], m[1]) if n in seen), None) or next((n for n in (x, "is" + m[1], m[1]) if n in names), x)
                new = told(s["args"][0], f"{k}.0", seen.get(at)); old = o.get(at)
                if (new or None) != (old or None) and at in (names or seen): now = {at: new}
                o[at] = new
            if whole: said = {"said": said, "now": now}
        elif do in ("copy", "mutable"):
            said = mac if isinstance(mac, dict) and "none" in mac else {"itself": False, "kind": session["c"].split("+")[0]}; slots[s["as"]] = dict(o or {})
        elif do == "code": said = mac if isinstance(mac, dict) and "none" in mac else {"secure": False, "kind": session["c"].split("+")[0]}; slots[s["as"]] = {}
        elif do == "same": said = {"none": "object"} if slots.get(s["with"]) is None else {"equal": on == s["with"], "hash": on == s["with"], "itself": on == s["with"]}
        else: said = None
        out.append(said)
    return out


def questions(sessions):
    """Every question that ask.score counts: (session, step), step -1 for how it ended"""
    for s in sessions:
        for k, a in enumerate(s["said"]):
            if a != {"varies": 1}: yield s["id"], k
        if s.get("end"): yield s["id"], -1


def wrong(ask, sessions, got, fixed):
    out = set(); same, of = ask.score(sessions, got, lambda s, k, *_: out.add((s["id"], k)), fixed)
    out |= {(s["id"], -1) for s in sessions if s.get("end") and got.get(s["id"], {}).get("end") != s["end"]}
    assert len(out) == of - same, "ask.score counts in another way than this does"
    return out


def text_for_text(s, k):
    """A text came back where another text was given. ask.differences lets "the text that was given" (is) stand for any text or number, whether it is that one or not. Counted only where it isn't"""
    a, step = s["said"][k], s["steps"][k]
    if isinstance(a, dict) and "said" in a and "now" in a: a = a["said"]
    given = [x for x in step.get("args") or () if isinstance(x, str)]
    return step["do"] == "call" and isinstance(a, str) and a != "void" and bool(given) and a not in given


def framework(ask, sessions, fixed, getters={}, got=None):
    every = set(questions(sessions)); miss = {m: wrong(ask, sessions, {s["id"]: {"said": empty_shell(s, m, getters)} for s in sessions}, fixed) for m in MODELS}
    says = set.intersection(*miss.values()); by = {s["id"]: s for s in sessions}
    row = {"questions": len(every), **{m: len(every) - len(miss[m]) for m in MODELS}, "informative": len(says), "unlike": 0, "twice": 0, "any text passes": 0}
    seen = set()
    for i, k in every:
        s = by[i]
        if k < 0: seen.add((i, k)); continue
        seen.add((s["c"], hashlib.md5(json.dumps(s["steps"][:k + 1], sort_keys=True).encode()).digest()))
        row["any text passes"] += text_for_text(s, k)
        row["twice"] += k > 0 and s["steps"][k]["do"] == "look" and s["steps"][k - 1]["do"] == "new" and isinstance(s["said"][k - 1], dict) and s["said"][k - 1].get("has") == s["said"][k]
    row["unlike"] = len(seen)
    classes = collections.defaultdict(lambda: [0, 0])
    for i, k in every: classes[by[i]["c"]][0] += 1; classes[by[i]["c"]][1] += (i, k) in says
    row["_classes"] = {c: {"questions": a, "informative": b} for c, (a, b) in classes.items()}
    row["_steps"] = collections.Counter(("end" if k < 0 else by[i]["steps"][k]["do"], (i, k) in says) for i, k in every)
    if got is not None:
        bad = wrong(ask, sessions, got, fixed)
        row |= {"right": len(every - bad), "informative right": len(says - bad), "raw %": share(len(every - bad), len(every)), "informative %": share(len(says - bad), len(says))}
    return row


def total(rows):
    out = {k: sum(r.get(k, 0) for r in rows) for k in ("questions", *MODELS, "informative", "unlike", "twice", "any text passes")}  # unlike: different questions; twice: looked at again at once, the same answer
    if rows and all("right" in r for r in rows):
        out |= {k: sum(r[k] for r in rows) for k in ("right", "informative right")}; out |= {"raw %": share(out["right"], out["questions"]), "informative %": share(out["informative right"], out["informative"])}
    return out | {f"{m} %": share(out[m], out["questions"]) for m in MODELS}


def factory(recording="learned", answers=None, says="", only=None):
    ask = module("ask", RECORDING=recording); fixed, rows = ask.immutable(), {}
    for f in sorted((OBJC / recording).glob("*.jsonl.xz")):
        w = f.name.split(".")[0]
        if only and w not in only: continue
        got = None
        if answers and not (p := Path(answers, w, f"here{says}.jsonl")).exists(): continue
        elif answers: got = ask.heard(p)
        head, sessions = ask.read(f); rows[w] = framework(ask, sessions, fixed, head.get("getters") or {}, got)
        rows[w]["recording"] = hashlib.sha256(f.read_bytes()).hexdigest()[:8]
    out = {"all": total(list(rows.values()))}; steps = sum((r.pop("_steps") for r in rows.values()), collections.Counter())
    out["by step"] = {d: {"questions": steps[d, True] + steps[d, False], "informative": steps[d, True]} for d in sorted({d for d, _ in steps})}
    out["classes"] = {f"{w} {c}": x for w, r in rows.items() for c, x in r.pop("_classes").items()}
    if recording == "learned" and not answers and not only:  # what the committed scores can mean
        out["scores"] = {}
        for l in ask.SCORES.read_text().splitlines():
            w, right, of, *which = l.split("\t"); r = rows.get(w); right, of = int(right), int(of)
            fits = r and r["questions"] == of and which in ([], [r["recording"]])
            out["scores"][w] = {"right": right, "of": of, "raw %": share(right, of), "the same recording": bool(fits), **({f"{m} %": share(r[m], of) for m in MODELS} | {"informative": r["informative"], "informative % at least": share(max(0, right - (of - r["informative"])), r["informative"]), "at most": share(min(right, r["informative"]), r["informative"])} if fits else {})}
    return out | {"frameworks": rows}


# ---- learned/real: retrace.py report

def real(answers=None, says="-real", folder=None):
    """The number of retrace.py's report (faults), and what becomes of it if the questions behind the first wrong answer of a program count too"""
    folder = Path(folder or OBJC / "learned/real"); ask = module("ask"); fixed = ask.immutable(); programs = {f.name.split(".")[0]: ask.read(f) for f in sorted(folder.glob("*.jsonl.xz"))}
    n = sum(len(s) for _, s in programs.values())
    if answers: programs = {w: x for w, x in programs.items() if Path(answers, w, f"here{says}.jsonl").exists()}
    out = {"programs": n, "asked": sum(len(s) for _, s in programs.values())}
    old = dict(os.environ)
    def one(name, got):
        with tempfile.TemporaryDirectory() as t:
            for w, said in got.items(): (p := Path(t, "factory/objc", w)).mkdir(parents=True); (p / "here.jsonl").write_text("".join(json.dumps({"id": i, **x}) + "\n" for i, x in said.items()))
            os.environ["LAB"] = t; m = module("ask"); r = module("retrace"); r.REAL = folder; r.ask = m
            found, (same, of) = r.faults()
        whole = right = strict = 0; good = set()
        for w, (_, sessions) in programs.items():
            for s in sessions:
                said = got.get(w, {}).get(s["id"], {"said": []})["said"]
                for k, a in enumerate(s["said"]):
                    step = s["steps"][k]
                    if a == {"varies": 1} or step.get("as") in s.get("invented", ()) or step.get("on") in s.get("invented", ()) or step.get("on") in r.PLACES or s["c"] in r.PLACES or step["do"] == "look": continue
                    b = r.even(said[k]) if k < len(said) else {"none": "answer"}; whole += 1
                    differs = m.differences(r.even(a), b, fixed, s["c"], ""); strict += not differs
                    if not differs or step["do"] == "call" and all(at for _, at, _, _ in differs): right += 1; good.add((w, s["id"], k))  # as faults: of what a call gives only its class counts
        return good, {"right": same, "of": of, "%": share(same, of), "different faults": len(found), "all questions": whole, "right of all": right, "% of all": share(right, whole), "% of all, every property": share(strict, whole)}
    try:
        nothing, sets = {}, []
        for m in MODELS:
            good, nothing[m] = one(m, {w: {s["id"]: {"said": empty_shell(s, m, head.get("getters") or {})} for s in sessions} for w, (head, sessions) in programs.items()}); sets.append(good)
        easy = set.union(*sets); every = nothing["nil"]["all questions"]; out |= {"shells": nothing, "questions": every, "informative": every - len(easy), "informative share %": share(every - len(easy), every)}
        # how the questions lie: which messages, and what each app would see
        sent, last, void = collections.Counter(), {}, 0
        r = sys.modules["retrace"]
        for w, (_, sessions) in programs.items():
            for s in sessions:
                for k, a in enumerate(s["said"]):
                    step = s["steps"][k]
                    if a == {"varies": 1} or step["do"] == "look" or step.get("as") in s.get("invented", ()) or step.get("on") in s.get("invented", ()) or step.get("on") in r.PLACES or s["c"] in r.PLACES: continue
                    sent[step.get("sel", "(value)")] += 1; void += a == "void"
                    if k == max((j for j, t in enumerate(s["steps"]) if t["do"] != "look"), default=-1): last.setdefault((s["c"], s["m"]), [set(), []]); last[s["c"], s["m"]][0].update(s["apps"]); last[s["c"], s["m"]][1].append((w, s["id"], k) in easy)
        half = whole = 0
        for _, n in sent.most_common():
            whole += n; half += 1
            if whole * 2 >= every: break
        weight = sum(len(a) for a, _ in last.values())
        out["void"] = void; out["weighting"] = {"different selectors": len(sent), "selectors that hold half of the questions": half, "commonest": sent.most_common(12), "messages that apps end a program with": len(last),
                            "empty shells right, each program's own message %": share(sum(sum(e) for _, e in last.values()), sum(len(e) for _, e in last.values())), "each message once %": share(sum(sum(e) / len(e) for _, e in last.values()), len(last)),
                            "each message by its apps %": share(sum(len(a) * sum(e) / len(e) for a, e in last.values()), weight)}
        if answers:
            good, now = one("darling", {w: ask.heard(Path(answers, w, f"here{says}.jsonl")) for w in programs}); out["darling"] = now | {"informative right": len(good - easy), "informative %": share(len(good - easy), every - len(easy))}
    finally: os.environ.clear(); os.environ.update(old)
    return out


# ---- the command

def pairs(some): return dict(x.split("=", 1) for x in some or ())


def show(out, most):
    for g, r in out.get("calls", {}).items():
        print(f"calls {g}: {r['questions']} answers of macOS; an empty shell gives {r['nil']} ({r['nil %']} %), a loose one up to {r['loose']} ({r['loose %']} %); {r['informative']} say something")
        for name, d in r["darling"].items(): print(f"   {name}: {d['right']} right, {d['right informative']} of them informative ({d['of what is right, %, an empty shell gives']} % of what is right is nil, 0 or nothing changed)" + (f"; raw {d['raw %']} %, informative {d['informative %']} % of {d['informative']}" if "raw %" in d else ""))
    for n in ("factory", "fresh"):
        if n not in out: continue
        r = out[n]; a = r["all"]
        print(f"{n}: {a['questions']} questions, {a['unlike']} different; right for nothing: " + ", ".join(f"{m} {a[m + ' %']} %" for m in MODELS) + f"; {a['informative']} informative ({share(a['informative'], a['questions'])} %)" + (f"; Darling raw {a['raw %']} %, informative {a['informative %']} %" if "right" in a else ""))
        for w, x in r.get("scores", {}).items(): print(f"   {w:14} {x['raw %']:5} % of {x['of']}" + (f"; shells {' / '.join(str(x[m + ' %']) for m in MODELS)} %; informative {x['informative']}: between {x['informative % at least']} and {x['at most']} % right" if x["the same recording"] else "; another recording than the committed one"))
        for w, x in sorted(r["frameworks"].items(), key=lambda x: -x[1]["questions"])[:most]: print(f"   {w:28} {x['questions']:6}  " + "  ".join(f"{m} {share(x[m], x['questions']) or 0:5}" for m in MODELS) + f"  informative {x['informative']:6}" + (f"  raw {x['raw %']} informative {x['informative %']}" if "right" in x else ""))
    if r := out.get("real"):
        print(f"real: {r['programs']} programs; {r['questions']} questions, {r['informative']} informative ({r['informative share %']} %)")
        for m, x in [*r["shells"].items(), *([("Darling", r["darling"])] if "darling" in r else [])]: print(f"   {m:8} retrace.py would say {x['%']} % ({x['right']} of {x['of']}); of all questions {x['% of all']} %, every property the same {x['% of all, every property']} %" + (f"; informative {x['informative %']} %" if "informative %" in x else ""))
        w = r["weighting"]; print(f"   {w['selectors that hold half of the questions']} of {w['different selectors']} selectors hold half of the questions: " + ", ".join(f"{s} {n}" for s, n in w["commonest"][:8]))


def run(what=("calls", "factory", "fresh", "real"), answers=(), cases=(), says=None, recording=None):
    out, a, c = {}, pairs(x for x in answers if "=" in x), pairs(cases); folder = next((x for x in answers if "=" not in x), None)
    if "calls" in what: out["calls"] = {g: calls(g, a.get(g), c.get(g)) for g in ("foundation", "appkit")}
    if "factory" in what: out["factory"] = factory("learned", folder, says or "")
    if "fresh" in what: out["fresh"] = factory("learned/fresh", folder, says or "")
    if "real" in what: out["real"] = real(folder, says if says is not None else "-real", recording)
    return out


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("what", nargs="*", help="calls, factory, fresh, real; without: all four"); p.add_argument("--answers", action="append", default=[]); p.add_argument("--cases", action="append", default=[])
    p.add_argument("--says"); p.add_argument("--recording", help="real: another folder than learned/real (an older state of it, from git archive)"); p.add_argument("--frameworks", type=int, default=12); p.add_argument("--json")
    o = p.parse_args(); found = run(o.what or ("calls", "factory", "fresh", "real"), o.answers, o.cases, o.says, o.recording); show(found, o.frameworks)
    if o.json: Path(o.json).write_text(json.dumps(found, indent=1, ensure_ascii=False) + "\n")
