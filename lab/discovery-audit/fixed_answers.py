#!/usr/bin/env python3
"""fixed_answers.py TREE INDEX.json: which methods of Darling always give one built-in answer where macOS gave real apps another? Nothing is run.

`- (BOOL)start { return NO; }` is there, answers and logs nothing: a count of missing names calls it done. This finds every method whose whole body returns a literal (a log line before it changes nothing) and holds it against what macOS answered 446 recorded apps.

TREE        Darling's source with everything laid in (branch claude/compat-research, research/forecast/get_tree.sh TREE)        INDEX.json   its methods (research/forecast/source_index.py)
--json OUT  all of it      --most N  rows shown (40)

sure    no class below it in the source gives a real answer        maybe   a class below it does, and may be the one that apps meet (events, session tasks: LOCKED_GETTER(...) counts too): read before believing
Left out: a factory method (written/) of a class that hand-written source also implements, since the hand-written one may be what is built.
An answer that differs is measured; whether an app suffers is a hypothesis: 1 for a scroll bar's style can be this Mac's setting. Read the source and the row's answers before filing. Lists named in farm/reference/BLIND are not opened."""
import argparse, collections, json, re
from pathlib import Path

import common, waits
import seam  # waits.py knows the way

IMPL = re.compile(r"^\s*@implementation\s+(\w+)\s*(\(?)|^\s*@end", re.M)
HEAD = re.compile(r"^([-+])\s*\([^;{]*?\)\s*([^;{]*?)\s*\{", re.M)
MACRO = re.compile(r"^[A-Z][A-Z0-9_]{3,}\(([^()\n]*)\)\s*;?$", re.M)  # LOCKED_OBJECT_GETTER(NSError *, error, _error)
FIXED = re.compile(r'(?:\s*(?:NSLog|printf|fprintf|NSUnimplementedMethod|NSUnsupportedMethod|STUB|\w*_STUB|\(void\)\s*\w+)\s*(?:\([^;]*\))?\s*;)*\s*return\s*\(?\s*(YES|NO|nil|NULL|TRUE|FALSE|true|false|-?[\d.]+f?|@"[^"]*"|\[NSArray array\]|\[NSDictionary dictionary\]|@\[\]|@\{\})\s*\)?\s*;\s*\}')
SAYS = {"YES": "1", "TRUE": "1", "true": "1", "NO": "0", "FALSE": "0", "false": "0", "NULL": "nil", "[NSArray array]": "array0()", "@[]": "array0()", "[NSDictionary dictionary]": "dictionary0()", "@{}": "dictionary0()"}


def bodies(text):
    """([(class, sign and selector, literal or None, line)], classes implemented here, categories aside)"""
    text = waits.COMMENT.sub(lambda m: m[0] if m[0][0] == '"' else re.sub(r"[^\n]", " ", m[0]), text)
    marks = [(m.start(), m[1]) for m in IMPL.finditer(text)]; whole = {m[1] for m in IMPL.finditer(text) if m[1] and not m[2]}; out = []
    for m in HEAD.finditer(text):
        cls = next((n for at, n in reversed(marks) if at < m.start()), None)
        if not cls: continue
        fixed = FIXED.match(text, m.end()); name = re.sub(r"\([^()]*(?:\([^()]*(?:\([^()]*\)[^()]*)*\)[^()]*)*\)\s*\w+", "", m[2])
        out.append((cls, m[1] + re.sub(r"\s", "", name), fixed[1] if fixed else None, text.count("\n", 0, m.start()) + 1))
    for m in MACRO.finditer(text):  # a macro that writes a getter: nothing says which word is its name, so every one counts as a real answer
        if cls := next((n for at, n in reversed(marks) if at < m.start()), None): out += [(cls, "-" + w, None, text.count("\n", 0, m.start()) + 1) for w in re.findall(r"\b[a-z]\w*\b", m[1])]
    return out, whole


def read(path): return bodies(Path(path).read_text(errors="replace"))


