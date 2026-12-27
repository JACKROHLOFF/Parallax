"""have.py: the Objective-C classes of Darling's libraries as they are built: {install path: {class: {"up": superclass, "of": [protocols], "-": {selector: types}, "+": {...}}}}, categories
counted to their class. have(ARCH) reads the libraries' own tables (meta.py), keeps what it read in LAB/factory/classes-ARCH.json and reads again only what changed.

  python3 have.py CLASS...    where it is, what it inherits from, and what it answers itself"""
import collections, json, os, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.dont_write_bytecode = True
sys.path[:0] = [str(Path(__file__).resolve().parent.parent)]
from meta import classes
from names import LAB, LOCK, libraries


STAND_INS = Path(__file__).resolve().parent / "stand-ins.tsv"
READER = 2  # another number when meta.py tells more than before


def have(arch):
    cache = LAB / f"factory/classes-{arch}.json"
    with LOCK:
        cache.parent.mkdir(parents=True, exist_ok=True)
        old = json.loads(cache.read_text()) if cache.exists() else {}
        now = libraries()
        todo = [(k, p) for k, p in now.items() if k not in old or old[k]["stamp"] != [p.stat().st_mtime_ns, p.stat().st_size, READER]]
        with ThreadPoolExecutor(8) as pool:
            for (k, p), got in zip(todo, pool.map(lambda x: classes(x[1], arch), todo)):
                old[k] = {"stamp": [p.stat().st_mtime_ns, p.stat().st_size, READER], "classes": got}
        old = {k: v for k, v in old.items() if k in now}
        if todo:
            new = cache.with_suffix(f".{os.getpid()}.new")
            new.write_text(json.dumps(old))
            new.replace(cache)
    return {k: v["classes"] for k, v in old.items() if v["classes"]}


class All:
    """All classes of all libraries together: a class is where its table has a superclass or methods of its own; categories elsewhere are added"""
    def __init__(self, arch, instead=None):  # instead: {install path: a library's tables}, to be taken for those of the one that is there now
        self.home, self.up, self.of, self.own, self.idle = {}, {}, collections.defaultdict(set), collections.defaultdict(lambda: {"-": {}, "+": {}}), collections.defaultdict(lambda: {"-": {}, "+": {}})
        self.stand_ins = {k: v.split(" ") for k, v in (l.split("\t") for l in STAND_INS.read_text().splitlines() if not l.startswith("#"))} if STAND_INS.exists() else {}
        for lib, classes in {**have(arch), **(instead or {})}.items():
            for name, c in classes.items():
                if "size" in c and name not in self.home:
                    self.home[name], self.up[name] = lib, c["up"]
                self.of[name] |= set(c["of"])
                for sign in "+-":
                    self.own[name][sign].update(c[sign])
                    for sel in c[sign]: self.idle[name][sign].pop(sel, None)
                    self.idle[name][sign].update(c["idle"][sign])

    def chain(self, name):
        seen = []
        while name and name not in seen:
            seen.append(name)
            name = self.up.get(name, "")
        return seen

    def empty(self, name):
        """A shell that swallows every message: the pair of methods that forward, and nothing else"""
        own = self.own[name]
        return "forwardInvocation:" in own["-"] and "methodSignatureForSelector:" in own["-"] and not set(own["-"]) - {"forwardInvocation:", "methodSignatureForSelector:", ".cxx_destruct"}

    def answers(self, name, sign, selector):
        """The class that answers, or None. A shell answers nothing"""
        for c in self.chain(name):
            if selector in self.own[c][sign]:
                return c
        if sign == "+" and selector in self.own["NSObject"]["-"]:
            return "NSObject"
        return None


    def there(self, name, sign, selector):
        """Does what Darling hands out as an object of this class answer? The class itself, or every private class that stands for it (stand-ins.tsv, from ask.py kinds)"""
        if self.answers(name, sign, selector): return True
        some = [r for r in self.stand_ins.get(name, []) if r != name] if sign == "-" else []
        return bool(some) and all(r in self.home and self.answers(r, sign, selector) for r in some)

    def idles(self, name, sign, selector):
        """How the method that answers does nothing (meta.py: nothing, zero, constant N, says), or "" if it does something; a private class that stands for this one and has more to say counts"""
        c = self.answers(name, sign, selector)
        how = self.idle[c][sign].get(selector, "") if c else ""
        if how == "nothing" and self.own[c][sign][selector][:1] in "@#": return ""  # one that only returns gives the object itself: a plain init, copy or self
        if how and sign == "-" and any(r != name and r in self.home and (o := self.answers(r, sign, selector)) and not self.idle[o][sign].get(selector) for r in self.stand_ins.get(name, [])): return ""
        return how


if __name__ == "__main__":
    a = All(os.environ.get("ARCH", "arm64"))
    if not sys.argv[1:]:
        print(len(a.home), "classes,", sum(a.empty(c) for c in a.home), "of them empty shells")
    for n in sys.argv[1:]:
        print(n, "nowhere" if n not in a.home else f"in {a.home[n]}, {' : '.join(a.chain(n)[1:])}; {'an empty shell; ' if a.empty(n) else ''}{' '.join(sorted(a.of[n]))}")
        for sign in "+-":
            for s, t in sorted(a.own[n][sign].items()):
                print(f"  {sign}{s}  {t}  {a.idle[n][sign].get(s, '')}")
