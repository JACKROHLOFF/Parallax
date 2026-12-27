"""search.py: finds switches that heal. Generators propose (site, how, argument, calls to try first); evaluate() plays them in stages: a few calls, then the wrong calls near the site and a sample of the others, then all of them, then what was right."""
import collections, json, math, os, random, re, sys, time
import numpy as np
from lab import *

NUMBER = re.compile(r"-?(?:\d+\.?\d*|\.\d+)(?:e[-+]?\d+)?")
LIMIT = float(os.environ.get("LIMIT", .15))


def value(text):
    """macOS's answer in cz.m's words, and the letters of the kinds that can carry it."""
    if text is None: return None, ""
    if text in ("nil", "NULL"): return "nil", "@"
    if text.startswith('"') and text.endswith('"') and "\\" not in text: return "s:" + text[1:-1], "@"
    if text in ("array0()", "set0()", "dictionary0()"): return text[:-3], "@"
    if NUMBER.fullmatch(text): return text, "cCBsSiIqQfd"
    if m := re.fullmatch(r"\{(\S+) (\S+)\}", text): return (f"{m[1]} {m[2]}", "RP") if NUMBER.fullmatch(m[1]) and NUMBER.fullmatch(m[2]) else (None, "")
    if m := re.fullmatch(r"\{\{(\S+) (\S+)\} \{(\S+) (\S+)\}\}", text): return (" ".join(m.groups()), "E") if all(NUMBER.fullmatch(x) for x in m.groups()) else (None, "")
    return None, ""


def differences(c):
    """key -> (macOS's text or None, ours or None) for a call that changes things"""
    p, q = parts(c.mac), parts(c.ours or "") or {}
    return {k: (p.get(k), q.get(k)) for k in p.keys() | q.keys() if p.get(k) != q.get(k)} if p is not None else {}


def wanted(c):
    """What would have to be there instead: (kind letters, value) for each difference; and the name of an exception."""
    if c.mac.startswith("raises "): return [], c.mac[7:]
    if parts(c.mac) is not None: return [(k, v) for v, k in (value(m) for m, _ in differences(c).values()) if v is not None], None
    v, kinds = value(c.mac); return ([(kinds, v)] if v is not None else []), None


def numbers(c):
    a, b = NUMBER.findall(c.mac), set(NUMBER.findall(c.ours or "")); return list(dict.fromkeys(x for x in a if x not in b))[:4]


def missing(c): return c.ours is None or c.ours.startswith(("absent", "no class", "no receiver", "other arguments", "argument "))


def group_by(items, f):
    d = collections.defaultdict(list)
    for x in items: d[f(x)].append(x)
    return d


def survey():
    """(class, selector) -> types, and class -> its superclass, from macOS's public headers"""
    types, parent = {}, {}
    for l in open(f"{WORK}/calls/survey.tsv", encoding="utf-8"):
        r = l.rstrip("\n").split("\t")
        if r[0] == "C": parent[r[2]] = r[3]
        elif r[0] == "M": types[r[2], r[3] + r[4]] = r[5]
    return types, parent


