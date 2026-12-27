#!/usr/bin/env python3
"""others.py: what does a repair do to questions that nobody recorded? The recording asks each method a few times, options always as 0 to 4, so a wrong rule can win every recorded answer: "value <= 0 gives nil" healed 14 answers of nextDateAfterDate:matchingUnit:value:options: and passed the gate,
and would have taken every "next full hour" (value 0, NSCalendarMatchNextTime) from real programs. Here the same methods are asked again with other arguments, real option values among them, with and without the switch. macOS's answer isn't known there, but the kind of change can be judged:
  strange   answers change in a way that no healed answer shows (a date becomes nil, though only exceptions were healed)
  forgets   the answers no longer depend on the question, though they did
Either means: not a repair until somebody has read it. Used by engine.py; needs no compiling. Alone: others.py GROUP SWITCH... with SWITCH = site,how,argument"""
import random, sys
from search import *

MORE = {"i": [6, 7, 8, 10, 12, 16, 23, 30, 32, 59, 64, 100, 128, 256, 365, 512, 1024, 2048, 4096, 8192, 16384, 32768, 65536, 1 << 17, 1 << 18, 1 << 19, 1 << 20, 1 << 21, 1000000, 1 << 25], "d": [10, 59.5, 1000, 1e6]}; FIRST = 1 << 17


def empty(a): return a in ("nil", "0", "NULL", '""', "array0()", "dictionary0()", "set0()", "void ", "{0 0}")
def kind(a): return "none" if a is None else "raises" if a.startswith("raises") else "empty" if empty(a.split(" error:")[0]) else "changes" if a.startswith("void ") else "says"


