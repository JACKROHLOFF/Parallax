#!/usr/bin/env python3
"""edges.py [WORD...]: what is left to write by hand, by how many apps need it. The factory gives every name of a Swift framework a body; where it knows nothing better, the body is neutral (it answers with nothing and says
"unfinished"). This lists the declarations with such a body that surveyed apps ask for: these are the ones worth a real one, in factory/swift/edges/MODULE.swift (or a rule, or an answer of macOS's).

Exact: an app counts for a declaration if it asks for one of the very names that the generated code has for it. "through": the app only asks for the type, whose function it reaches through a protocol (next() of a sequence).

  WORD: only modules whose name has it.  TOP=40 lines.  HOW=neutral,throws,missing: which kinds."""
import json, os, re, subprocess, sys
from collections import Counter, defaultdict
from pathlib import Path
import names

ARCH = os.environ.get("ARCH") or {"aarch64": "arm64"}.get(os.uname().machine, "x86_64")
FACTORY = names.LAB / "factory"
DEMAND = Path(os.environ.get("DEMAND", "/share/demand"))
THROUGH = {"next", "body", "makeBody", "encode", "makeAsyncIterator", "makeIterator", "subscript", "update", "path", "sizeThatFits", "placeSubviews", "perform", "suggestedEntities", "entities"}


def asked_names():
    """{Swift name: {app}} of the surveyed apps"""
    out = defaultdict(set)
    for f in DEMAND.rglob("*.json"):
        d = json.loads(f.read_text())
        for hard in ("hard", "weak"):
            for ns in (d.get(hard) or {}).values():
                for n in ns:
                    if n.startswith("_$s"):
                        out[n].add(f.stem)
    return out


def main(words):
    kinds, asked = set((os.environ.get("HOW") or "neutral,throws,missing").split(",")), asked_names()
    total, rows, ordered = Counter(), [], ("missing", "throws", "neutral", "partly", "kept", "real")
    for f in sorted(FACTORY.glob("*/report.json")):
        r = json.loads(f.read_text())
        module = r["module"]
        if words and not any(w in module for w in words):
            continue
        have = set()
        for o in f.parent.glob(f"{module}Written.{ARCH}.o"):
            have |= set(subprocess.run([str(names.NM), "--defined-only", "-g", "-j", str(o)], capture_output=True, text=True).stdout.split())
        mine = {n for n in have if n in asked}
        plain = lambda n: re.sub(r"^NS(?=[A-Z])", "", n.strip("`"))
        by, types = defaultdict(set), defaultdict(set)
        for n, text in names.demangled(mine).items():
            path, labels = names.entity(text)
            if not path:
                continue
            key = tuple(plain(p) for p in path[-2:])
            by[(key, labels)] |= asked[n]
            by[(key, None)] |= asked[n]
            for i in range(1, len(path) + 1):
                types[tuple(plain(p) for p in path[:i])] |= asked[n]
        best = {}
        for full, labels, how, line in r.get("how", []):
            key = (full, tuple(labels) if labels is not None else None)
            if key not in best or ordered.index(how) < ordered.index(best[key]):
                best[key] = how
        for (full, labels), how in best.items():
            path = [plain(p) for p in full.split(".")]
            apps, through = by.get((tuple(path[-2:]), labels)) or by.get((tuple(path[-2:]), None)) if labels is None else by.get((tuple(path[-2:]), labels)), ""
            if not apps and path[-1] in THROUGH and len(path) > 1:
                apps, through = types.get(tuple(path[:-1])), "through"
            total[(how, bool(apps))] += 1
            if apps and how in kinds:
                rows.append((len(apps), module, full + ("(" + "".join(l + ":" for l in labels) + ")" if labels is not None else ""), how, sorted(apps), through))
    print("written by the factory: " + ", ".join(f"{sum(v for (h, _), v in total.items() if h == how)} {how} ({total[(how, True)]} asked for by an app)" for how in ("real", "kept", "partly", "neutral", "throws", "missing")))
    by = defaultdict(set)
    for n, m, full, how, apps, _ in rows:
        by[m] |= set(apps)
    print("apps that ask for an unfinished one, by module: " + ", ".join(f"{m} {len(a)}" for m, a in sorted(by.items(), key=lambda x: -len(x[1]))))
    rows.sort(key=lambda r: (bool(r[5]), -r[0], r[1], r[2]))
    for n, m, full, how, apps, through in rows[:int(os.environ.get("TOP", 40))]:
        print(f"{n:4} {how:8} {m}: {full}   {' '.join(apps[:3])}{'  (through a protocol)' if through else ''}")


if __name__ == "__main__":
    main(sys.argv[1:])
