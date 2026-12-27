#!/usr/bin/env python3
"""refuses.py WRITTEN_FOLDERS: methods that the old factory wrote so that they raise whatever they are asked, held against what real apps were told on macOS.

The factory asked macOS with values that it had made up. Where every one of them was refused, it learned "this method raises". A real app asks with the right values, and macOS answers. So the recordings of real apps
(farm/reference/seam-*, open lists only) are the counter-evidence: a call of such a method that came back on macOS proves the written method wrong. Nothing is run; a minute."""
import collections, json, re, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; DEV = HERE.parent.parent
sys.path[:0] = [str(HERE), str(DEV / "seam")]; sys.dont_write_bytecode = True
METHOD = re.compile(r"^([-+]) ?\([^\n]*?\)\s*([^\n{]*)\n\{\n(.*?)^\}", re.M | re.S)


def selector(head):
    parts = re.findall(r"(\w+):\s*\(", head)
    return "".join(p + ":" for p in parts) if parts else head.split()[0] if head.split() else ""


def always(body):
    """Does every way through this method end in an exception? Only what the factory writes is understood: a raise as a statement of its own, or for nil and for not nil"""
    top = [l for l in body.split("\n") if re.match(r"    \S", l)]
    if any(re.match(r"    \[NSException raise", l) or re.match(r"    @throw|    objc_exception_throw", l) for l in top): return True
    raises = {m[1].strip() for m in re.finditer(r"^    if \((.*)\) \{\n        \[NSException raise[^\n]*\n    \}", body, re.M)}
    return any(re.sub("==", "!=", c) in raises for c in raises if "==" in c and "&&" not in c)


def written(root):
    out, all_ = {}, 0
    for f in sorted(Path(root).glob("*/src/*.m")):
        cls = f.stem.partition("+")[0]
        for m in METHOD.finditer(f.read_text(errors="replace")):
            all_ += 1
            if always(m[3]): out[f"{'+' if m[1] == '+' else '-'}[{cls} {selector(m[2])}]"] = f"{f.parent.parent.name}/{f.name}"
    return out, all_


def told(paths):
    """{(sign, selector): {app: [classes it was asked of, how often it came back, how often not]}} over all open recordings"""
    import seam
    app, path = paths; out = collections.defaultdict(lambda: [set(), 0, 0]); r = seam.Record(path)
    for c in r.calls:
        if c.kind != "m" or c.values == ["no such method"]: continue
        who = c.who.replace("super ", ""); sign = "+" if who.startswith("+") else "-"; row = out[sign, c.name]; row[0] |= set(r.chain(who.lstrip("+"))); row[1 if c.back is not None else 2] += 1
    return app, dict(out)


def main(root):
    import concurrent.futures as F, experiment
    bad, n = written(root); print(f"{len(bad)} of {n} written methods raise whatever they are asked")
    apps = collections.defaultdict(dict)
    with F.ProcessPoolExecutor(2) as pool:
        for app, some in pool.map(told, experiment.recordings().items(), chunksize=8):
            for name, where in bad.items():
                sign, cls, sel = name[0], *name[2:-1].split(" ", 1); row = some.get((sign, sel))
                if row and cls in row[0] and row[1]: apps[name][app] = row[1]
    print(f"{len(apps)} of them were called by real apps on macOS and came back, in {len({a for v in apps.values() for a in v})} of {len(experiment.recordings())} apps:")
    for name, some in sorted(apps.items(), key=lambda x: -len(x[1])): print(f"{len(some):4} apps  {name}   {bad[name]}   {', '.join(sorted(some))[:120]}")
    (HERE / "refuses.json").write_text(json.dumps({"always raise": bad, "came back on macOS": apps}, indent=1, sort_keys=True))


if __name__ == "__main__": main(sys.argv[1]) if len(sys.argv) == 2 else sys.exit(__doc__)