class Search:
    def __init__(self, group):
        self.T0 = time.time(); self.lab = Lab(group).baseline(); self.table = sites(); self.group = group; self.C = self.lab.cases
        z = np.load(CZ / f"{group}.reach.npz"); self.ids, self.at, self.passed = z["ids"], z["at"], z["sites"]; self.row = {int(n): i for i, n in enumerate(self.ids)}
        self.wrong = [n for n in sorted(self.lab.wrong) if n in self.row and not missing(self.C[n])]; self.right = [n for n in sorted(self.lab.right) if n in self.row]
        order = np.argsort(self.passed, kind="stable"); whose = np.repeat(self.ids, np.diff(self.at))[order]; inside = self.passed[order]

        def turn(keep):
            x, w = inside[keep], whose[keep]
            if not len(x): return {}
            e = np.concatenate([[0], np.flatnonzero(np.diff(x)) + 1]); return {int(x[i]): w[i:j].tolist() for i, j in zip(e, np.append(e[1:], len(x)))}
        self.by_site, self.by_right = turn(np.isin(whose, self.wrong)), turn(np.isin(whose, self.right)); self.healed, self.lost, self.asked = collections.defaultdict(set), collections.defaultdict(set), collections.defaultdict(set)
        self.say(f"{group}: {len(self.lab.right)} right, {len(self.lab.wrong)} wrong in the part for work, of these {len(self.wrong)} by code that is there; {len(self.table)} sites, {len(self.by_site)} passed by wrong calls")

    def say(self, text): print(f"{time.time() - self.T0:5.0f} s  {text}", flush=True)
    def of(self, n): i = self.row[n]; return self.passed[self.at[i]:self.at[i + 1]]
    def key(self, s, h, a): return (s, h, "*") if (s, h, "*") in self.healed and (s, h, a) not in self.healed else (s, h, a)

    def trials(self, k, ns):
        s, h, a = k; site = self.table[s]; kind, letter = site[0], site[6][:1]
        for n in ns:
            if n in self.asked[k]: continue
            self.asked[k].add(n); c = self.C[n]
            if a != "*": yield s, h, a, n
            elif not (kind == "body" and c.sign + c.sel == site[3] and c.cls == site[2]): yield from ((s, h, ("ret " if kind == "body" else "") + v, n) for kinds, v in wanted(c)[0][:3] if letter in kinds)

    def play(self, trials):
        """Calls with the same switch share a process; what seems healed is asked again in one of its own."""
        said = self.lab.play(trials, limit=LIMIT, together=12); again = [i for i, (t, r) in enumerate(zip(trials, said)) if r == self.C[t[3]].mac or r is None]
        for i, r in zip(again, self.lab.play([trials[i] for i in again], limit=LIMIT * 2)): said[i] = r
        return said

    def checked(self, trials):
        """Those of these trials, all with right answers before, that are wrong with the switch, also alone and with time."""
        bad = [t for t, r in zip(trials, self.lab.play(trials, limit=LIMIT * 2, together=25)) if r != self.C[t[3]].mac]; few = collections.Counter(); some = []
        for t in bad:  # three proofs for a switch are enough
            few[t[:3]] += 1
            if few[t[:3]] <= 6: some.append(t)
        return [t for t, r in zip(some, self.lab.play(some, limit=1.5)) if r != self.C[t[3]].mac]

    def evaluate(self, plan, angelic=lambda s, h, a: False, most=600000, name="switches"):
        """plan: (site, how, argument, call). Fills healed and lost; angelic ones (macOS's own value put in) are gathered under "*"."""
        C, table, lab = self.C, self.table, self.lab; plan = list(dict.fromkeys(plan)); random.Random(1).shuffle(plan); fresh = set()
        for s, h, a, n in plan: self.asked[(s, h, "*" if angelic(s, h, a) else a)].add(n)
        for (s, h, a, n), r in zip(plan, self.play(plan)):
            if r == C[n].mac: k = (s, h, "*" if angelic(s, h, a) else a); self.healed[k].add(n); fresh.add(k)
        self.say(f"{name}: {len(plan)} first trials, {len(fresh)} heal something"); rng = random.Random(3)
        for stage in (1, 2):
            second = []
            for k in fresh:
                ns = self.by_site.get(k[0], []); site = table[k[0]]; near = [n for n in ns if C[n].cls == site[2] or C[n].sign + C[n].sel == site[3]] if site[2] else []
                if stage == 1: second += self.trials(k, near[:200] + (rng.sample(ns, 30) if len(ns) > 30 else ns))
                elif len(self.healed[k]) >= max(2, .05 * len(self.asked[k])): second += self.trials(k, ns)
            for t, r in zip(second, self.play(second)):
                if r == C[t[3]].mac: self.healed[self.key(*t[:3])].add(t[3])
            self.say(f"  {len(second)} more")
        good = [k for k in fresh if k[2] != "*"]
        for some in (40, 400):  # the gate asks all of them
            third = []
            for k in good:
                l = self.by_right.get(k[0], [])
                if len(self.lost[k]) <= .5 * len(self.healed[k]): third += [(*k, n) for n in (rng.sample(l, some) if len(l) > some else l) if n not in self.asked[k]]
            if len(third) > most: third.sort(key=lambda t: -len(self.healed[t[:3]])); self.say(f"  {len(third)} checks cut to {most}"); third = third[:most]
            for t in third: self.asked[t[:3]].add(t[3])
            for t in self.checked(third): self.lost[t[:3]].add(t[3])
            self.say(f"  {len(third)} checks of right answers")
        return fresh


