"""kin.py: the same behaviour under other names. Every rule that was learned from macOS is stripped of its names; what is left is a shape ("adds the argument to the list that is called like it, in the plural"), and the shapes
are the same everywhere. So what one framework taught says how another one behaves that nobody has asked yet.

    kin.py shapes                 how many shapes there are for how many rules
    kin.py predict [FRAMEWORK...] each framework in turn: the predictor learns from all the others, and macOS's answers judge what it says. SHOW=n: so many wrong ones
    kin.py index [FRAMEWORK...]   for what has no rule: which function anywhere gave the same answers to the same arguments

A question is (what kind of member, its words, the property that is asked for, the types). The words that member and property have in common become X, in the plural Xs: addLayoutGuide: and layoutGuides are "add X:" and "Xs".
The predictor has the question in several ways, from the very same names to the types alone, and takes the one that has proved itself best among the others (the lower end of what its record allows for)."""
import collections, json, math, os, re, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path[:0] = [str(HERE)]
os.environ.setdefault("RICH", "0")
import explain
from explain import COPY, SAME, Altered, Arg, Const, Count, Each, Either, Field, Format, Item, ListOf, More, New, Part, Raise, Self, Table, Way, alike, key
from interface import Interface, getter, setter
from unseen import fits
from write import Known, Writer, dark


def split(name):
    """layoutGuides -> layout, guides; NSURLSession -> ns, url, session"""
    return [w.lower() for w in re.findall(r"[A-Z]+(?![a-z])|[A-Z]?[a-z]+|\d+", name)]


def one(w): return w[:-3] + "y" if w.endswith("ies") and len(w) > 4 else w[:-2] if re.search(r"(ss|x|ch|sh)es$", w) else w[:-1] if w.endswith("s") and not w.endswith("ss") and len(w) > 3 else w


SMALL = {"with", "for", "of", "by", "to", "from", "in", "at", "and", "on", "the", "a", "as", "using"}


