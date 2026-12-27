"""UNFINISHED, 25 December: an exploration, without tests. names_and_constants.py TREE OUT.json
1. constants whose text in Darling's source differs from macOS's (compat/asked/constants.macos). 99 differ; 94 of them stand in CFCalendarConstants.c, which isn't built. A macro or an alias elsewhere can be the real definition: look before believing.
2. what recorded apps ask for by name (symbols, fonts, sounds, filters, apps, bundles) and whether macOS gave something: OUT.json, [class, method, name, apps that got it, apps that got nil].
Bug discovery-apple-apps-not-there came from 2. Not followed up: fonts that macOS has and Darling replaces."""
import sys,re,json,collections
from pathlib import Path
sys.path[:0]=[str(Path(__file__).resolve().parent.parent)]
import common,waits,seam
from pathlib import Path
T=Path(sys.argv[1])
# constants
says={}
for l in (common.DEV/"compat/asked/constants.macos").read_text().splitlines():
    p=l.split("\t")
    if len(p)>2 and p[2][:1]=='"': says[p[1]]=(p[2].strip('"'),p[0])
D=re.compile(r'\b(\w+)\s*=\s*(?:\(\s*\w+\s*\*?\)\s*)?(?:CFSTR\s*\(\s*|@)"((?:[^"\\\n]|\\.)*)"\s*\)?\s*;')
def cj(p):
    t=waits.COMMENT.sub(lambda m:m[0] if m[0][0]=='"' else " ",Path(p).read_text(errors="replace"))
    return [(m[1],m[2],p[len(str(T))+1:]) for m in D.finditer(t)]
def rj(j):
    r=seam.Record(j[2]); o=collections.Counter()
    for c in r.calls:
        if c.kind=='m' and c.back and c.values:
            v=[x for x in c.values if x[:1]=='"']
            if len(v)>=1 and re.search(r"(?:Named|WithName|ForName|named|WithIdentifier|ForIdentifier|ForKey|WithType|ofType|SymbolName|UTI|BundleIdentifier|forClass|familyName|withFamily|fontWithName|objectForInfo).*:|^fontWithName",c.name) and (c.who.startswith('+') or 'orkspace' in c.who or 'ontManager' in c.who): 
                o[(c.who.lstrip('+'),c.name,v[0].strip('"')[:70],c.back[0] not in('nil','0','NO'))]+=1
    return o
if __name__=="__main__":
    files=[str(p) for root in (T/"tree/src",T/"written") for p in root.rglob("*") if p.suffix in (".m",".mm",".c",".cpp",".h") and not waits.SKIP.search(str(p)) and p.is_file()]
    src=collections.defaultdict(set)
    for some in common.spread(cj,files):
        for n,v,p in some:
            if n in says: src[n].add((v,p))
    bad=[(n,says[n],sorted(s)) for n,s in src.items() if all(v!=says[n][0] for v,_ in s)]
    split=[(n,says[n],sorted(s)) for n,s in src.items() if any(v!=says[n][0] for v,_ in s) and any(v==says[n][0] for v,_ in s)]
    print("constants with text",len(says),"defined as text here",len(src),"wrong",len(bad),"two answers",len(split))
    for b in bad[:60]: print(str(b)[:260])
    print('--split'); [print(str(b)[:260]) for b in split[:15]]
    jobs=common.seams(); W=collections.defaultdict(lambda:[set(),set()])
    for (_,a,_),o in zip(jobs,common.spread(rj,jobs)):
        for (w,n,v,ok),k in o.items(): W[w,n,v][0 if ok else 1].add(a)
    by=collections.defaultdict(list)
    for (w,n,v),(y,no) in W.items():
        if y: by[w,n].append((len(y),v))
    for k,v in sorted(by.items(),key=lambda x:-sum(a for a,_ in x[1]))[:40]: v.sort(reverse=True); print(k,len(v),v[:14])
    print("=====NONCAL"); [print(b[0],'|',b[1][0],'|',b[2][0]) for b in bad if 'CFCalendarConstants' not in b[2][0][1]]
    json.dump([[w,n,v,sorted(y),sorted(no)] for (w,n,v),(y,no) in W.items()],open(sys.argv[2],'w'))
