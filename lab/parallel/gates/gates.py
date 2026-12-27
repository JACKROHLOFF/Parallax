#!/usr/bin/env python3
"""gates.py INDEX.json REFERENCE_FOLDER [TOP]: what genuine macOS did for real apps and Darling's source has no code for, over all recorded apps at once and without running one.
INDEX: index.py's. REFERENCE_FOLDER: farm/reference (seam-*: one recording per app; lists named in BLIND are left out, by the tool itself).
A message counts when macOS's receiver, or a class above it, is one that Darling's source knows and no class of that line does anything in the method:
  missing  no class of the line has it          empty  it is there without a statement            const  it only gives nil, 0 or NO back, and macOS gave something else
  stub     it says that it isn't written        generated  the factory wrote it from macOS's answers: a start value or a plain field, no behaviour
OUT (TSV=file): apps, functions of apps, messages, kind, class, method, what macOS gave back most often, apps by name.   BY=class or BY=framework puts them together.   APPS=file: per app, how many of its functions meet one."""
import collections, concurrent.futures, json, lzma, os, re, sys
from pathlib import Path

WHICH = re.compile("\2[0-9a-f]+"); I, SYSTEM, HONEST = None, set(), set()
PRIVATE = re.compile(r"_|NSConcrete|NSConstant|NSTagged|OS_|NSCF|NSKVONotifying_|[\w$]+\.|_Tt|Swift|\d")
NOTHING = {"nil", "0", "void", "", "(null)", "0.0", "{0 0}", "{0 0 0 0}", "ptr 0"}
LIFE = {"retain", "release", "autorelease", "dealloc", "class", "self", "respondsToSelector:", "isKindOfClass:", "retainCount", "allocWithZone:", "alloc", "new", "init", ".cxx_destruct", ".cxx_construct", "zone", "superclass", "_isDeallocating", "_tryRetain", "hash", "isEqual:", "copy", "mutableCopy", "performSelector:", "methodSignatureForSelector:", "forwardInvocation:", "conformsToProtocol:", "initialize", "load"}


def look(chain, sel):
    """(kind, class, place): the best that Darling's source has for a message to this line of classes"""
    M, S, P, F = I["methods"], I["supers"], I["props"], set(I["shells"]); seen, best = set(), None
    line = []
    for c in chain:
        while c and c not in seen: seen.add(c); line.append(c); c = S.get(c)
    known = next((c for c in line if c in M or c in F), None)
    if chain[0] not in SYSTEM and not PRIVATE.match(chain[0]) and chain[0] not in M: return None  # a class of the app's own
    if not known: return ("no class", chain[0], "") if not all(PRIVATE.match(c) or c == "NSObject" for c in chain) else None
    for c in line:
        got = M.get(c, {}).get(sel)
        if got:
            if not got[0]: return ("", c, "")
            if best is None or best[0].startswith("generated"): best = (got[0].strip(), c, f"{got[1]}:{got[2]}")
        for name, p in P.get(c, {}).items():
            if name[0] == "@" or best: continue
            if sel[1:] in (p[0], p[1]) and (sel[0] == "+") == p[3]:
                if name in P[c].get("@dynamic", []): continue
                if c in F: continue
                best = ("field", c, "")
    if best and best[0] in ("empty", "const", "stub"):  # a class cluster: the public class is empty, those below it do the work
        for c in I["below"].get(best[1], []):
            got = M.get(c, {}).get(sel)
            if got and not got[0]: return ("", c, "")
        if f"{sel[0]}[{best[1]} {sel[1:]}]" in HONEST: return ("", best[1], "")
    if not best and known == "NSObject" and any(sel in M[c] and not M[c][sel][0] for c in I["bysel"].get(sel, [])): return ("", known, "")  # a private class of macOS's; ours has another name
    return best or ("missing", next((c for c in line if not PRIVATE.match(c)), known), "")


