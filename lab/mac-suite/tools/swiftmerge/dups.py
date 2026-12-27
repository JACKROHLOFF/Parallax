"""dups.py DIR: types and functions that a merge left twice in the sources."""
import os, re, sys
from collections import defaultdict
seen=defaultdict(list)
for d,_,fs in os.walk(sys.argv[1]):
    if "/UIKit" in d: continue
    for f in fs:
        if not f.endswith(".swift"): continue
        s=open(os.path.join(d,f)).read(); ext=""
        for l in s.splitlines():
            m=re.match(r"(?:@\w+ )*(?:nonisolated )?(?:public |package |open |internal )?(?:indirect )?(?:nonisolated )?(?:final )?(?:struct|class|enum|protocol) (\w+)",l)
            if m and "private" not in l: seen["type "+m[1]].append(f)
            m=re.match(r"extension ([\w.]+)([^{]*)",l)
            if m: ext=m[1]+m[2].strip()
            m=re.match(r"    (?:@\w+(?:\([^)]*\))? )*(?:nonisolated )?(?:public|package) (?:nonisolated )?(?:static )?(?:func|var|let) (\w+)(.*)",l)
            if m and ext: seen[ext+"."+m[1]+m[2].split("{")[0].strip()].append(f)
for k,v in sorted(seen.items()):
    if len(v)>1 and len(set(v))>1 and not k.endswith("("): print(k[:150],"|",", ".join(v))
