"""gap.py [FRAMEWORK...]: what macOS's public Objective-C and C interface has and Darling doesn't, one line for each framework, the most wanted first.

  classes    real, shell (it is there and swallows every message), missing         methods    those of public classes that nobody answers
  functions, variables: names that no library exports                             apps       of the surveyed ones (demand/needs.py), how many ask for a class, function or variable by name that is missing or a shell

With a FRAMEWORK: the names themselves, with the number of apps. TSV=file writes everything. SURVEY is compat/survey.py's list of the public interface (made on a Mac, never kept in the repository)."""
import collections, json, os, sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parent.parent)]
SHARE = Path(os.environ.get("SHARE", "/share"))
SURVEY = Path(os.environ.get("SURVEY") or SHARE / "survey.tsv")
# frameworks for other machines than this one, or that nobody can use without Apple's hardware or servers behind them
ALIAS = {"System": "", }


class Public:
    """macOS's public interface, by framework"""
    def __init__(self, survey=SURVEY):
        self.classes, self.up, self.of, self.methods, self.properties, self.protocols = {}, {}, collections.defaultdict(list), collections.defaultdict(dict), collections.defaultdict(dict), {}
        self.functions, self.variables, self.required, self.numbers = {}, {}, collections.defaultdict(dict), {}
        for line in open(survey, encoding="utf-8"):
            r = line.rstrip("\n").split("\t")
            if r[0] == "C": self.classes[r[2]], self.up[r[2]] = r[1], r[3]
            elif r[0] == "I": self.of[r[2]].append(r[3])
            elif r[0] == "M": self.methods[r[2]][r[3] + r[4]] = (r[5], r[1], r[-1])
            elif r[0] == "P": self.properties[r[2]][r[3]] = (r[4], r[1], r[-1])
            elif r[0] == "O": self.protocols[r[2]] = r[1]
            elif r[0] == "R": self.required[r[2]][r[3] + r[4]] = (r[5], r[1], r[-1])
            elif r[0] == "F": self.functions[r[2]] = (r[3], r[1], r[-1])
            elif r[0] == "V": self.variables[r[2]] = (r[3], r[1], r[-1])
            elif r[0] == "N": self.numbers[r[2]] = (r[3], r[1])


def wanted():
    """{symbol: apps}, {selector: apps}"""
    symbols, sent = collections.defaultdict(set), collections.defaultdict(set)
    for f in sorted((SHARE / "demand").glob("*.json")):
        app = json.loads(f.read_text())
        for part in ("hard", "weak"):
            for names in app.get(part, {}).values():
                for n in names: symbols[n.removeprefix("_")].add(f.stem)
        for n in app.get("sent", []): sent[n].add(f.stem)
    return symbols, sent


def gaps(public, there, exported, symbols, sent):
    """[(framework, kind, name, state, apps)]"""
    out = []
    for name, framework in public.classes.items():
        apps = symbols.get("OBJC_CLASS_$_" + name, set()) | symbols.get("OBJC_METACLASS_$_" + name, set())
        state = "missing" if name not in there.home else "shell" if there.empty(name) else "real"
        out.append((framework, "class", name, state, apps))
        if state != "real": continue
        for m, (types, by, when) in public.methods[name].items():
            if not there.answers(name, m[0], m[1:]): out.append((by, "method", f"{m[0]}[{name} {m[1:]}]", "missing", sent.get(m[1:], set())))
        for p, (types, by, when) in public.properties[name].items():
            getters = [p, "is" + p[:1].upper() + p[1:]]
            if not any(there.answers(name, sign, g) for g in getters for sign in "-+"): out.append((by, "method", f"-[{name} {p}]", "missing", sent.get(p, set()) | sent.get(getters[1], set()) | sent.get("set" + p[:1].upper() + p[1:] + ":", set())))
    for kind, names in (("function", public.functions), ("variable", public.variables)):
        for n, (types, by, when) in names.items():
            if by != "System" and n not in exported: out.append((by, kind, n, "missing", symbols.get(n, set())))
    return out


def main():
    import have, names
    arch = os.environ.get("ARCH", "arm64")
    public, there = Public(), have.All(arch)
    exported = {n.removeprefix("_") for _, got in names.index(arch).values() for n in got}
    found = gaps(public, there, exported, *wanted())
    if out := os.environ.get("TSV"):
        Path(out).write_text("".join(f"{a}\t{b}\t{c}\t{d}\t{len(e)}\t{' '.join(sorted(e))}\n" for a, b, c, d, e in found))
    if sys.argv[1:]:
        for f, kind, name, state, apps in sorted(found, key=lambda x: (x[0], x[1], -len(x[4]), x[2])):
            if f in sys.argv[1:] and state != "real": print(f"{f:22} {kind:8} {state:8} {len(apps):3} {name}")
        return
    rows = collections.defaultdict(lambda: collections.Counter())
    for f, kind, name, state, apps in found:
        rows[f][kind, state] += 1
        if state != "real" and kind != "method": rows[f]["asked"] += bool(apps); rows[f].setdefault("apps", 0)
    who = collections.defaultdict(set)
    for f, kind, name, state, apps in found:
        if state != "real" and kind != "method": who[f] |= apps
    print(f"{'framework':34} {'apps':>4} {'names asked':>11} | classes {'real':>5} {'shell':>5} {'missing':>7} | methods {'missing':>7} | functions, variables missing")
    total = collections.Counter()
    for f in sorted(rows, key=lambda f: (-len(who[f]), f)):
        r = rows[f]
        total.update({k: v for k, v in r.items()})
        print(f"{f:34} {len(who[f]):4} {r['asked']:11} |         {r['class', 'real']:5} {r['class', 'shell']:5} {r['class', 'missing']:7} |         {r['method', 'missing']:7} | {r['function', 'missing']:5} {r['variable', 'missing']:5}")
    print(f"{'all':34} {len(set().union(*who.values())):4} {total['asked']:11} |         {total['class', 'real']:5} {total['class', 'shell']:5} {total['class', 'missing']:7} |         {total['method', 'missing']:7} | {total['function', 'missing']:5} {total['variable', 'missing']:5}")


if __name__ == "__main__":
    main()
