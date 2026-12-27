"""used.py USED.json [ANSWERS]: what real apps really use of the public frameworks, and how well Darling does just that. USED.json is {"-Class selector": [apps]} (farm/used.py counts: what the recorder wrote down in a run of
the 90 apps); ANSWERS names Darling's answers in LAB/factory/objc/X/hereANSWERS.jsonl (ask.py here, SAYS=-now).

Each method that an app sent belongs to the public class that declares it, or to nobody public. Of those that are public: has macOS been asked, and is what Darling says the same? A method is right if all that was asked of
it came out as on macOS. This is the list by which work on Darling's own classes is chosen: what is wrong, and how many apps meet it."""
import collections, json, os, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
sys.dont_write_bytecode = True
import ask
from interface import Interface, getter, setter

LAB = Path(os.environ.get("LAB", "/srv/lab"))


def members(sessions, got, fixed):
    """{(class, "-selector"): [right, wrong, (macOS, Darling, session)]}: of each step the member that it asks about, not what else the object says after it"""
    out = {}
    def note(c, m, a, b, s):
        row = out.setdefault((c, m), [0, 0, None])
        bad = bool(ask.differences(a, b, fixed))
        row[bad] += 1
        if bad and row[2] is None: row[2] = a, b, s["id"]
    for s in sessions:
        g = got.get(s["id"], {"said": []})["said"]
        cls = s["c"].split("+")[0]
        for k, (step, said) in enumerate(zip(s["steps"], s["said"])):
            if said == {"varies": 1}: continue
            ours = g[k] if k < len(g) else None
            if step["do"] in ("new", "call"):
                sign = "+" if step["do"] == "call" and isinstance(step.get("on"), str) and step["on"][:1].isupper() else "-"
                a, b = said, ours
                if isinstance(a, dict) and "now" in a: a, b = a["said"], b.get("said") if isinstance(b, dict) else None
                if isinstance(a, dict) and "has" in a: a = {x: y for x, y in a.items() if x != "has"}; b = {x: y for x, y in b.items() if x != "has"} if isinstance(b, dict) else b
                note(cls, sign + step["sel"], a, b, s)
            for box in ("has", "now", None):
                a = said.get(box) if box and isinstance(said, dict) else said if box is None and step["do"] == "look" else None
                if not isinstance(a, dict): continue
                b = ours.get(box) if box and isinstance(ours, dict) else ours if box is None else None
                for p, v in a.items():
                    if v == {"varies": 1}: continue
                    note(cls, "-" + p, v, b.get(p, {"none": "answer"}) if isinstance(b, dict) else {"none": "answer"}, s)
    return out


def main(used, answers=""):
    i, use = Interface(), {m: set(a) for m, a in json.loads(Path(used).read_text()).items() if m}
    apps = set().union(*use.values())
    declared = {}  # {"-sel": {class: framework}}
    for c, x in i.classes.items():
        on = x.get("adds", c)
        for m in x["has"]:
            names = [("+" if "class" in m["is"] else "-") + getter(m)] + ([("+" if "class" in m["is"] else "-") + setter(m)] if setter(m) else []) if m["k"] == "p" else [m["k"] + m["n"]]
            for n in names: declared.setdefault(n, {}).setdefault(on, m.get("by") or x["by"])
    protocols = {n: p for p, x in i.protocols.items() for m in x["has"] for n in ([m["k"] + m["n"]] if m["k"] in "+-" else ["-" + getter(m)])}
    kinds = collections.Counter(); by = {}
    for m, some in use.items():
        head, _, sel = m.partition(" ")
        sign, cls = head[0], head[1:]
        home = declared.get(sign + sel, {})
        up = [c for c in (i.above(cls) if cls in i.classes else [cls]) if c in home]
        if up: by.setdefault((up[0], sign + sel), set()).update(some); kinds["public"] += 1
        elif home: kinds["public name on a class of Darling's own, or a category's"] += 1; by.setdefault((sorted(home)[0] if len(home) == 1 else "?", sign + sel), set()).update(some)
        elif sign + sel in protocols: kinds["of a protocol"] += 1
        else: kinds["private: Darling's own insides"] += 1
    print(f"{len(apps)} apps sent {len(use)} different methods: " + ", ".join(f"{v} {k}" for k, v in kinds.most_common()))
    fixed, verdict = ask.immutable(), {}
    for f in sorted(ask.LEARNED.glob("*.jsonl.xz")):
        w = f.name.split(".")[0]
        got = ask.heard(LAB / f"factory/objc/{w}/here{answers}.jsonl")
        if not got: continue
        for k, row in members(ask.learned(w)[1], got, fixed).items():
            old = verdict.setdefault(k, [0, 0, None]); old[0] += row[0]; old[1] += row[1]; old[2] = old[2] or row[2]
    rows, count = [], collections.Counter()
    for (c, m), some in by.items():
        v = verdict.get((c, m)) or verdict.get((c, "-" + m[4:5].lower() + m[5:-1])) if m.startswith("-set") and m.endswith(":") else verdict.get((c, m))
        state = "not asked" if v is None else "right" if not v[1] else "wrong"
        count[state] += 1
        rows.append((len(some), state, c, m, v))
    print(f"{len(by)} public ones: " + ", ".join(f"{v} {k} ({100 * v / len(by):.0f} %)" for k, v in count.most_common()))
    print(f"weighed by the apps that use them: " + ", ".join(f"{k} {100 * sum(n for n, s, *_ in rows if s == k) / sum(n for n, *_ in rows):.0f} %" for k in count))
    out = [{"apps": n, "state": s, "class": c, "method": m, "right": v and v[0], "wrong": v and v[1], "macOS": v and v[2] and v[2][0], "Darling": v and v[2] and v[2][1]} for n, s, c, m, v in sorted(rows, key=lambda x: (-x[0], x[2], x[3]))]
    to = Path(os.environ.get("OUT") or "used-verdicts.json"); to.write_text(json.dumps(out))
    short = lambda x: json.dumps(x, ensure_ascii=False)[:90]
    for r in [r for r in out if r["state"] == "wrong"][:int(os.environ.get("SHOW") or 60)]: print(f"{r['apps']:4} {r['method'][0]}[{r['class']} {r['method'][1:]}]  {r['wrong']} of {r['wrong'] + r['right']} wrong: macOS {short(r['macOS'])} | Darling {short(r['Darling'])}")


if __name__ == "__main__": main(*(sys.argv[1:] or sys.exit(__doc__)))
