#!/usr/bin/env python3
"""index.py TREE OUT.json [GENERATED...]: every Objective-C method and C function that a Darling source tree writes, and whether its body does anything.
Reads source only: no build, no Mac, no lab. About half a minute with 4 processors.

OUT: {"methods": {class: {"+sel" or "-sel": [kind, file, line]}}, "supers": {class: superclass}, "props": {class: {name: [getter, setter or ""]}}, "functions": {name: [kind, file, line]}, "shells": [classes that hand every message to nobody]}
kind: "" does something; "empty" (no statement); "const" (only gives back nil, 0, NO...); "stub" (says it isn't written); "generated" is put before the kind for sources named in GENERATED (the factory's frameworks)."""
import concurrent.futures, json, os, re, sys
from pathlib import Path

SKIP = re.compile(r"/(tests?|Tests?|testing|UIKit|openjdk|perl|ruby|python|WebCore|WTF|examples?|samples?|dev-stubs|i386|\.git|DerivedData)/")
CODE = (".m", ".mm", ".c", ".cpp", ".cc", ".h", ".swift")
TOKEN = re.compile(r'/\*.*?\*/|//[^\n]*|@?"(?:\\.|[^"\\\n])*"|\'(?:\\.|[^\'\\\n])*\'', re.S)
SAYS = re.compile(r"NSUnimplementedMethod|NSUnsupportedMethod|NSUnimplementedFunction|STUB|[Uu]nimplemented|not implemented|O2Unimplemented|O2InvalidAbstractInvocation|\bNSInvalidAbstractInvocation")
CONST = re.compile(r"^(\(void\)\s*\w+;\s*)*(if\s*\(\w+(\s*!=\s*(NULL|nil))?\)\s*\*?\s*\*?\w+\s*=\s*(nil|NULL|0|NO);\s*)*return\s*(\(\s*[\w\s\*]+\)\s*)?(nil|NULL|0|0\.0f?|NO|FALSE|false|@\"\"|@\[\]|@\{\}|\(\w+\)\{\s*0?\s*\}|NSZeroRect|NSZeroSize|NSZeroPoint|CGRectZero|CGSizeZero|CGPointZero|-1|Nil|NULL)\s*;$")
CLASS = re.compile(r"^[ \t]*@(implementation|interface)[ \t]+(\w+)[ \t]*(\([^)\n]*\)|:[ \t]*(\w+))?", re.M)
METHOD = re.compile(r"^[ \t]*([-+])[ \t]*(\([^;{]*?\))?[ \t]*([\w$][^;{]*?)[ \t\n]*;?[ \t\n]*(__attribute__[^\n{]*)?\{", re.M)
PROPERTY = re.compile(r"@property\s*(\([^)]*\))?\s*([^;@{]*?);", re.S)
FUNCTION = re.compile(r"^(?!\s|#|@|else|typedef|struct|enum|union|return|static|using|namespace|class|template)([A-Za-z_][\w \t\*]*?[\s\*])([A-Za-z_]\w+)\s*\(([^;{}]*?)\)\s*(__attribute__\s*\(\(.*?\)\)\s*)?\{", re.M)


def blank(m):
    t = m.group(0)
    if t.startswith("/"): return re.sub(r"[^\n]", " ", t)
    return t[0:2] + t[2:-1].replace("{", " ").replace("}", " ").replace(";", " ").replace("@", " ") + t[-1] if len(t) > 3 else t


def end(s, at):
    depth = 0
    for m in re.compile(r"[{}]").finditer(s, at):
        depth += 1 if m.group() == "{" else -1
        if depth == 0: return m.end()
    return len(s)


def kind(body):
    b = re.sub(r"\s+", " ", body[1:-1]).strip()
    b = re.sub(r"^(PRINT_STUB|static int verbose[^;]*; )", "", b).strip()
    if not b: return "empty"
    if SAYS.search(b) and len(b) < 400: return "stub"
    b2 = re.sub(r"\(void\)\s*\w+;\s*", "", b).strip()
    if not b2: return "empty"
    return "const" if CONST.match(b2) else ""


def selector(text):
    text = re.sub(r"\([^()]*(\([^()]*(\([^()]*\)[^()]*)*\)[^()]*)*\)", " ", text)  # types
    text = re.sub(r"__\w+(\([^)]*\))?|NS_\w+(\([^)]*\))?|API_\w+(\([^)]*\))?", " ", text)
    parts = re.findall(r"(\w+)?\s*:", text)
    if parts: return "".join((p or "") + ":" for p in parts)
    m = re.match(r"\s*(\w+)", text)
    return m.group(1) if m else ""


