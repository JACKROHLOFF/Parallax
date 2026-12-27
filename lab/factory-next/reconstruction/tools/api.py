"""api.py: the public interface as Darling's own headers declare it: class -> its line of parents, and which class first declares a selector. Read once, kept in WORK/api.json."""
import json, os, re, subprocess
from pathlib import Path

TREE, WORK = Path(os.environ["TREE"]), Path(os.environ["WORK"])
COMMENT = re.compile(r"/\*.*?\*/|//[^\n]*", re.S)
HEAD = re.compile(r"@(interface|protocol)\s+(\w+)\s*(?:<[^>{;]*?>\s*)?(?:\(\s*(\w*)\s*\)|:\s*(\w+))?([^\n{;]*)")
PROP = re.compile(r"@property\s*(?:\(([^)]*)\))?\s*([^;]*?)(\w+)\s*(?:;|\bNS_|\bAPI_|__attribute|\bAVAILABLE|\bDEPRECATED)")
BLOCKPROP = re.compile(r"@property\s*(?:\(([^)]*)\))?\s*[^;(]*\(\s*\^\s*(?:\w+\s+)?(\w+)\s*\)")


def methods(body):
    for m in re.finditer(r"^\s*([-+])\s*(\([^;{]*)?;?", body, re.M):
        s = body[m.start():body.find(";", m.start())]; depth, out = 0, []
        for ch in s:  # what stands in brackets are types
            if ch == "(": depth += 1
            elif ch == ")": depth -= 1
            elif not depth: out.append(ch)
        flat = "".join(out); keys = re.findall(r"(\w*)\s*:", flat)
        name = "".join(k + ":" for k in keys) if keys else (re.findall(r"\w+", flat) or [""])[0]
        if name: yield m[1], name


def read():
    out = {}
    roots = ["src/external/cocotron", "src/external/foundation/include", "src/external/corefoundation", "src/frameworks", "src/external/quicklook", "src/external/objc4/runtime"]
    for f in subprocess.run(["find", *[r for r in roots if (TREE / r).exists()], "-name", "*.h", "-path", "*include*"], cwd=TREE, capture_output=True, text=True).stdout.split():
        t = COMMENT.sub(" ", (TREE / f).read_text(errors="replace"))
        for m in HEAD.finditer(t):
            end = t.find("@end", m.end()); nxt = HEAD.search(t, m.end())
            if end < 0 or nxt and nxt.start() < end: continue  # "@protocol A;" and "@class"
            kind, name, cat, sup = m[1], m[2], m[3], m[4]
            c = out.setdefault(("P:" if kind == "protocol" else "") + name, {"up": None, "has": {}, "props": {}}); c["up"] = c["up"] or sup; body = t[m.end():end]
            for sign, sel in methods(body): c["has"].setdefault(sign + sel, f)
            for p in [*PROP.finditer(body)]:
                att, n = p[1] or "", p[3]; get = (re.search(r"getter\s*=\s*(\w+)", att) or [0, n])[1]; c["props"][n] = get; sign = "+" if "class" in re.split(r"\W+", att) else "-"; c["has"].setdefault(sign + get, f)
                if "readonly" not in att: c["has"].setdefault(sign + (re.search(r"setter\s*=\s*(\w+:)", att) or [0, f"set{n[0].upper()}{n[1:]}:"])[1], f)
    return out


_api = None


def api():
    global _api
    if _api is None:
        keep = WORK / "api.json"
        if not keep.exists(): keep.write_text(json.dumps(read()))
        _api = json.loads(keep.read_text())
    return _api


def line(cls):
    a, out = api(), []
    while cls and cls not in out: out.append(cls); cls = (a.get(cls) or {}).get("up")
    return out


_first = {}


def declares(chain, sel, sign="-"):
    """The topmost class of this chain whose header names the selector (the rule belongs there), or the nearest public one"""
    k = tuple(chain), sel, sign
    if k in _first: return _first[k]
    a, got, near = api(), None, None
    for c in chain:
        if c in a:
            near = near or c
            if sign + sel in a[c]["has"]: got = c
    _first[k] = got or near or (chain[-1] if chain else "?"); return _first[k]


if __name__ == "__main__":
    a = read(); print(len(a), "classes and protocols", sum(len(c["has"]) for c in a.values()), "methods"); (WORK / "api.json").write_text(json.dumps(a))
    print(declares(["NSScrollView", "NSView", "NSResponder", "NSObject"], "addSubview:"), declares(["NSPanel", "NSWindow", "NSResponder", "NSObject"], "setFrame:display:"), line("NSPanel"), a["P:NSToolbarDelegate"]["has"].keys())
