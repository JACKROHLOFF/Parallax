"""Names that this Darling has in /usr/lib/swift/libswiftX.dylib while macOS's framework X exports them too: an app built for the newer system looks in the framework"""
import sys,re,os,json,glob
from pathlib import Path
from collections import defaultdict
sys.path.insert(0,os.environ["D"]+"/factory"); os.environ.setdefault("SHARE","/share")
import names as library
where=library.index("arm64")
def exported(t):
    s=t.read_text(); return set(re.findall(r"_\$s\w+",s))
asked=defaultdict(set)
for f in glob.glob("/share/needs/*.json"):
    d=json.load(open(f))
    for k in d:
        if isinstance(d[k],dict):
            for lib,ns in d[k].items():
                if isinstance(ns,(list,dict)):
                    for n in ns: asked[(lib,n)].add(Path(f).stem)
tot=0
for path in sorted(where):
    m=re.match(r"/usr/lib/swift/libswift(\w+)\.dylib$",path)
    if not m: continue
    x=m[1]; fw=f"/System/Library/Frameworks/{x}.framework/Versions/A/{x}"
    t=Path(f"/share/tbd/{x}.tbd")
    cand=[p for p in where if re.match(rf"/System/Library/Frameworks/{x}\.framework/(Versions/\w+/)?{x}$",p)]
    if not cand or not t.exists(): continue
    fw=cand[0]; mac=exported(t)
    here=library.whole(path,where,"arm64") or set(); there=library.whole(fw,where,"arm64") or set()
    lost=(mac&set(here))-set(there)
    apps=set()
    for n in lost:
        for lib in {l for l,_ in ()} : pass
        for (l,nn) in ((fw,n),): apps|=asked.get((l,nn),set())
    if lost: tot+=len(lost); print(x,len(lost),"names; asked by",len(apps),sorted(apps)[:8])
print(tot)