class Question:
    """What is asked: a member (kind: make, set, call, class), and what of it: "gives" or a property that may have changed"""
    def __init__(self, i, kind, cls, m, what, t):
        self.kind, self.cls, self.m, self.what, self.i = kind, cls, m, what, i
        self.sel, self.args = m["n"], m["args"]
        self.parts = [split(p) for p in self.sel.split(":")] if self.args else [split(self.sel)]
        if self.args: self.parts = self.parts[:len(self.args)]
        self.words = split(what) if what not in ("gives", "error") else []
        self.code = self.kindof(t)
        self.codes = [self.kindof(a[0]) for a in self.args]
        self.arg, self.how = self.match()

    def kindof(self, t):
        c = self.i.code(t)
        if c in ("@", "@?"):
            r = re.sub(r"<.*", "", self.i.real(t)).replace("*", "").strip()
            return r if r in ("NSString", "NSArray", "NSNumber", "NSDate", "NSURL", "NSData", "NSDictionary", "NSSet") else "@"
        return "number" if len(c) == 1 and c in "cCsSiIqQ" and not self.i.real(t).startswith("enum") else "enum" if self.i.real(t).startswith("enum") else "float" if c in "df" else c if len(c) == 1 else c[:12]

    def match(self):
        """(the argument that is called like the property, how: = the same words, s in the plural, < the end of it, > it is the end), or (None, "")"""
        best = (None, "")
        if not self.words: return best
        want, single = self.words, [*self.words[:-1], one(self.words[-1])]
        for k, a in enumerate(self.args):
            names = [split(a[1] or ""), [w for w in self.parts[k] if w not in SMALL and not (k == 0 and w in ("init", "set", "add", "remove", "insert", "initialize", "new"))]]
            for n in names:
                if not n: continue
                ns = [*n[:-1], one(n[-1])]
                how = "=" if n == want else "s" if ns == single else "<" if n[-len(want):] == want else ">" if want[-len(n):] == n else ""
                if how and (not best[1] or "=s<>".index(how) < "=s<>".index(best[1])): best = k, how
        return best

    def pattern(self):
        """The selector with what it shares with the property taken out"""
        out = []
        w = [one(x) for x in self.words]
        for k, p in enumerate(self.parts):
            q = [one(x) for x in p]
            at = next((n for n in range(len(q) - len(w) + 1) if w and q[n:n + len(w)] == w), None)
            out.append(" ".join(p) if at is None else " ".join([*p[:at], "Xs" if p[at + len(w) - 1] != q[at + len(w) - 1] else "X", *p[at + len(w):]]))
        return ":".join(out) + (":" if self.args else "")

    def ways(self):
        """The question, from its exact words to the types alone"""
        prop, last = " ".join(self.words) or self.what, self.words[-1] if self.words else self.what
        rel = (self.how, self.codes[self.arg] == self.code) if self.arg is not None else ("", len(self.args) > 0)
        plural = bool(self.words) and one(last) != last
        verb = self.parts[0][0] if self.parts[0] else ""
        pat = self.pattern()
        return [("names", self.kind, self.sel, prop, self.code), ("pattern", self.kind, pat, plural, self.code, rel, *self.codes), ("pattern, no types", self.kind, pat, plural, rel),
                ("property", self.kind, rel, prop, self.code), ("last word", self.kind, rel, last, self.code), ("verb", self.kind, verb, plural, self.code, rel, *self.codes), ("verb, no types", self.kind, verb, rel, self.code),
                ("types", self.kind, rel, self.code, *self.codes), ("type", self.kind, rel, self.code)]

    # ---- a rule without names, and back

    def bare(self, r, deep=0):
        """The rule as a text without names; None if it can't be said without them"""
        b = lambda x: self.bare(x, deep + 1)
        arg = lambda k: "m" if k == self.arg else k
        def prop(n):
            w = split(n)
            if n == self.what: return "T"
            for k, p in enumerate(self.parts):
                q = [x for x in p if x not in SMALL]
                for a in range(len(q)):
                    for z in range(len(q), a, -1):
                        if w == q[a:z]: return ["of", k, a - len(q), z - len(q), ""]
                        if [*w[:-1], one(w[-1])] == q[a:z] and w[-1] != one(w[-1]): return ["of", k, a - len(q), z - len(q), "s"]
            return ["name", n]
        if deep > 3: return None
        if isinstance(r, Const): return ["const", r.x]
        if isinstance(r, Raise): return ["raise", r.name]
        if isinstance(r, Arg): return ["arg", arg(r.k), r.how]
        if isinstance(r, Self): return ["self"]
        if isinstance(r, Field): return ["field", prop(r.name)]
        if isinstance(r, More): return ["more", prop(r.name), arg(r.k), r.less]
        if isinstance(r, Part): return ["part", arg(r.k), prop(r.name)]
        if isinstance(r, Count): return ["count", arg(r.k)]
        if isinstance(r, Item): return ["item", arg(r.k), r.at]
        if isinstance(r, Way): return ["way", arg(r.k), explain.WAYS.index(r.way)]
        if isinstance(r, Either):
            if r.test in ("has", "is no known case"): return None
            y, n = b(r.yes), b(r.no)
            return None if y is None or n is None else ["either", r.test, arg(r.k), r.limit, y, n]
        if isinstance(r, Format): return ["format", [x if isinstance(x, str) else [arg(x)] for x in r.bits]]
        if isinstance(r, (ListOf,)):
            rs = [b(x) for x in r.rules]
            return None if None in rs else ["list", rs]
        if isinstance(r, Each): return None if (x := b(r.rule)) is None else ["each", arg(r.k), x]
        return None

    def dressed(self, x, known, names):
        """The rule for this question; None if it speaks of something that isn't here"""
        d = lambda y: self.dressed(y, known, names)
        def arg(k):
            k = self.arg if k == "m" else k
            if k is None or k >= len(self.args): raise KeyError(k)
            return k
        def prop(p):
            if p == "T": return self.what
            if p[0] == "name": n = p[1]
            else:
                q = [w for w in (self.parts[p[1]] if p[1] < len(self.parts) else []) if w not in SMALL]
                w = q[len(q) + p[2]:len(q) + p[3]] if len(q) + p[2] >= 0 else []
                if not w: raise KeyError(p)
                have = {tuple(split(n)): n for n in names}
                if p[4]: n = next((h for t, h in have.items() if [*t[:-1], one(t[-1])] == w and t[-1] != one(t[-1])), None)
                else: n = have.get(tuple(w))
            if n not in names: raise KeyError(p)
            return n
        kind = x[0]
        if kind == "const": return Const(x[1])
        if kind == "raise": return Raise({"x": x[1]})
        if kind == "arg": return Arg(arg(x[1]), x[2])
        if kind == "self": return Self()
        if kind == "field": return Field(prop(x[1]))
        if kind == "more": return More(prop(x[1]), arg(x[2]), x[3])
        if kind == "part": return Part(arg(x[1]), prop(x[2]) if x[2][0] == "name" else (_ for _ in ()).throw(KeyError(x)), known.looks)
        if kind == "count": return Count(arg(x[1]))
        if kind == "item": return Item(arg(x[1]), x[2])
        if kind == "way": return Way(arg(x[1]), explain.WAYS[x[2]])
        if kind == "either": return Either(x[1], arg(x[2]), x[3], d(x[4]), d(x[5]))
        if kind == "format": return Format([b if isinstance(b, str) else arg(b[0]) for b in x[1]])
        if kind == "list": return ListOf([d(y) for y in x[1]])
        if kind == "each": return Each(arg(x[1]), d(x[2]))
        raise KeyError(kind)