# ---- what to try

def pick(cases, site, s):
    """A few calls for a first look: those of the site's own class and method first, each method once."""
    cls, method = site[2], site[3]; near = [c for c in cases if c.cls == cls or c.sign + c.sel == method]; rest = [c for c in cases if not (c.cls == cls or c.sign + c.sel == method)]; few = 2 + int(math.log2(len(cases) + 1)); random.Random(s).shuffle(rest)
    seen, out = set(), []
    for c in near[:60] + rest[:200]:
        if c.method not in seen: seen.add(c.method); out.append(c)
    return (out + [c for c in near + rest[:60] if c not in out])[:few]


def switches(S, words=None):
    """Every site that a wrong call passes: conditions, comparisons, statements, constants, macOS's own value in place of what is returned or stored."""
    for s, ns in S.by_site.items():
        site = S.table.get(s)
        if not site or words and not any(w in site[1] for w in words): continue
        kind, file, cls, method, a, b, type_, left, text = site; cases = [S.C[n] for n in ns]; few = pick(cases, site, s)
        if kind == "cond":
            for h in (2,) if type_ == "loop" else (1, 2):
                if not (type_ == "&&" and h == 2 or type_ == "||" and h == 1): yield from ((s, h, "-", c.n) for c in few)
        elif kind == "stmt" or kind == "round": yield from ((s, 1, "-", c.n) for c in few)
        elif kind == "cmp":
            for h in {"<": (2,), "<=": (1,), ">": (4,), ">=": (3,), "==": (4, 2), "!=": (3, 1)}[type_]: yield from ((s, h, "-", c.n) for c in few)
        elif kind == "name":
            for n, cs in group_by(cases, lambda c: wanted(c)[1]).items():
                if n and n != text: yield from ((s, 1, "s:" + n, c.n) for c in cs[:4])
        elif kind == "num":
            by = collections.defaultdict(list)
            if type_ == "B": by["0" if text == "YES" else "1"] = few
            else:
                for c in few:
                    for x in numbers(c): by[x].append(c)
                for x in ([v for v in (e.split("=")[1] for e in left.split(",") if "=" in e)][:6] if type_ == "enum" else ()): by.setdefault(x, few[:3])
            for x, cs in list(by.items())[:8]: yield from ((s, 1, x, c.n) for c in cs[:4])
        elif kind in ("ret", "set", "body"):
            for c in few:
                if kind == "body" and c.sign + c.sel == method and c.cls == cls: continue  # that the asked method gives the asked answer proves nothing
                yield from ((s, 1, ("ret " if kind == "body" else "") + v, c.n) for kinds, v in wanted(c)[0][:3] if type_[0] in kinds)
            if kind == "body" and type_[0] == "v" and not method.startswith("-init"): yield from ((s, 1, "ret", c.n) for c in few)


def is_angelic(S): return lambda s, h, a: S.table[s][0] in ("ret", "set") and not a.startswith("~") or S.table[s][0] == "body" and a.startswith("ret ") and not re.match(r"ret (a\d|self|\.)", a)


COUNTS = re.compile(r"^(count|length|numberOf\w+|\w+Count)$")


