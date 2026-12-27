"""edges.py [FRAMEWORK|CLASS...]: what the factory could not write by itself, the most wanted first: every method that is only there to say so, why no rule was found for it, and how many of the surveyed apps send it.
With names, each one comes with its declaration and with what macOS answered, which is all that a person needs to write it into edges/FRAMEWORK/CLASS.m (one method after another, nothing else; helpers before the first).
What is written there takes the place of what the factory would write, and is held against macOS's answers like everything else.

TOP=n: so many (40). FACTS=n: so many of macOS's answers to each (6). ALL=1: also what no app sends. In the lab, after assemble.py: it left report.json."""
import collections, json, os, sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parent.parent)]
from ask import learned
from interface import HEADS, Interface, getter, setter

SHARE = HEADS.parent
WORK = Path(os.environ.get("LAB", "/srv/lab")) / "factory/objc"


def users():
    """({selector: apps that send it}, {framework: apps that need it by name}, {class: apps that name it})"""
    sent, need, named = collections.defaultdict(set), collections.defaultdict(set), collections.defaultdict(set)
    for f in sorted((SHARE / "demand").glob("*.json")):
        app = json.loads(f.read_text())
        for part in ("hard", "weak"):
            for library, names in app.get(part, {}).items():
                need[library.split("/")[-1]].add(f.stem)
                for n in names:
                    if "_OBJC_CLASS_$_" in n: named[n.split("$_")[-1]].add(f.stem)
        for n in app.get("sent", []): sent[n].add(f.stem)
    return sent, need, named


def edges(frameworks=()):
    """[(apps, framework, class, method, kind, why)]"""
    sent, need, named = users()
    out = []
    for report in sorted(WORK.glob("*/report.json")):
        w = report.parent.name
        if frameworks and w not in frameworks or not (report.parent / "about.json").exists(): continue  # without about.json: never laid down
        for cls, methods in json.loads(report.read_text()).get("methods", {}).items():
            on = cls.split("+")[0]
            for m, (kind, why) in methods.items():
                if kind not in ("open", "unseen"): continue
                apps = sent.get(m[1:], set()) & (need.get(w, set()) | named.get(on, set()))
                if re_common(m[1:]): apps &= named.get(on, set())  # what many classes have counts only for apps that name this one
                out.append((sorted(apps), w, on, m, kind, why))
    return sorted(out, key=lambda x: (-len(x[0]), x[1], x[2], x[3]))


def re_common(sel):
    global SHARED
    if SHARED is None:
        SHARED = collections.Counter()
        for c in Interface().classes.values():
            for m in c["has"]:
                for s in ([getter(m), setter(m)] if m["k"] == "p" else [m["n"]]):
                    if s: SHARED[s] += 1
    return SHARED[sel] > 1


SHARED = None


def declaration(i, cls, m):
    """How the method is declared, as an implementation begins it"""
    from write import words
    for c in i.above(cls):
        for x in i.classes[c]["has"] + [y for p in i.classes[c]["of"] for q in i.adopted(p) for y in i.protocols[q]["has"]]:
            if x["k"] == "p" and m[1:] == getter(x): return f"{m[0]} ({words(x['t'])}){m[1:]}"
            if x["k"] == "p" and m[1:] == setter(x): return f"{m[0]} (void){m[1:-1]}:({words(x['t'])}){x['n']}"
            if x["k"] == m[0] and x["n"] == m[1:]: return f"{m[0]} ({words(x['t'])})" + (" ".join(f"{p}:({words(t)}){n or 'value'}" for p, (t, n) in zip(x["n"].split(":"), x["args"])) if x["args"] else x["n"])
    return m


def facts(sessions, cls, m, most):
    """What macOS said when it was asked, in a few lines"""
    out, short = [], lambda x: json.dumps(x, ensure_ascii=False)[:220]
    for s in sessions:
        if s["c"].split("+")[0] != cls: continue
        for step, said in zip(s["steps"], s["said"]):
            if step.get("sel") != m[1:]: continue
            line = f"      {short(step.get('args', []))} => {short(said)}"
            if line not in out: out.append(line)
        if s["q"].startswith("make") and s["m"] == m and len(s["said"]) > 1: out.append(f"        then it says {short(s['said'][-1])}")
    return out[:most] + ([f"      ... and {len(out) - most} more: ask.py show {cls} {m[1:]}"] if len(out) > most else [])


def main(names):
    i = Interface()
    frameworks = [n for n in names if n in i.files] or sorted({i.classes[n]["by"] for n in names if n in i.classes})
    found = [e for e in edges(frameworks) if not names or e[1] in names or e[2] in names]
    count = collections.Counter(bool(e[0]) for e in found)
    print(f"{len(found)} methods only say that they aren't written; {count[True]} of them are sent by surveyed apps")
    if not os.environ.get("ALL"): found = [e for e in found if e[0]]
    said = {}
    for apps, w, cls, m, kind, why in found[:int(os.environ.get("TOP", 40))]:
        print(f"{len(apps):4} {w:22} {m[0]}[{cls} {m[1:]}]  {why[:120]}  ({' '.join(apps[:4])}{' ...' if len(apps) > 4 else ''})")
        if not names: continue
        if w not in said: said[w] = learned(w)[1] if (Path(__file__).parent / f"learned/{w}.jsonl.xz").exists() else []
        print("     " + declaration(i, cls, m))
        for line in facts(said[w], cls, m, int(os.environ.get("FACTS", 6))): print(line)


if __name__ == "__main__":
    main(sys.argv[1:])