class Corpus:
    """All questions that macOS answered, with their cases and the rule that was learned: [(framework, Question, rule or None, cases, names of the properties)]"""
    def __init__(self, frameworks=None):
        self.i = Interface()
        self.known = Known(self.i)
        self.rows = []
        for w in frameworks or sorted(self.known.sessions): self.take(w)

    def take(self, w):
        i, writer = self.i, Writer(self.i, self.known, w)
        for c in writer.asker.classes:
            if i.classes[c].get("own"): writer.by[c] = writer.by[i.classes[c]["adds"]]
        put = lambda q, r, cases, names: self.rows.append((w, q, r, [x for x in cases if not dark(x["value"])], names)) if cases else None
        for c in writer.asker.classes:
            if not any(writer.by[c][q] for q in ("make", "make case", "make nil", "set", "method", "method nil", "class")): continue
            members = writer.asker.members(c)
            names = set(writer.asker.names(c))
            types = {getter(m) if m["k"] == "p" else m["n"]: m["t"] for m in members if m["k"] in "p-"}
            for sel, mk in writer.makers(c).items():
                m = mk["m"]
                put(Question(i, "make", c, m, "gives", "id"), mk["out"], mk["cases"], names)
                some = [x for x in mk["cases"] if x["look"] is not None]
                for f in names:
                    cases = [{"args": x["args"], "before": {}, "value": x["look"][f]} for x in some if f in x["look"]]
                    put(Question(i, "make", c, m, f, types.get(f, "id")), mk["fields"].get(f), cases, names)
            sets = writer.setters(c)
            for m in members:
                if m["k"] == "p" and "class" not in m["is"]:
                    if s := sets.get(m["n"]):
                        g = getter(m); as_method = {"k": "-", "n": setter(m), "t": "void", "args": [[m["t"], m["n"]]]}
                        put(Question(i, "set", c, as_method, g, m["t"]), s["rule"], s["cases"], names)
                        for f, cases in s["news"].items(): put(Question(i, "set", c, as_method, f, types.get(f, "id")), s["also"].get(f), cases, names)
                        put(Question(i, "set", c, as_method, "gives", "void"), s["out"], s["outs"], names)
                elif m["k"] in "-+" and not re.match(r"init([A-Z]|$)", m["n"]):
                    if m["k"] == "+" and "+" + m["n"] in writer.makers(c): continue
                    got = writer.calls(c, m, m["k"] == "+") if m["k"] == "+" or m["args"] or i.code(m["t"]) == "v" else None
                    if not got or not got.get("cases"): continue
                    put(Question(i, "class" if m["k"] == "+" else "call", c, m, "gives", m["t"]), got["out"], got["cases"], names)
                    for f, cases in got["news"].items(): put(Question(i, "call", c, m, f, types.get(f, "id")), got["now"].get(f), cases, names)


def nothing(q, case):
    """Does this answer say nothing: nil, no, zero, an object, no change?"""
    v = case["value"]
    if v in (None, 0, False, "", [], "one", "void", "done") or v == {"dict": []}: return True
    return q.kind in ("set", "call") and q.what in case["before"] and alike(case["before"][q.what], v)


