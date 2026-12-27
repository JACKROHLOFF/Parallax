#!/usr/bin/env python3
"""appleapi.py PATH...: the members of a class as Apple's public documentation lists them, in Objective-C, with the one-line description."""
import json, sys, urllib.request
def get(path):
    with urllib.request.urlopen(f"https://developer.apple.com/tutorials/data/documentation/{path}.json?language=objc", timeout=30) as r: return json.load(r)
def text(parts): return "".join(p.get("text", p.get("code", "")) or "" for p in parts or [])
for path in sys.argv[1:]:
    d = get(path); 
    for v in d.get("variantOverrides", []):
        if any(t.get("interfaceLanguage") == "occ" for t in v.get("traits", [])):
            for p in v["patch"]:
                k = p["path"].strip("/").split("/")
                if len(k) == 1 and p["op"] in ("replace", "add"): d[k[0]] = p["value"]
    refs = d["references"]; print("##", path, text(d.get("abstract")))
    for s in d.get("topicSections", []):
        print("--", s.get("title"))
        for i in s["identifiers"]:
            r = refs.get(i, {}); print("  ", r.get("title"), "|", text(r.get("fragments")), "|", text(r.get("abstract")), "DEPRECATED" if r.get("deprecated") else "")