def one(path):
    text = WHICH.sub("", lzma.open(path).read().decode("utf-8", "replace")); app = path.name.split(".")[0]
    kinds, wait, part, out = {}, {}, "", collections.defaultdict(lambda: [0, set(), collections.Counter()]); parts, windows, order = set(), False, 0
    memo = {}
    for line in text.split("\n"):
        p = line.split("\t")
        if p[0] == "K" and len(p) > 1: kinds[p[1]] = p[1:]
        elif p[0] == "P": part = p[2] if len(p) > 2 else ""; part and parts.add(part)
        elif p[0] == "m" and len(p) > 5:
            who = p[4].replace("super ", ""); sel = ("+" if who[0] == "+" else "-") + p[5]
            if p[5] in LIFE or p[5].startswith(("_", ".")): continue
            who = who.lstrip("+-"); at = (who, sel)
            if at not in memo:
                chain = kinds.get(who, [who]); memo[at] = look(chain, sel)
            if memo[at] is None or memo[at][0] in ("", "field"): continue
            wait[p[1]] = (memo[at], sel, part or "start")
        elif p[0] == "=" and p[1] in wait:
            (k, c, place), sel, where = wait.pop(p[1]); back = p[2] if len(p) > 2 else ""
            if k in ("const", "generated const", "generated") and back in NOTHING: continue
            x = out[k, c, sel, place]; x[0] += 1; x[1].add(where); x[2][re.sub(r"\d{3,}", "#", back)[:60]] += 1
    return app, len(parts), {k: (a, sorted(b), dict(c.most_common(3))) for k, (a, b, c) in out.items()}


def main():
    global I
    I = json.load(open(sys.argv[1])); I["below"], I["bysel"] = collections.defaultdict(list), collections.defaultdict(list)
    for c, sup in I["supers"].items():
        while sup: I["below"][sup].append(c); sup = I["supers"].get(sup)
    for c, m in I["methods"].items():
        for sel in m: I["bysel"][sel].append(c)
    dev = Path(sys.argv[2]).resolve().parent.parent
    for f in (dev / "factory/objc/learned").glob("*.jsonl.xz"): SYSTEM.update(json.loads(lzma.open(f, "rt").readline()).get("getters", {}))
    HONEST.update(l.split("\t")[0] for l in open(dev / "compat/shape/honest.tsv"))
    folder, top = Path(sys.argv[2]), int(sys.argv[3]) if len(sys.argv) > 3 else 60
    blind = set(re.sub("#.*", "", (folder / "BLIND").read_text()).split()) if (folder / "BLIND").exists() else set()
    files = [f for d in sorted(folder.glob("seam-*")) if d.name.split("-")[-1] not in blind for f in sorted(d.glob("*.txt.xz"))]
    rows, functions, met = collections.defaultdict(lambda: [set(), 0, 0, collections.Counter()]), 0, {}
    with concurrent.futures.ProcessPoolExecutor(os.cpu_count()) as pool:
        for app, n, out in pool.map(one, files, chunksize=4):
            functions += n; hit = set()
            for k, (count, where, back) in out.items():
                r = rows[k]; r[0].add(app); r[1] += len([w for w in where if w != "start"]); r[2] += count; r[3].update(back); hit.update(where)
            met[app] = (n, len(hit - {"start"}))
    print(f"{len(files)} apps, {functions} functions, left out blind: {' '.join(sorted(blind))}")
    want = sorted(rows.items(), key=lambda x: (-len(x[1][0]), -x[1][1]))
    if os.environ.get("TSV"):
        with open(os.environ["TSV"], "w") as f:
            for (k, c, s, place), (a, n, m, b) in want: f.write("\t".join([str(len(a)), str(n), str(m), k, c, s, place, (b.most_common(1) or [("", 0)])[0][0], " ".join(sorted(a))]) + "\n")
    by = os.environ.get("BY")
    if by:
        g = collections.defaultdict(lambda: [set(), 0, collections.Counter()])
        for (k, c, s, place), (a, n, m, b) in rows.items():
            key = c if by == "class" else (re.search(r"/(\w+)\.framework|/frameworks/(\w+)|cocotron/(\w+)|external/(\w+)", place) or [""])[0] or c
            g[key][0].update(a); g[key][1] += n; g[key][2][f"{s}[{k[:9]} {len(a)}]"] += len(a)
        for key, (a, n, c) in sorted(g.items(), key=lambda x: -len(x[1][0]))[:top]: print(f"{len(a):4} {n:5} {key}: " + ", ".join(x for x, _ in c.most_common(7)))
        return
    for (k, c, s, place), (a, n, m, b) in want[:top]: print(f"{len(a):4} {n:5} {k:15} {c} {s}  = {(b.most_common(1) or [('', 0)])[0][0]}")


if __name__ == "__main__": main()
