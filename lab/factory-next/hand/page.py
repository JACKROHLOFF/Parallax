#!/usr/bin/env python3
"""page.py RUN [APP...]: every application of a run that doesn't work, on one page: what it said last, what it threw, where it ended, what Darling lacked. Reading thirty ends side by side shows what they share,
which reading one after the other doesn't. RUN is a folder of farm/results (m-v39-1). WIDE=300: characters a line."""
import collections, json, os, re, sys
from pathlib import Path
LAB = Path(os.environ.get("LAB", "/srv/lab")); sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "intelligence")); sys.dont_write_bytecode = True
import mill

SAID = re.compile(r"uncaught exception|reason:|atal error|Library not loaded|Symbol not found|Unhandled exception|terminate called|ssertion|panicked|No such file or directory$|not found$|Traceback|Error:|Failed to|cannot open")


def ends(folder, app):
    r = mill.seen(folder, app)
    if not r or r["works"] or r["works"] is None: return None
    lines = (r["d"].get("log") or "").split("\n"); last = max((i for i, l in enumerate(lines) if "WITNESS fault signal" in l), default=None); body = [l for l in lines if not l.startswith("WITNESS")]
    stack = [re.sub(r"^(top of the stack|at)?\s*", "", l) for l in lines[last + 1:last + 14] if "registers" not in l and "WITNESS blocks" not in l] if last is not None else []
    return {"why": r["why"], "code": r["d"].get("code"), "said": [l for l in body if SAID.search(l) and "going on without" not in l][-3:], "threw": [l[8:] for l in lines if l.startswith("WITNESS throws")][-3:], "ended in": [s for s in stack if s.strip()][:7],
            "lacks": collections.Counter(re.search(r"from (\S+)", l)[1].split("/")[-1] for l in lines if "going on without" in l and re.search(r"from (\S+)", l)).most_common(4), "libraries": sorted({re.sub(r".*(?:no library|have) (\S+).*", r"\1", l).split("/")[-1].rstrip(",") for l in lines if "WITNESS no library" in l or "Darling doesn't have" in l})[:8],
            "stub": sorted({l.strip() for l in lines if "stub called" in l or "unimplemented" in l})[:3], "tail": [l for l in body if l.strip()][-2:]}


if __name__ == "__main__":
    if len(sys.argv) < 2: sys.exit(__doc__)
    folder, apps = sys.argv[1], sys.argv[2:] or sorted(p.stem for p in (mill.RESULTS / sys.argv[1]).glob("*.json")); wide = int(os.environ.get("WIDE", "230")); shared = collections.defaultdict(set)
    for a in apps:
        if not (e := ends(folder, a)): continue
        print(f"\n{a}: {e['why']}, code {e['code']}")
        for k in ("said", "threw", "stub"):
            for l in e[k]: print(f"  {k}: {l[-wide:] if k == 'said' else l[:wide]}")
        if e["ended in"]: print("  ended in:", " < ".join(s[:70] for s in e["ended in"])[:wide * 2])
        elif not e["said"]: print("  last:", " / ".join(e["tail"])[-wide:])
        if e["lacks"]: print("  names missing:", ", ".join(f"{n} {k}" for k, n in e["lacks"]))
        if e["libraries"]: print("  libraries missing:", ", ".join(e["libraries"]))
        for s in e["ended in"]: shared[re.sub(r"\+0x\w+$", "", s)].add(a)
        for l in e["libraries"]: shared["no " + l].add(a)
        for k, n in e["lacks"]: shared["names of " + k].add(a)
    print("\nSHARED"); [print(f"  {len(v)}  {k[:110]}: {' '.join(sorted(v))[:150]}") for k, v in sorted(shared.items(), key=lambda x: -len(x[1])) if len(v) > 1 and not re.search(r"linux_syscall|dserver_rpc|pthread_kill|_darling_bsd|^\?|libdyld|start\b|CFRunLoop|nextEvent|NSApplication run|autorelease", k)][:25]
