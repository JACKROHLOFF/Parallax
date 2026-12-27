#!/usr/bin/env python3
"""raises.py TREE WRITTEN NEEDS [FRAMEWORK...]: methods of the generated frameworks (factory/objc/written) that end every call with an exception, where Darling has no method of its own.

The factory asked macOS each method once, on an object fresh from its initializer. Where macOS raised, because the object wasn't connected, configured or shown yet, the method was written so that it raises
always. In an app, whose object IS connected, configured and shown, the exception ends the app: worse than a method that does nothing.
A line each: apps that link the class and send the message, apps that send it at all, method, the exception's text, place, some apps. JSON=file for programs. Lists methods whose last statement is the
exception and that have no return before it; look at what the text says: a few are honest (abstract methods, forbidden initializers)."""
import collections, json, os, re, sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from unanswered import CLASS, body, flat, methods

LAST = re.compile(r"\[NSException\s+raise:\s*(\w+)\s+format:\s*@\"((?:[^\"\\]|\\.)*)\"[^;]*\];\s*$", re.S)


def main():
    tree, written, needs, wanted = *map(Path, sys.argv[1:4]), set(sys.argv[4:])
    apps = {p.stem: set(flat(json.loads(p.read_text()))) for p in sorted(needs.rglob("*.json"))}
    rows, classes = [], set()
    for p in sorted(written.rglob("*.m*")):
        frame = p.relative_to(written).parts[0]
        if p.suffix not in (".m", ".mm") or wanted and frame not in wanted: continue
        text = re.sub(r"//[^\n]*", "", p.read_text(errors="replace"))
        for sign, owner, selector, _, m in methods(text):
            code = body(text, m.end() - 1)[1:].strip()
            code = re.sub(r"\s*(?:return[^;]*;|__builtin_unreachable\(\);)\s*$", "", code) if re.search(r"raise:[^;]*;\s*return[^;]*;\s*$", code) else code
            last = LAST.search(code)
            if not last: continue
            depth = code[:last.start()].count("{") - code[:last.start()].count("}")
            if depth or re.search(r"\breturn\b", code[:last.start()]): continue
            rows.append((owner, sign, selector, last[1], last[2], f"{frame}/{p.name}:{text.count(chr(10), 0, m.start()) + 1}")); classes.add(owner)
    own = set()
    for p in (tree / "src").rglob("*.m*"):
        if p.suffix not in (".m", ".mm") or re.search(r"/(tests?|WebKit|dev-stubs)/", str(p)): continue
        text = p.read_text(errors="replace")
        if classes.intersection(CLASS.findall(text)): own.update((o, s, n) for s, o, n, _, _ in methods(text) if o in classes)
    out = []
    for owner, sign, selector, kind, says, place in rows:
        if (owner, sign, selector) in own: continue
        send = sorted(a for a, w in apps.items() if selector in w); link = [a for a in send if f"_OBJC_CLASS_$_{owner}" in apps[a]]
        out.append({"apps": len(link), "send": len(send), "method": f"{sign}[{owner} {selector}]", "exception": kind, "says": says, "where": place, "names": link or send})
    out.sort(key=lambda r: (-r["apps"], -r["send"], r["method"]))
    for r in out: print(r["apps"], r["send"], r["method"], r["says"][:110], r["where"], " ".join(r["names"][:6]), sep="\t")
    print(f"{len(rows)} generated methods always raise; Darling has {len(rows) - len(out)} of them itself; {len(out)} are left, {sum(r['apps'] > 0 for r in out)} of these sent by apps that link the class", file=sys.stderr)
    if os.environ.get("JSON"): Path(os.environ["JSON"]).write_text(json.dumps(out, indent=1) + "\n")


if __name__ == "__main__": main()
