"""unseen.py [FRAMEWORK...]: how often are the factory's rules right about what they have not seen? A score that is taken on the answers a rule was made from says only that the rule fits them. Here every rule is learned
again without one of its cases (and without every case that was asked in the same words), and then has to say what macOS answered there. No Darling and no building: a minute or two for all frameworks.

What it counts: "right", "wrong", and "no rule" (without that case nothing fits, so nothing would have been written: honest, but a gap). "Nothing" stands for rules that always give nil, 0, NO or no more than an object
("one"): they are right easily, so they are counted apart. MOST=n: so many cases of each rule are tried (5); SHOW=n: so many wrong ones are shown; ASKED=file: writes the wrong and missing ones for a next round of questions."""
import collections, json, multiprocessing, os, random, sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path[:0] = [str(Path(__file__).resolve().parent)]
import explain, synth, write
from explain import Const, Either, Explainer, Table, echo, key
from interface import Interface

MOST = int(os.environ.get("MOST") or 5)


def fits(x, rule, case):
    """Does the rule say what macOS said? Also for the rules that are made of others; x: the explainer"""
    synth.fits = lambda r, told, c: fits(x, r, c)
    args, value = case["args"], case["value"]
    if isinstance(rule, Either): return fits(x, rule.yes if explain.TESTS[rule.test](args[rule.k][0], rule.limit) else rule.no, case)
    if isinstance(rule, explain.ListOf): return isinstance(value, list) and len(value) == len(rule.rules) and all(fits(x, r, {**case, "value": v}) for r, v in zip(rule.rules, value))
    if isinstance(rule, explain.Each):
        given, label = args[rule.k]
        return isinstance(value, list) and isinstance(given, list) and len(value) == len(given) and all(fits(x, rule.rule, {"args": [(g, f"{label}.{n}")], "value": v, "before": {}}) for n, (g, v) in enumerate(zip(given, value)))
    if isinstance(rule, explain.Altered):
        if not (isinstance(value, dict) and value.get("c") == rule.cls and "has" in value): return False
        return set(x.told.differs(value, *args[rule.k]) or ()) <= set(rule.more) and all(fits(x, r, {**case, "value": value["has"].get(f)}) for f, r in rule.more.items())
    if isinstance(rule, explain.New):
        if not (isinstance(value, dict) and value.get("c") == rule.cls and "has" in value): return False
        mk, row = x.makers(rule.cls).get(rule.sign + rule.m["n"]), {}
        for f, r in (mk or {"fields": {}})["fields"].items():
            if f not in value["has"] or f in rule.more: continue
            need = explain.asked(r, value["has"][f], None)
            if need is None or any(k in row and not explain.alike(row[k], v) for k, v in need.items()): return False
            row.update(need)
        return all(k >= len(rule.rules) or fits(x, rule.rules[k], {**case, "value": v}) for k, v in row.items()) and all(fits(x, r, {**case, "value": value["has"].get(f)}) for f, r in rule.more.items())
    return rule.holds(x.told, case)


def shape(rule):
    if isinstance(rule, Const): return "nothing" if rule.x in (None, 0, False, "", [], "one", "void") or rule.x == {"dict": []} else "constant"
    if isinstance(rule, Either): return "by a test"
    return type(rule).__name__


class Tried(Explainer):
    """Learns like the real one, and tries each rule on what it didn't see"""
    deep_in, seen = 0, None
    def rule(self, cases, known=lambda k: None, deep=2, self_too=False):
        self.deep_in += 1
        try:
            r = super().rule(cases, known, deep, self_too)
            if self.deep_in == 1 and self.seen is not None and r is not None and not echo(r, cases): self.hide(cases, known, deep, self_too, r)
            return r
        finally: self.deep_in -= 1

    def hide(self, cases, known, deep, self_too, whole):
        groups = collections.OrderedDict()
        for c in cases: groups.setdefault((*self.keys(c), key(c["before"])), []).append(c)
        if len(groups) < 2: self.seen["asked in one way only"][shape(whole)] += 1; return
        some = list(groups)
        for g in some if len(some) <= MOST else random.Random(len(some)).sample(some, MOST):
            left = [c for k, cs in groups.items() if k != g for c in cs]
            r = super().rule(left, known, deep, self_too)
            if r is None or echo(r, left): got = "no rule"
            elif isinstance(r, Table) and not any(explain.alike(a, groups[g][0]["args"][r.k][0]) for a, _ in r.rows): got = "no rule"
            else: got = "right" if all(fits(self, r, c) for c in groups[g]) else "wrong"
            self.seen[got][shape(r) if r is not None else shape(whole)] += 1
            if got != "right": self.missed.append((got, repr(r)[:90], [a for a, _ in groups[g][0]["args"]], groups[g][0]["value"], len(groups)))


def one(w):
    x = KNOWN.explainer
    x.seen, x.missed = {k: collections.Counter() for k in ("right", "wrong", "no rule", "asked in one way only")}, []
    try: write.Writer(INTERFACE, KNOWN, w).write()
    except Exception as e: return w, None, [repr(e)]
    return w, x.seen, x.missed


def line(name, seen):
    n = {k: sum(v.values()) for k, v in seen.items()}; easy = {k: v["nothing"] for k, v in seen.items()}
    tried, hard = sum(n[k] for k in ("right", "wrong", "no rule")), sum(n[k] - easy[k] for k in ("right", "wrong", "no rule"))
    share = lambda a, b: f"{100 * a / b:5.1f} %" if b else "    -  "
    return (f"{name:28} {tried:7} tried: right {share(n['right'], tried)}, wrong {share(n['wrong'], tried)}, no rule {share(n['no rule'], tried)}   | without those that give nothing, {hard:6}: "
            f"right {share(n['right'] - easy['right'], hard)}, wrong {share(n['wrong'] - easy['wrong'], hard)}, no rule {share(n['no rule'] - easy['no rule'], hard)}   | {n['asked in one way only']} rules rest on one question")


if __name__ == "__main__":
    INTERFACE = Interface(); KNOWN = write.Known(INTERFACE)
    KNOWN.explainer.__class__ = Tried
    names = sys.argv[1:] or sorted(w for w in INTERFACE.files if (write.LEARNED / f"{w}.jsonl.xz").exists() and w not in ("Matter", "System"))
    total, shapes, rows = {k: collections.Counter() for k in ("right", "wrong", "no rule", "asked in one way only")}, collections.defaultdict(collections.Counter), []
    with multiprocessing.get_context("fork").Pool(int(os.environ.get("JOBS") or 6), maxtasksperchild=1) as pool:
        for w, seen, missed in pool.imap_unordered(one, names):
            if seen is None: print(f"{w}: {missed[0]}"); continue
            for k, v in seen.items(): total[k].update(v)
            for k, v in seen.items():
                for s, n in v.items(): shapes[s][k] += n
            rows += [(w, *m) for m in missed]
            if len(names) < 40: print(line(w, seen), flush=True)
    print(line("all", total))
    for s, c in sorted(shapes.items(), key=lambda x: -sum(x[1].values())): print(f"   {s:12} right {c['right']:6}  wrong {c['wrong']:5}  no rule {c['no rule']:5}  one question {c['asked in one way only']:5}")
    for w, got, rule, args, value, n in [r for r in rows if r[1] == "wrong"][:int(os.environ.get("SHOW") or 0)]: print(f"{w}: {rule} | {json.dumps(args)[:110]} => {json.dumps(value)[:110]} ({n} questions)")
    if os.environ.get("ASKED"): Path(os.environ["ASKED"]).write_text("".join(json.dumps(r) + "\n" for r in rows))