def rules(S):
    """From macOS's own values to rules: for sites where those healed, the same constant for all, or a rule for what is there; guards at the start of the asked method; values set at the end of a method or an initializer."""
    C, table = S.C, S.table; types, parent = survey(); whole = {"@": ("~or array", "~or s:", "~or dictionary", "~or set", "~nil", "~copy")}
    for (s, h, a), ns in list(S.healed.items()):
        if a != "*": continue
        site = table[s]; kind, letter = site[0], site[6][0]; few = [C[n] for n in sorted(ns)][:6]
        for v, k in collections.Counter(v for c in few for kinds, v in wanted(c)[0][:3] if letter in kinds).items():
            if k > 1 or len(few) == 1: yield from ((s, 1, ("ret " if kind == "body" else "") + v, c.n) for c in few)
        if kind != "body":
            for w in whole.get(letter, ("~max 0", "~min 0", "~add 1", "~add -1", "~neg") + (("~floor", "~ceil", "~round") if letter in "fdPE" else ("~not",) if letter in "cBCiI" else ())): yield from ((s, 1, w, c.n) for c in few[:4])
        else:
            for i, k in enumerate(site[6][1:]):
                if k == letter: yield from ((s, 1, f"ret a{i}", c.n) for c in few[:4])
    # the asked method itself
    by = group_by((C[n] for n in S.wrong), lambda c: c.method)
    for (cls, method), cs in by.items():
        bodies = {int(s) for c in cs[:3] for s in S.of(c.n) if int(s) in table and table[int(s)][0] == "body" and table[int(s)][3] == method}
        chain = [cls]
        while parent.get(chain[-1]): chain.append(parent[chain[-1]])
        counts = [sel[1:] for (k, sel), t in types.items() if k in chain and sel[0] == "-" and ":" not in sel and COUNTS.match(sel[1:]) and re.search(r"long|int", t.split(",")[0])][:5]
        for s in bodies:
            letters = table[s][6]; tests = []
            for i, k in enumerate(letters[1:]):
                x = f"a{i}"
                if k in "iqsc": tests += [f"{x} < 0", f"{x} <= 0"] + [f"{x} {op} .{g}" for g in counts for op in (">=", ">")]
                elif k in "IQSC": tests += [f"{x} {op} .{g}" for g in counts for op in (">=", ">")]
                elif k in "df": tests += [f"{x} < 0", f"{x} <= 0"]
                elif k == "R": tests += [f"{x}.m > .{g}" for g in counts] + [f"{x}.0 >= .{g}" for g in counts] + [f"{x}.1 == 0"]
                elif k in "P": tests += [f"{x}.0 <= 0", f"{x}.1 <= 0"]
                elif k in "E": tests += [f"{x}.2 <= 0", f"{x}.3 <= 0"]
            both = [f"{t} and {u}" for t in tests[:4] for u in tests if u[:2] != t[:2]][:12]
            for name, some in group_by(cs, lambda c: wanted(c)[1]).items():
                acts = [f"raise {name}"] if name else ["ret " + v for v in {v for c in some for kinds, v in wanted(c)[0] if letters[0] in kinds}][:3] + (["ret"] if letters[0] == "v" else [])
                if name and any(c.ours.startswith("raises") for c in some): some = [c for c in some if not c.ours.startswith("raises")]
                for act in acts:
                    for t in tests + both: yield from ((s, 1, f"if {t} {act}", c.n) for c in some[:5])
            for c in cs[:8]:
                for k, (m, o) in list(differences(c).items())[:6]:
                    v, kinds = value(m)
                    if v is not None: yield s, 1, f"post {k} {v}", c.n
                    for i, l in enumerate(letters[1:]): yield s, 1, f"post {k} a{i}", c.n
    # what an object starts with
    starts = collections.defaultdict(set)
    for c in (C[n] for n in S.wrong):
        if c.sign == "-" and ":" not in c.sel:
            v, _ = value(c.mac); k = c.sel[2].lower() + c.sel[3:] if re.match(r"is[A-Z]", c.sel) else c.sel
            if v is None: continue
            for s in S.of(c.n):
                x = table.get(int(s))
                if x and x[0] == "body" and x[3].startswith("-init") and "oder" not in x[3] and (x[2] == c.cls or x[2] in ("",)): starts[int(s), f"post {k} {v}"].add(c.n)
    for (s, a), ns in starts.items(): yield from ((s, 1, a, n) for n in sorted(ns)[:3])
