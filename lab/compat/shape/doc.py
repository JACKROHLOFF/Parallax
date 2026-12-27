#!/usr/bin/env python3
"""doc.py METHOD...: what Apple's documentation says of a method, such as 'NSToolbar allowsUserCustomization' (pages are kept in LAB/docs-cache). The first thing to read before writing one."""
import importlib.util, sys, os, re
sys.argv, want = ["x", "/dev/null", "/dev/null"], sys.argv[1:]
spec = importlib.util.spec_from_file_location("empty", os.path.join(os.path.dirname(os.path.abspath(__file__)), "empty.py")); e = importlib.util.module_from_spec(spec)
src = open(spec.origin).read().replace("\nmain()\n", "\n"); exec(compile(src, spec.origin, "exec"), e.__dict__)
import concurrent.futures as c
known = {}
with c.ThreadPoolExecutor(8) as pool:
    for f in pool.map(e.methods, e.FRAMEWORKS):
        for k, v in f.items(): known.setdefault(k, v)
for w in want:
    w = w.strip("-+[]"); path = next((known[s + "[" + w + "]"] for s in "-+" if s + "[" + w + "]" in known), None)
    if not path: print("##", w, ": not in the index;", ", ".join(k for k in known if w.split()[-1] in k)[:300]); continue
    p = e.get(path.lstrip("/"), "pages/" + re.sub(r"[^\w.-]", "_", path) + ".json")
    print("##", w, "|", e.words(p.get("abstract", [])), "|", " ".join(e.words(s.get("content", [])) for s in p.get("primaryContentSections", []) if s.get("kind") == "content")[:1800], "|", e.words(p.get("deprecationSummary", [])))
