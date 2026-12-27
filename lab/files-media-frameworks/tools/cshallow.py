#!/usr/bin/env python3
"""cshallow.py TREE NEEDS [FRAMEWORK...]: C functions that surveyed apps link to and that Darling's source answers without doing the work.

demand.py counts names, stubs.py finds "STUB: ... called", dead.py needs a built Darling. This one only reads source, and looks one step deeper: which arguments a function never
looks at. A setter that ignores its value, a reader that never fills its answer or a call that always refuses are all "there" for the other checks.

TREE   Darling's source with our patches (get_tree.sh of the research branch, or any patched checkout)
NEEDS  the folder of compat/demand/needs-*.tar.xz, unpacked: which app links to which name
Output, a line each: kind, apps, framework, function, what was seen, file:line, some apps. JSON=file writes the same for programs.

Kinds   missing    no definition found by name (may be a macro, assembly or alias: look before you believe it)
        stub       says so itself
        constant   calls nothing, reads no argument and returns a constant (or nothing)
        ignores    does something, but never looks at the arguments named
Read as leads, not as faults: some functions are right to ignore an argument (a reserved one) or to answer always the same."""
import collections, json, os, re, sys
from pathlib import Path

DEFAULT = """CoreFoundation CoreServices ApplicationServices CoreGraphics ImageIO CoreText AudioToolbox AudioUnit CoreAudio CoreMedia CoreVideo VideoToolbox AVFoundation AVFAudio
CoreMIDI Foundation IOKit DiskArbitration Security SystemConfiguration ServiceManagement UniformTypeIdentifiers MediaToolbox CFNetwork QuickLook OpenAL IOSurface ColorSync Carbon
libSystem Accelerate""".split()
SKIP = re.compile(r"/(tests?|build|third_party|openjdk|perl|python|ruby|vim|bash|openssl|libressl[^/]*|stage|gen|bsd|osfmk|duct-tape|libkern|dev-stubs|libgmalloc|pgo)/", re.I)
DEF = re.compile(r"^(?P<head>(?:[A-Za-z_][\w\s\*,()\"]*?[\s\*]))(?P<name>[A-Za-z_]\w*)\s*\((?P<args>[^;{}]*)\)\s*(?:__\w+(?:\([^)]*\))?\s*)*\{", re.M)
NOISE = re.compile(r"/\*.*?\*/|//[^\n]*", re.S)
STUB = re.compile(r"STUB|\bunimplemented|not implemented|\bTODO\b|UNIMPLEMENTED", re.I)
WORDS = {"if", "for", "while", "switch", "return", "sizeof", "else", "do", "defined"}
CALL = re.compile(r"\b([A-Za-z_]\w*)\s*\(")
SAYS = re.compile(r"^(?:printf|fprintf|NSLog|CFLog|os_log\w*|puts|getenv|dprintf|os_unfair_lock_\w+|asl_log|LOG\w*|TRACE\w*|TRACE|CFSTR|sizeof|assert|KTrace\w*|dispatch_once)$")


def body(text, at):
    depth, i, n = 0, at, len(text)
    while i < n:
        c = text[i]
        if c in "\"'":
            q = c; i += 1
            while i < n and text[i] != q: i += 2 if text[i] == "\\" else 1
        elif c == "{": depth += 1
        elif c == "}":
            depth -= 1
            if not depth: return text[at + 1:i]
        i += 1
    return text[at + 1:]


def names(args):
    out, depth, piece = [], 0, ""
    for c in args + ",":
        if c == "," and not depth:
            m = re.search(r"\(\s*[\*\^]\s*(\w+)\s*\)", piece) or re.search(r"(\w+)\s*(?:\[[^\]]*\]\s*)*$", piece.strip())
            if m and piece.strip() not in ("void", "..."): out.append(m[1])
            piece = ""; continue
        depth += (c in "([") - (c in ")]"); piece += c
    return out


