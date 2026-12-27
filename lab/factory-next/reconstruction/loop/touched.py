#!/usr/bin/env python3
"""touched.py PATCH TREE: which methods does a change touch? TREE is the source with the change in it.

{"methods": ["-[Class selector]", ...], "else": ["file:line text", ...]}. "else" is every changed line that belongs to no Objective-C method (a C function, a header, an instance variable, Swift): the counter of
mac-suite/suite/swap.m ("watch") can't see those, so where "else" isn't empty nobody may say that an app has nothing to do with the change.
    touched.py selftest"""
import json, re, sys
from pathlib import Path

HEAD = re.compile(r"^\s?([-+])\s*(?:\([^{;]*?\))?\s*([A-Za-z_]\w*.*)$")


def selector(sign_line):
    """The selector of a method's first lines, joined: '- (void) a: (int) x b: (id) y {' gives a:b:"""
    text = re.sub(r"//[^\n]*|/\*.*?\*/", " ", sign_line, flags=re.S).split("{")[0].strip()
    text = text[1:].strip(); depth, out = 0, []
    for c in text:  # types and what stands in brackets aren't part of the name
        if c == "(": depth += 1; out.append(" ")
        elif c == ")": depth -= 1; out.append(" ")
        elif not depth: out.append(c)
    text = "".join(out).strip()
    if ":" not in text: m = re.match(r"\w+", text); return m[0] if m else None
    return "".join(p + ":" for p in re.findall(r"(\w*)\s*:", text.split(",")[0])) or None


def methods(source):
    """[(first line, last line, name)] of the methods of an Objective-C file; lines count from 1. By the layout: a method begins with - or + at the left and ends with the brace that closes it."""
    lines = source.split("\n"); cls, out, i = None, [], 0
    while i < len(lines):
        l = lines[i]
        if m := re.match(r"\s*@implementation\s+(\w+)", l): cls = m[1]
        elif re.match(r"\s*@end\b", l): cls = None
        elif cls and re.match(r"^\s{0,4}[-+]\s*[(\w]", l):
            j, head = i, l
            while "{" not in head and ";" not in head and j + 1 < len(lines) and j - i < 40: j += 1; head += "\n" + lines[j]
            if "{" in head and (name := selector(head.strip())):
                depth, k, open_ = 0, i, False
                while k < len(lines):
                    code = re.sub(r"@?\"(?:[^\"\\]|\\.)*\"|'(?:[^'\\]|\\.)*'|//.*", "", lines[k])
                    depth += code.count("{") - code.count("}"); open_ = open_ or "{" in code
                    if open_ and depth <= 0: break
                    k += 1
                out.append((i + 1, k + 1, f"{l.strip()[0]}[{cls} {name}]")); i = k
        i += 1
    return out


def touched(patch, tree):
    names, others, file, at = [], [], None, 0; known = {}
    def said(line, text):
        if file and re.search(r"(^|/)tests/", file): return  # no app runs the tests
        if not text.strip() or re.match(r"\s*(//|\*|/\*)", text): return  # blank lines and remarks do nothing
        if file and file.endswith((".m", ".mm")):
            if file not in known:
                try: known[file] = methods(Path(tree, file).read_text(errors="replace"))
                except OSError: known[file] = []
            for a, b, name in known[file]:
                if a <= line <= b:
                    if name not in names: names.append(name)
                    return
        if re.match(r"\s*(@implementation|@end|#pragma)\b", text): return
        others.append(f"{file}:{line} {text.strip()[:100]}")
    for l in patch.split("\n"):
        if l.startswith("+++ "): file = re.sub(r"^b/", "", l[4:].split("\t")[0].strip()); file = None if file == "/dev/null" else file
        elif l.startswith("--- "): continue
        elif m := re.match(r"@@ -\d+(?:,\d+)? \+(\d+)", l): at = int(m[1])
        elif l.startswith("+"): said(at, l[1:]); at += 1
        elif l.startswith("-"): said(at, l[1:])  # what is gone is counted to where it was
        elif l.startswith(" "): at += 1
    return {"methods": names, "else": others}


def selftest():
    import tempfile
    src = '@implementation A (More)\nstatic int help(int x) {\n    return x;\n}\n- (void) go: (id<P, Q>) x with: (void (^)(int a, id b)) y\n{\n    NSLog(@"}");\n    [self b];\n}\n+(id)make { return nil; }\n@end\n@implementation B\n- b {\n    return self;\n}\n@end\n'
    got = [n for _, _, n in methods(src)]; ok = got == ["-[A go:with:]", "+[A make]", "-[B b]"]; print("ok   " if ok else "WRONG", got)
    with tempfile.TemporaryDirectory() as t:
        Path(t, "x.m").write_text(src)
        d = "--- a/x.m\n+++ b/x.m\n@@ -7,2 +7,3 @@\n     NSLog(@\"}\");\n+    [self b];\n }\n"; g = touched(d, t); ok2 = g == {"methods": ["-[A go:with:]"], "else": []}; print("ok   " if ok2 else "WRONG", g)
        d = "--- a/x.m\n+++ b/x.m\n@@ -3,1 +3,1 @@\n-    return 0;\n+    return x;\n"; g = touched(d, t); ok3 = not g["methods"] and len(g["else"]) == 2; print("ok   " if ok3 else "WRONG", g)
        d = "--- a/x.m\n+++ b/x.m\n@@ -14,1 +14,1 @@\n-    return nil;\n+    return self;\n"; g = touched(d, t); ok4 = g["methods"] == ["-[B b]"] and not g["else"]; print("ok   " if ok4 else "WRONG", g)
    return not (ok and ok2 and ok3 and ok4)


if __name__ == "__main__":
    if sys.argv[1:] == ["selftest"]: sys.exit(selftest())
    if len(sys.argv) != 3: sys.exit(__doc__)
    print(json.dumps(touched(Path(sys.argv[1]).read_text(errors="replace"), sys.argv[2]), indent=1))