def read(job):
    path, generated = job
    try: raw = open(path, errors="replace").read()
    except OSError: return None
    if "@implementation" not in raw and "@interface" not in raw and not path.endswith((".c", ".cpp", ".cc", ".m", ".mm")): return None
    s = TOKEN.sub(blank, raw); methods, supers, props, functions, shells = [], {}, [], [], []; pre = "generated " if generated else ""
    line = lambda at: s.count("\n", 0, at) + 1
    spots = list(CLASS.finditer(s)); inside = []
    for m in spots:
        stop = s.find("@end", m.end()); stop = len(s) if stop < 0 else stop
        name, body = m.group(2), s[m.end():stop]; inside.append((m.start(), stop))
        if m.group(4): supers[name] = m.group(4)
        for p in PROPERTY.finditer(body):
            words = p.group(2); how = p.group(1) or ""
            names = re.search(r"\(\s*\^\s*(\w+)\s*\)", words)
            found = [names.group(1)] if names else [re.sub(r"\s*(NS_|API_|__|UI_|CF_|AV_|DEPRECATED|AVAILABLE).*$", "", w, flags=re.S).split()[-1].strip("* ") if re.sub(r"\s*(NS_|API_|__|UI_|CF_|AV_|DEPRECATED|AVAILABLE).*$", "", w, flags=re.S).split() else "" for w in words.split(",")]
            for n in found:
                if not re.fullmatch(r"\w+", n or ""): continue
                g = re.search(r"getter\s*=\s*(\w+)", how); t = re.search(r"setter\s*=\s*(\w+:)", how)
                props.append((name, n, g.group(1) if g else n, "" if "readonly" in how else t.group(1) if t else f"set{n[0].upper()}{n[1:]}:", m.group(1) == "implementation" or "(" in (m.group(3) or ""), "class" in how))
        if m.group(1) != "implementation": continue
        got = list(METHOD.finditer(body)); real = 0
        for x in got:
            at = x.end() - 1; b = body[at:end(body, at)]; sel = selector(x.group(3))
            if not sel: continue
            k = kind(b)
            if "DarlingStubForwardInvocation" in b or (sel == "forwardInvocation:" and "STUB" in raw[m.end() + at:m.end() + at + len(b)]): shells.append(name); continue
            if sel == "methodSignatureForSelector:" and re.search('v@:|DarlingStubMethodSignature', raw[m.end() + at:m.end() + at + len(b)]): continue
            methods.append((name, x.group(1) + sel, pre + k, path, line(m.end() + x.start())))
        for x in re.finditer(r"@(synthesize|dynamic)\s+([^;]*);", body):
            for w in x.group(2).split(","): props.append((name, w.split("=")[0].strip(), None, x.group(1), True, False))
    if not path.endswith((".h", ".swift")):
        for x in FUNCTION.finditer(s):
            if any(a <= x.start() < b for a, b in inside) and False: continue
            at = x.end() - 1; functions.append((x.group(2), pre + kind(raw[at:end(s, at)] if True else ""), path, line(x.start())))
    return methods, supers, props, functions, shells


def main():
    tree, out, more = Path(sys.argv[1]).resolve(), sys.argv[2], [Path(p).resolve() for p in sys.argv[3:]]
    jobs = []
    for root, generated in [(tree / "src", False)] + [(g, True) for g in more]:
        for d, ds, fs in os.walk(root):
            if SKIP.search(d + "/"): ds[:] = []; continue
            jobs += [(os.path.join(d, f), generated) for f in fs if f.endswith(CODE[:6])]
    M, S, P, F, shells = {}, {}, {}, {}, set()
    with concurrent.futures.ProcessPoolExecutor(os.cpu_count()) as pool:
        for r in pool.map(read, jobs, chunksize=64):
            if not r: continue
            for c, sel, k, p, n in r[0]:
                old = M.setdefault(c, {}).get(sel); new = [k, os.path.relpath(p, tree), n]
                if old is None or (old[0] and not k) or (old[0].startswith("generated") and not k.startswith("generated") and (not k or old[0] != "generated ")): M[c][sel] = new
            for c, sup in r[1].items(): S.setdefault(c, sup)
            for c, n, g, t, own, cls in r[2]:
                if g is None: P.setdefault(c, {}).setdefault("@" + t, []).append(n)
                else: P.setdefault(c, {})[n] = [g, t, own, cls]
            for n, k, p, l in r[3]:
                if n not in F or (F[n][0] and not k): F[n] = [k, os.path.relpath(p, tree), l]
            shells.update(r[4])
    json.dump({"methods": M, "supers": S, "props": P, "functions": F, "shells": sorted(shells)}, open(out, "w"))
    print(f"{len(jobs)} files, {len(M)} classes, {sum(map(len, M.values()))} methods, {len(F)} functions, {len(shells)} shell classes")


if __name__ == "__main__": main()