def judge(args, code):
    raw, code = code, NOISE.sub(" ", code)
    calls = [c for c in CALL.findall(code) if c not in WORDS and not SAYS.match(c)]
    bare = re.sub(r"\(\s*void\s*\)\s*\w+\s*;", " ", code)
    unread = [a for a in args if not re.search(rf"\b{re.escape(a)}\b", bare)]
    message = "[" in code and re.search(r"\[\s*[\w\[]", code)
    if re.search(r"\bSTUB\b|STUB:|verbose\)\s*(?:puts|printf)", raw) and len(calls) < 3: return "stub", "says so"
    back = re.findall(r"\breturn\b\s*([^;]*);", code)
    if not calls and not message and (not args or len(unread) == len(args)): return "constant", "returns " + (back[-1].strip()[:50] if back else "nothing")
    note = " (marked unfinished)" if STUB.search(raw) else ""
    unread = [a for a in unread if not re.match(r"(?i)(reserved|unused|refcon|cookie|context|options|flags|allocator|alloc|_+\w*|in?reserved\w*)$", a)]
    if unread: return "ignores", ", ".join(unread) + note
    return ("ignores", "nothing, but marked unfinished") if note and len(raw) < 600 else ("", "")


def main():
    tree, folder, wanted = Path(sys.argv[1]), Path(sys.argv[2]), set(sys.argv[3:] or DEFAULT)
    apps, home = collections.defaultdict(set), {}
    for p in sorted(folder.rglob("*.json")):
        d = json.loads(p.read_text())
        for kind in ("hard", "weak"):
            for lib, symbols in d.get(kind, {}).items():
                leaf = "libSystem" if "libSystem" in lib else lib.rsplit("/", 1)[-1]
                if leaf not in wanted: continue
                for s in symbols:
                    if re.match(r"_[A-Za-z]\w*$", s) and not s.startswith(("_OBJC_", "_$s", "_k", "__Z", "_NS", "_swift")): apps[s[1:].split("$")[0]].add(p.stem); home[s[1:].split("$")[0]] = leaf
    found = {}
    order = {"": 0, "ignores": 1, "constant": 2, "stub": 3}
    for top in ("src", "../written"):
        for root, dirs, files in os.walk(tree / top):
            dirs[:] = [d for d in dirs if not d.startswith(".") and not SKIP.search(f"/{d}/")]
            for name in files:
                if not name.endswith((".c", ".m", ".mm", ".cpp", ".cc")): continue
                p = Path(root) / name
                try: text = p.read_text(errors="replace")
                except OSError: continue
                text = NOISE.sub(lambda c: re.sub(r"[^\n]", " ", c[0]) if c[0].startswith("/*") else c[0], text)  # what is commented out isn't there
                for m in DEF.finditer(text):
                    if m["name"] not in apps or re.search(r"\bstatic\b|#", m["head"]): continue
                    verdict = judge(names(m["args"]), body(text, m.end() - 1))
                    here = (order[verdict[0]], verdict, f"{p.relative_to(tree) if p.is_relative_to(tree) else p}:{text.count(chr(10), 0, m.start()) + 1}")
                    if m["name"] not in found or here < found[m["name"]]: found[m["name"]] = here
    rows = []
    for name, who in apps.items():
        kind, seen, where = (*found[name][1], found[name][2]) if name in found else ("missing", "", "")
        if kind: rows.append({"kind": kind, "apps": len(who), "framework": home[name], "function": name, "seen": seen, "where": where, "names": sorted(who)})
    rows.sort(key=lambda r: (r["kind"] == "missing", -r["apps"], r["function"]))
    for r in rows: print(r["kind"], r["apps"], r["framework"], r["function"], r["seen"], r["where"], " ".join(r["names"][:6]), sep="\t")
    print(f"{len(apps)} functions asked for, {len(found)} found; " + ", ".join(f"{n} {k}" for k, n in collections.Counter(r["kind"] for r in rows).most_common()), file=sys.stderr)
    if os.environ.get("JSON"): Path(os.environ["JSON"]).write_text(json.dumps(rows, indent=1) + "\n")


if __name__ == "__main__": main()