def answers(folder, app, path):
    """{(sign, class chain, selector): how often macOS gave which answer}"""
    r = seam.Record(path); out = collections.defaultdict(collections.Counter)
    for c in r.calls:
        if c.kind == "m" and c.back: out["+" if c.who.startswith("+") else "-", tuple(r.chain(c.who.lstrip("+").removeprefix("super "))), c.name][c.back[0][:60]] += 1
    return dict(out)


def job(path): return answers(*path)


def same(literal, answer):
    """Is macOS's answer the literal that the source returns?"""
    want = SAYS.get(literal, literal.lstrip("@"))
    if answer == want or want in ("0", "nil") and answer in ("0", "nil"): return True
    try: return abs(float(answer) - float(want.rstrip("f"))) < 1e-6
    except ValueError: return False


def judge(found, recorded, above):
    """found: [(path in the tree, bodies())]; recorded: [(app, answers())]"""
    has = collections.defaultdict(set)
    for p, (rows, _) in found:
        if not p.startswith("written/"):
            for r in rows: has[r[0]].add(r[1])
    # a class that only logs "Stub called" is no hand-written one: the factory's replaces it
    hand = {c for p, (_, w) in found if not p.startswith("written/") for c in w if not has[c] or not all(n[1:] in ("methodSignatureForSelector:", "forwardInvocation:") for n in has[c])}; every = collections.defaultdict(list)
    for path, (rows, whole) in found:
        for cls, sel, literal, line in rows:
            if path.startswith("written/") and cls in whole and cls in hand: continue
            every[cls, sel].append((literal, f"{path}:{line}"))
    for k, defs in every.items():  # hand-written goes before the factory's
        every[k] = [d for d in defs if not d[1].startswith("written/")] or defs
    below = collections.defaultdict(set)
    for cls, sel in every:
        k, seen = cls, set()
        if all(v is None for v, _ in every[cls, sel]):
            while (k := above.get(k)) and k not in seen: seen.add(k); below[k, sel].add(cls)
    rows = {}
    for app, got in recorded:
        for (sign, chain, name), values in got.items():
            cls = next((k for k in chain if (k, sign + name) in every), None)
            if not cls or any(v is None for v, _ in every[cls, sign + name]): continue
            literal, where = every[cls, sign + name][0]; r = rows.setdefault(f"{sign}[{cls} {name}]", {"other": set(), "same": set(), "answers": collections.Counter(), "returns": literal, "where": where, "below": sorted(below[cls, sign + name])})
            for a, n in values.items(): r["answers"][a[:40]] += n; r["same" if same(literal, a) else "other"].add(app)
    out = [{"method": m, "apps": len(r["other"]), "asked by": len(r["other"] | r["same"]), "returns": r["returns"], "macOS": r["answers"].most_common(4), "where": r["where"], "sure": not r["below"], "real answer in": r["below"][:4], "some": sorted(r["other"])[:12]} for m, r in rows.items() if r["other"]]
    return sorted(out, key=lambda r: (not r["sure"], -r["apps"], r["method"]))


def measure(tree, index):
    tree = Path(tree); files = [p for root in (tree / "tree/src", tree / "written") for p in root.rglob("*") if p.suffix in (".m", ".mm") and not waits.SKIP.search(str(p)) and p.is_file()]
    jobs = common.seams()
    return judge([(str(p.relative_to(tree)).removeprefix("tree/"), b) for p, b in zip(files, common.spread(read, [str(p) for p in files]))], [(j[1], a) for j, a in zip(jobs, common.spread(job, jobs))], index["above"])


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("tree"); p.add_argument("index"); p.add_argument("--json"); p.add_argument("--most", type=int, default=40); a = p.parse_args()
    rows = measure(a.tree, json.loads(Path(a.index).read_text())); print(f"{len(rows)} methods with one built-in answer where macOS gave another; {sum(r['sure'] for r in rows)} sure")
    for r in rows[:a.most]: print(f"  {'sure ' if r['sure'] else 'maybe'} {r['apps']:3} {r['method']} returns {r['returns']}; macOS {r['macOS']}  {r['where']}"[:240])
    if a.json: Path(a.json).write_text(json.dumps(rows, indent=1, ensure_ascii=False) + "\n")


if __name__ == "__main__": main()
