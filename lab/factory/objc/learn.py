"""learn.py: the factory looks for its own mistakes and mends them. Its rules are guesses made from a few questions each. Here macOS gets histories that nobody thought of (ask.py: fresh), every step of an answer is held against
the rule for that step, and what a rule got wrong becomes one more example that the rule is made from. No Darling, no compiler: a rule can be tried in Python.

A step is always tried on the state that macOS was in before it, not on the one that our own rules would have led to. So the first mistake of a history doesn't hide the later ones, and each counts for the rule that made it.

    learn.py check FRAMEWORK...|all [N]     how the rules do on the histories that they were never made from (learned/fresh), and the N most frequent mistakes. FOUND=0: as the rules were before they learned from histories
    learn.py rounds FRAMEWORK...|all        ROUNDS=4 EACH=8: asks macOS new histories (SEED), keeps them (learned/found), makes the rules again; after each round, check. learned/fresh is never learned from: it is the measure

On the Mac with the lab's macOS machine running (NAME=ask), SHARE=folder with the headers' facts."""
import collections, json, lzma, os, re, subprocess, sys, tempfile, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path[:0] = [str(HERE)]
import ask
from explain import alike, steps_of, unclear
from interface import Interface, getter, setter
from unseen import fits
from write import Known, Writer, as_given

FRESH, FOUND = HERE / "learned/fresh", HERE / "learned/found"


class Rules:
    """What the factory would write for a class, as rules that can be tried"""
    def __init__(self, interface=None, known=None):
        self.i = interface or Interface()
        self.known = known or Known(self.i)
        self.writers, self.memo, self.own = {}, {}, {}

    def writer(self, framework):
        if framework not in self.writers:
            w = self.writers[framework] = Writer(self.i, self.known, framework)
            for c in w.asker.classes:
                if self.i.classes[c].get("own"): w.by[c] = w.by[self.i.classes[c]["adds"]]
        return self.writers[framework]

    def member(self, cls, sel):
        """(the class whose rule counts, the property or method): what a selector means for an object of this class"""
        k = cls, sel
        if k in self.memo: return self.memo[k]
        self.memo[k] = None
        for c in self.i.above(cls):
            if c not in self.i.classes: continue
            w = self.writer(self.i.classes[c]["by"])
            for m in w.asker.members(c):
                if m["k"] == "p" and "class" not in m["is"] and setter(m) == sel or m["k"] == "-" and m["n"] == sel:
                    if c == cls or any((x["k"], x["n"]) == (m["k"], m["n"]) for x in self.i.classes[c]["has"]): self.memo[k] = c, m; return self.memo[k]
        return None

    def rule(self, cls, sel):
        """{"out": rule, "error": rule, "now": {property: rule}}, or None: no rule"""
        got = self.member(cls, sel)
        if not got: return None
        c, m = got
        for at in [cls] + [x for x in self.i.above(cls)[1:] if x in self.i.classes]:  # the nearest class that was asked
            w = self.writer(self.i.classes[at]["by"])
            if m["k"] == "p":
                x = w.setters(at).get(m["n"])
                if x: return {"out": x["out"], "error": None, "now": {**({getter(m): x["rule"]} if x["rule"] is not None else {}), **x["also"]}, "lost": x["lost"], "p": m}
            elif x := w.calls(at, m): return {"out": x.get("out"), "error": x.get("error"), "now": x.get("now", {}), "lost": [x["lost"]] if x.get("lost") else [], "m": m}
            if at == c: break
        return None

    def holds(self, rule, args, before, value):
        """Does the rule say what macOS said? One that was only found by taking any object of a class for the copy (near) is held against that again"""
        if rule is None: return None
        told = self.known.told
        told.lax = bool(getattr(rule, "near", False))
        try: return bool(fits(self.known.explainer, rule, {"args": args, "before": before, "value": value}))
        except (KeyError, IndexError): return False
        finally: told.lax = False

    def mine(self, cls):
        """What the framework of this class declares itself. The rest comes from another one, PDFView's frame from NSView: whether that is right is a question to that one"""
        if cls not in self.own:
            by = self.i.classes[cls]["by"]
            self.own[cls] = {getter(m) if m["k"] == "p" else m["n"] for c in self.i.above(cls) if c in self.i.classes and self.i.classes[c]["by"] == by for m in self.i.classes[c]["has"]}
        return self.own[cls]

    def derived(self, cls, after, args):
        """[(property, does it follow, the rule, macOS's value)] for all that follow from the others in this state"""
        now, out = as_given(after, args), []
        for g, v in now.items():
            if g not in self.mine(cls) or unclear(v) or (r := self.known.follows(cls, g)) is None: continue
            out.append((g, self.holds(r, [], {h: x for h, x in now.items() if h != g}, v), r, v))
        return out

    def tried(self, step):
        """[(what: "it gives" or a property, True | False | None, the rule, macOS's value)]: None is no rule"""
        kind, cls, sel, args, before, said, after = step
        out = []
        if kind == "make":
            sign = "-"
            mk = self.known.makers(cls).get("-" + sel) or self.known.makers(cls).get("+" + sel)
            if not mk: return [("it gives", None, None, said)]
            out.append(("it gives", self.holds(mk["out"], args, {}, said), mk["out"], said))
            out += (rest := self.derived(cls, after, args) if after else [])
            rest = {x[0] for x in rest}
            for f, v in (after or {}).items():
                if unclear(v) or f in rest or f not in self.mine(cls): continue
                r = mk["fields"].get(f)
                out.append((f, self.holds(r, args, {}, v), r, v))
            return out
        r = self.rule(cls, sel)
        if r is None: return [("it gives", None, None, said)]
        given, wrong = said, None
        if isinstance(said, dict) and "errors" in said:
            wrong, given = said["errors"][0] if said["errors"] else None, said["result"]
            if r["error"] is not None: out.append(("its error", self.holds(r["error"], args, before, wrong), r["error"], wrong))
        value = ("done" if not (isinstance(given, dict) and "x" in given) else given) if "p" in r else given
        out.append(("it gives", self.holds(r["out"], args, before, value), r["out"], value))
        if isinstance(given, dict) and "x" in given: return out
        out += (rest := self.derived(cls, after, args))
        rest = {x[0] for x in rest}
        for f, v in after.items():
            if unclear(v) or unclear(before.get(f)) or f in rest or f not in self.mine(cls): continue
            rule = r["now"].get(f)
            same = f in before and alike(before[f], v)
            if rule is None and (same or f not in before):
                if same: out.append((f, True, "stays", v))
                continue
            out.append((f, self.holds(rule, args, before, v) if rule is not None else (None if f in r["lost"] else False), rule or "stays", v))
        return out