class Others(Lab):
    """The same program with more values behind the recorded ones; its questions have numbers from FIRST on."""
    def __init__(self, lab):
        self.__dict__.update(lab.__dict__); self.real = lab; self.group_, self.extra = self.group, {}; g = self.group; w = Path(WORK, "calls"); text = (w / f"{g}.m").read_text()
        def add(m): f = m[4]; return m[1] + m[2] + " " + " ".join(f"case {100 + i}: v->{f} = {x}; break;" for i, x in enumerate(MORE[f])) + m[3] + f"'{f}'" if f in MORE else m[0]
        text = re.sub(r"(    case \d+: switch \(i\) \{)(.*?)( \} return )'(\w)'", add, text); self.values = {}
        for l in text.splitlines():
            if m := re.match(r"    case (\d+): switch \(i\) \{(.*)\} return '(\w)';  // (.*)", l): self.values[int(m[1])] = ([int(x) for x in re.findall(r"case (\d+):", m[2])], m[3], m[4])
        src = CZ / f"{g}-others.m"; o = CZ / f"{g}-others.o"; whole = f'#define main calls_main\n#include "{w}/{g}-others.m"\n#undef main\n#include "{HERE}/cz.h"\n#include "{HERE}/cz.m"\n'
        if not o.exists() or not (w / f"{g}-others.m").exists() or (w / f"{g}-others.m").read_text() != text or o.stat().st_mtime < (HERE / "cz.m").stat().st_mtime:
            (w / f"{g}-others.m").write_text(text); src.write_text(whole); subprocess.run([BARE / "guest.sh", src, o, *(["-DLAB_APPKIT"] if g == "appkit" else [])], check=True)
        r = subprocess.run([sys.executable, BARE / "world.py", f"/Users/bare/work-calls/cz-{g}-others", str(o)], capture_output=True, text=True, check=True, env={**os.environ, "LIBS": "base" if g == "foundation" else "app", "PYTHONPATH": str(BARE)}); self.program = r.stdout.strip(); p = Path(self.program + ".list"); lines = []
        for l in p.read_text().splitlines():
            if l.startswith(WORK + "/obj/"): x = str(CZ) + l[len(WORK):]; l = x if os.path.exists(x) else l
            lines.append(l)
        p.write_text("\n".join(lines) + "\n"); self.types, _ = survey(); self.own = self.numbers(); self.group = f"{g}-others"; self.asked = {}; self.write()

    def numbers(self):
        """enum -> its own values, from macOS's headers"""
        sys.path.insert(0, str(HERE / "numbers")); import numbers_ as n; exprs, _ = n.read(); out = collections.defaultdict(set)
        for (scope, name), _ in exprs.items():
            if scope and (v := n.work_out(exprs, (scope, name))) is not None: out[scope].add(v)
        return out

    def write(self): Path(WORK, "calls", f"{self.group}.cases").write_text(Path(WORK, "calls", f"{self.group_}.cases").read_text() + "".join(self.extra.values()))

    def questions(self, method, most=90):
        """New calls of a method: a recorded one with one or two arguments replaced, or all."""
        if method in self.asked: return self.asked[method]
        old = [c for c in self.cases.values() if c.method == method and c.n in self.open and c.args]; out = []; self.asked[method] = out
        if not old: return out
        rng = random.Random(str(method)); have = {(c.receiver, *c.args) for c in self.cases.values() if c.method == method}; types = (self.types.get((method[0], method[1])) or "").split(","); room = []
        for i, a in enumerate(old[0].args):
            k = int(a.split(":")[0]); r = list(self.values[k][0]); t = types[i + 1] if len(types) == len(old[0].args) + 1 else ""
            if t.startswith("enum ") and (own := self.own.get(t[5:])): r = [x for x in r if (MORE["i"][x - 100] if x >= 100 else x if x < 5 else -1) in own] or r   # only values that a program could mean
            room.append([f"{k}:{x}" for x in r])
        for _ in range(most * 8):
            if len(out) >= most: break
            c = rng.choice(old); a = list(c.args)
            for i in rng.sample(range(len(a)), rng.choice([1, 1, 2, len(a)]) if len(a) > 1 else 1): a[i] = rng.choice(room[i])
            for i, r in enumerate(room):   # a recorded -1 or 5 is no option either
                if self.values[int(a[i].split(":")[0])][2] == "enum" and a[i] not in r: a[i] = rng.choice(r)
            if (c.receiver, *a) in have: continue
            have.add((c.receiver, *a)); n = FIRST + len(self.extra); self.extra[n] = "\t".join([str(n), method[0], method[1][0], method[1][1:], c.receiver, *a]) + "\n"; out.append(n)
        return out

    def judge(self, switches):
        """switches: list of ((site, how, argument), healed case numbers). Gives for each (words, examples)."""
        table = [(k, ids, [n for m in sorted({(self.cases[i].cls, self.cases[i].sign + self.cases[i].sel) for i in ids})[:12] for n in self.questions(m)]) for k, ids in switches]; self.write(); every = sorted({n for _, _, q in table for n in q})
        base = dict(zip(every, self.play([(0, 0, "-", n) for n in every], limit=.5))); same = dict(zip(every, self.play([(0, 0, "-", n) for n in every], limit=.5))); steady = {n for n in every if base[n] == same[n] and base[n] is not None}
        trials = [(*k, n) for k, _, q in table for n in q if n in steady]; said = dict(zip(trials, self.play(trials, limit=.5, together=20))); out = []; again = [t for t, r in said.items() if r != base[t[3]]]; said.update(zip(again, self.play(again, limit=1)))
        for k, ids, q in table:
            q = [n for n in q if n in steady]; seen = {(kind(self.cases[i].ours), kind(self.cases[i].mac)) for i in ids}; new = [(n, base[n], said[(*k, n)]) for n in q if said[(*k, n)] != base[n]]
            strange = [x for x in new if (kind(x[1]), kind(x[2])) not in seen]; words = []
            if strange: words.append(f"strange: {len(strange)} of {len(q)}")
            if k[2][:3] != "if " and len(new) > 3 and len({b for _, b, _ in new}) > 2 and len({a for *_, a in new}) == 1 and not all(b.startswith("raises") for _, b, _ in new): words.append(f"forgets: {len(new)} answers become one")
            out.append((words, len(new), len(q), [(self.extra[n].rstrip("\n").split("\t")[1:], b, a) for n, b, a in (strange or new)[:4]]))
        return out


if __name__ == "__main__":
    g, *some = sys.argv[1:]; lab = Lab(g).baseline(); rows = {(r[4], r[5], r[6]): r for r in (l.rstrip("\n").split("\t") for l in open(CZ / f"{g}.switches.tsv", errors="replace"))}
    want = [(int(a), int(b), c) for a, b, c in (x.split(",", 2) for x in some)]
    for k, r in zip(want, Others(lab).judge([(k, [int(x) for x in rows[str(k[0]), str(k[1]), k[2]][12].split()]) for k in want])): print(k, r)
