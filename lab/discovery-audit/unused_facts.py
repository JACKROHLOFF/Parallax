#!/usr/bin/env python3
"""unused_facts.py: which facts do we record on macOS and never hold against Darling?

    python3 -B unused_facts.py [--json FILE]

Walks through all recordings (never the blind lists), collects every field, and looks for its name among the texts of the programs that read recordings. Three answers:
  compared     named in one of the programs that see both sides (against.py, functions.py, causes.py, unlock.py)
  graded only  named only in farm.py: it judges Darling by itself, nobody asks what macOS did there
  unread       named nowhere: a new field of a recording appears here by itself
A name is looked for together with its parent, as a whole text of the program (not in comments). So "compared" may be too kind (the name can mean something else there), "unread" is hard to be wrong about."""
import ast, collections, json, sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path[:0] = [str(Path(__file__).resolve().parent)]
import common

BOTH, ALONE = ("against.py", "functions.py", "causes.py", "unlock.py"), ("farm.py",)
NAMED_BY_APP = {"use.commands.did", "use.not checked"}  # their keys are names of the app's things, not fields
ANY = {"use.web"}  # their keys only say when; every program goes through all of them
SAME = ("use.tree", "tree")  # older recordings have the tree one step higher


def fields(value, path="", out=None):
    """{path: how often it has something in it}; lists don't count as a step"""
    out = collections.Counter() if out is None else out
    if isinstance(value, dict):
        for k, v in value.items():
            if path in NAMED_BY_APP: continue
            here = f"{path}.{k}" if path else k
            if here == SAME[0]: here = SAME[1]
            out[here] += v not in (None, "", [], {}, 0, False)
            if here in ANY: v = list(v.values()) if isinstance(v, dict) else v
            fields(v, here, out)
    elif isinstance(value, list):
        for v in value: fields(v, path, out)
    return out


def texts(source):
    """All texts of a program, without those that only explain it"""
    tree = ast.parse(source)
    said = {id(n.body[0].value) for n in ast.walk(tree) if isinstance(n, (ast.Module, ast.FunctionDef, ast.ClassDef)) and n.body and isinstance(n.body[0], ast.Expr)}
    return {n.value for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in said}


def named(path, known):
    *up, last = path.split(".")
    return last in known and (not up or up[-1] in known or up[-1] == "use")


def sort(found, programs):
    """{path: "compared" | "graded only" | "unread"}; PROGRAMS {file name: its texts}"""
    by = lambda path, some: any(named(path, programs.get(p, ())) for p in some)
    return {path: "compared" if by(path, BOTH) else "graded only" if by(path, ALONE) else "unread" for path in found}


def look():
    found, apps = collections.Counter(), 0
    for some in common.recordings().values():
        for r in some.values(): apps += 1; found.update({p: bool(n) for p, n in fields(r).items()})
    return found, apps, sort(found, {p: texts((common.DEV / "farm" / p).read_text()) for p in BOTH + ALONE})


def main(args):
    found, apps, verdict = look()
    for word, about in (("unread", "nobody reads them"), ("graded only", "only Darling is judged by them, macOS's answer is not asked"), ("compared", "held against macOS")):
        some = sorted((p for p, v in verdict.items() if v == word), key=lambda p: (-found[p], p))
        print(f"\n{word}: {len(some)} of {len(verdict)} fields; {about} (field, recordings of {apps} that have something in it)")
        print("  " + "; ".join(f"{p} {found[p]}" for p in some))
    if "--json" in args: Path(args[args.index("--json") + 1]).write_text(json.dumps({p: {"verdict": v, "recordings": found[p]} for p, v in sorted(verdict.items())}, indent=1) + "\n")


if __name__ == "__main__": main(sys.argv[1:])