def shorter(x, n=90):
    s = json.dumps(x, ensure_ascii=False) if not isinstance(x, str) else x
    return s if len(s) <= n else s[:n - 1] + "…"


def histories(framework, where=FRESH):
    f = where / f"{framework}.jsonl.xz"
    return ask.read(f)[1] if f.exists() else []


def check(rules, frameworks, where=FRESH, show=0, quiet=False):
    """How many answers of those histories the rules give. {framework: Counter}"""
    every, faults = {}, collections.defaultdict(list)
    for w in frameworks:
        n = every[w] = collections.Counter()
        for s in histories(w, where):
            for step in steps_of(s):
                got = rules.tried(step)
                whole = [ok for _, ok, r, _ in got]
                n["steps"] += 1
                n["steps right"] += all(whole)
                for what, ok, r, v in got:
                    if r == "stays" and ok: n["stays"] += 1; continue
                    n["right" if ok else "no rule" if ok is None else "wrong"] += 1
                    if not ok: faults[step[1], step[2], what].append((ok, r, v, step, s["id"]))
        if not quiet and n["steps"]: print(f"{w:28} {n['steps right']:5} of {n['steps']:5} steps wholly right ({100 * n['steps right'] / n['steps']:5.1f} %); answers: {n['right']} right, {n['wrong']} wrong, {n['no rule']} without a rule", flush=True)
    all_ = sum(every.values(), collections.Counter())
    if all_["steps"]: print(f"{'all':28} {all_['steps right']:5} of {all_['steps']:5} steps wholly right ({100 * all_['steps right'] / all_['steps']:5.1f} %); answers: {all_['right']} right, {all_['wrong']} wrong, {all_['no rule']} without a rule ({100 * all_['right'] / max(1, all_['right'] + all_['wrong'] + all_['no rule']):.1f} % right)", flush=True)
    for (c, sel, what), some in sorted(faults.items(), key=lambda x: -len(x[1]))[:show]:
        ok, r, v, step, _ = some[0]
        print(f"{len(some):4} {'no rule' if ok is None else 'wrong  '} {c} {sel} {what}: rule {shorter(repr(r) if not isinstance(r, str) else r, 110)}; macOS {shorter(v)}; with {shorter([a for a, _ in step[3]], 120)}")
    return every, faults


if __name__ == "__main__":
    what, *names = sys.argv[1:] or sys.exit(__doc__)
    show = int(names.pop()) if names and names[-1].isdigit() else 0
    begin = time.monotonic()
    rules = Rules()
    if names == ["all"]: names = sorted(f.name.split(".")[0] for f in FRESH.glob("*.jsonl.xz"))
    if what == "check":
        check(rules, names, show=show)
        print(f"{time.monotonic() - begin:.0f} s")
    else: sys.exit(__doc__)