class Predictor:
    """A framework is one witness, however many of its classes say the same: sisters copy from each other. So each has one vote for a question, shared among what its classes do"""
    def __init__(self, votes="frameworks"): self.of, self.votes = collections.defaultdict(lambda: collections.defaultdict(collections.Counter)), votes; self.at = {}

    def learn(self, rows):
        for w, q, r, cases, _ in rows:
            if r is None: x = "?"
            else:
                b = q.bare(r)
                x = "?" if b is None else key(b)
            for k in q.ways(): self.of[k][w][x] += 1

    def without(self, w):
        """From here on as if nobody had ever seen this framework"""
        self.out, self.at = w, {}

    def tally(self, way):
        if way not in self.at:
            some = self.at[way] = collections.Counter()
            for w, c in self.of.get(way, {}).items():
                if w == self.out: continue
                n = sum(c.values())
                for x, v in c.items(): some[x] += v / n if self.votes == "frameworks" else v
        return self.at[way]

    def say(self, q, known, names):
        """[(rule, how sure, by which way)], the surest first"""
        out = []
        for way in q.ways():
            some = self.tally(way)
            if not some: continue
            n = sum(some.values())
            for x, hits in some.most_common(3):
                if hits <= 0 or x == "?": continue
                try: r = q.dressed(json.loads(x), known, names)
                except (KeyError, StopIteration, IndexError): continue
                p, z = hits / n, 1.0  # the lower end of what this record allows for
                out.append(((p + z * z / (2 * n) - z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))) / (1 + z * z / n), r, way[0]))
                break
        out.sort(key=lambda x: -x[0])
        return [(r, sure, way) for sure, r, way in out]


def plain_reading(q, i):
    """What the declarations alone say: a setter keeps what it is given, a new object has what its maker is given under the same name, and everything else is nothing"""
    if q.what == "gives": return Const("one" if q.kind == "make" else "done" if q.kind == "set" else "void" if q.code == "v" else None if q.code in ("@", "NSString", "NSArray", "NSNumber", "NSDate", "NSURL", "NSData", "NSDictionary", "NSSet", "#") else False if q.code == "B" else 0)
    if q.kind == "set" and q.how == "=" or q.kind == "make" and q.how == "=": return Arg(q.arg, COPY)
    if q.kind != "make": return Field(q.what)
    return Const(None if q.code in ("@", "NSString", "NSArray", "NSNumber", "NSDate", "NSURL", "NSData", "NSDictionary", "NSSet", "#") else False if q.code == "B" else 0)


def judge(x, rule, cases):
    if rule is None: return [None] * len(cases)
    out = []
    for c in cases:
        try: out.append(bool(fits(x, rule, c)))
        except (KeyError, IndexError, TypeError, AttributeError): out.append(False)
    return out


if __name__ == "__main__":
    what, *names = sys.argv[1:] or sys.exit(__doc__)
    begin = time.monotonic()
    corpus = Corpus()
    print(f"{len(corpus.rows)} questions, {sum(len(r[3]) for r in corpus.rows)} answers, {len({r[0] for r in corpus.rows})} frameworks ({time.monotonic() - begin:.0f} s)", flush=True)
    x = corpus.known.explainer
    if what == "shapes":
        some, special, none = collections.Counter(), 0, 0
        where = collections.defaultdict(set)
        for w, q, r, cases, _ in corpus.rows:
            if r is None: none += 1; continue
            b = q.bare(r)
            if b is None: special += 1; continue
            k = q.kind, "gives" if q.what == "gives" else "property", key(b)
            some[k] += 1; where[k].add(w)
        n = sum(some.values())
        print(f"{n} rules with {len(some)} shapes; {special} rules that need names or a table; {none} questions without a rule")
        for m in (10, 50, 100, 500): print(f"  the {m} most frequent shapes: {100 * sum(v for _, v in some.most_common(m)) / n:.1f} % of the rules")
        print(f"  shapes seen in one framework only: {sum(len(v) == 1 for v in where.values())}, their rules: {sum(some[k] for k, v in where.items() if len(v) == 1)}")
        for k, v in some.most_common(45): print(f"{v:7} {len(where[k]):4} frameworks  {k[0]:5} {k[1]:8} {k[2][:120]}")
    if what == "predict":
        p = Predictor(os.environ.get("VOTES") or "frameworks"); p.learn(corpus.rows)
        n = collections.Counter(); by_way = collections.defaultdict(collections.Counter); sure = collections.defaultdict(collections.Counter); wrong = collections.Counter(); told = {}
        for w in names or sorted({r[0] for r in corpus.rows}):
            mine = [r for r in corpus.rows if r[0] == w]
            p.without(w)
            for _, q, learned, cases, props in mine:
                said = p.say(q, corpus.known, props)
                r, conf, way = said[0] if said else (None, 0, "nobody knows")
                a, b, l = judge(x, r, cases), judge(x, plain_reading(q, corpus.i), cases), judge(x, learned, cases)
                for c, ok, base, taught in zip(cases, a, b, l):
                    s = "nothing" if nothing(q, c) else "something"
                    n[s, "predicted right"] += bool(ok); n[s, "declarations right"] += bool(base); n[s, "learned right"] += bool(taught); n[s, "all"] += 1
                    by_way[way][s, bool(ok)] += 1; sure[min(9, int(conf * 10))][s, bool(ok)] += 1
                    if not ok and s == "something": wrong[q.kind, q.what == "gives", way] += 1; told.setdefault((q.kind, q.what == "gives", way), []).append((w, q.cls, q.sel, q.what, repr(r)[:90], key(c["value"])[:80]))
        for s in ("something", "nothing"):
            a = n[s, "all"] or 1
            print(f"answers that say {s}: {n[s, 'all']}; right without asking {100 * n[s, 'predicted right'] / a:.1f} %, by the declarations alone {100 * n[s, 'declarations right'] / a:.1f} %, with the rule that was learned from these very answers {100 * n[s, 'learned right'] / a:.1f} %")
        print("by how sure it was (answers that say something):")
        for k in sorted(sure): print(f"  {k * 10:3}-{k * 10 + 10} %: {100 * sure[k]['something', True] / max(1, sure[k]['something', True] + sure[k]['something', False]):5.1f} % right of {sure[k]['something', True] + sure[k]['something', False]:6}; nothing: {100 * sure[k]['nothing', True] / max(1, sure[k]['nothing', True] + sure[k]['nothing', False]):5.1f} % of {sure[k]['nothing', True] + sure[k]['nothing', False]}")
        print("by the way that was taken:")
        for k, v in sorted(by_way.items(), key=lambda t: -sum(t[1].values())): print(f"  {k:18} something {v['something', True]:6} right {v['something', False]:6} wrong; nothing {v['nothing', True]:6} right {v['nothing', False]:6} wrong")
        for k, v in wrong.most_common(12):
            print(f"{v:6} wrong: {k[0]} {'gives' if k[1] else 'property'} by {k[2]}")
            for t in told[k][::max(1, len(told[k]) // 3)][:3]: print("        ", *t)
    if what == "index":
        # every function, by what it gives for what: {(arguments, answer): the questions that said so}
        at, tells, n = collections.defaultdict(set), [], collections.Counter()
        def pairs(q, cases):
            """{what was given: the answer}, only of what doesn't also depend on the object's state, and only where an answer says something of the arguments"""
            out = {}
            for c in cases:
                k = key([a for a, _ in c["args"]])
                if out.setdefault(k, c["value"]) is not c["value"] and not alike(out[k], c["value"]): return {}
            return out
        for j, (w, q, r, cases, _) in enumerate(corpus.rows):
            t = pairs(q, cases) if q.args else {}
            tells.append(t)
            if len({key(v) for v in t.values()}) > 1:
                for a, v in t.items(): at[a, key(v)].add(j)
        name = lambda j: f"{corpus.rows[j][0]} {corpus.rows[j][1].cls} {corpus.rows[j][1].sel} {corpus.rows[j][1].what}"
        shown = 0
        for j, (w, q, r, cases, _) in enumerate(corpus.rows):
            if r is not None and not isinstance(r, Table) or names and w not in names: continue
            t = tells[j]
            n["without a rule"] += 1
            if len({key(v) for v in t.values()}) < 2: n["  the answers don't hang on the arguments alone"] += 1; continue
            n["  with answers that differ by the arguments"] += 1
            hits = collections.Counter(o for a, v in t.items() for o in at[a, key(v)] if o != j)
            good = [(o, h) for o, h in hits.most_common(400) if all(alike(tells[o][a], v) for a, v in t.items() if a in tells[o]) and len({key(v) for a, v in t.items() if a in tells[o]}) > 1 and (corpus.rows[o][1].sel, corpus.rows[o][1].what) != (q.sel, q.what)]
            if not good: n["  nobody gives the same"] += 1; continue
            other = [(o, h) for o, h in good if corpus.rows[o][0] != w]
            n["  somebody gives the same"] += 1; n["  somebody in another framework"] += bool(other); n["  one that has a rule"] += any(corpus.rows[o][2] is not None and not isinstance(corpus.rows[o][2], Table) for o, _ in good)
            if shown < int(os.environ.get("SHOW") or 25): shown += 1; o, h = (other or good)[0]; print(f"   {name(j)}  =  {name(o)} ({h} of {len(t)} answers; rule: {corpus.rows[o][2]!r:.90})")
        for k, v in n.items(): print(f"{v:6} {k}")
    print(f"{time.monotonic() - begin:.0f} s")
