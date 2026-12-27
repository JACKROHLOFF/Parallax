# lostlinks.py OLD NEW: names that several files of OLD use and that only the file that defines them still has in NEW: what a merge cut off.
import re,sys,collections
from pathlib import Path
def names(root):
    d=collections.defaultdict(set); defs={}
    for f in Path(root).rglob('*.swift'):
        t=re.sub(r'//[^\n]*','',f.read_text(errors='replace')); r=str(f.relative_to(root))
        for n in set(re.findall(r'\b[A-Za-z_]\w{6,}\b',t)): d[n].add(r)
        for m in re.finditer(r'\b(?:struct|class|enum|protocol|func|var|let|case)\s+([A-Za-z_]\w{6,})',t): defs.setdefault(m[1],set()).add(r)
    return d,defs
(o,od),(n,nd)=names(sys.argv[1]),names(sys.argv[2])
out=[]
for name in o:
    if len(o[name])>=2 and len(n.get(name,()))==1 and name in nd and name in od:
        lost=o[name]-n[name]
        # only where the file that used it still exists in the new tree
        still=[f for f in lost if (Path(sys.argv[2])/f).exists()]
        if still: out.append((name,sorted(n[name])[0],still))
for name,where,lost in sorted(out,key=lambda x:x[1]): print(f'{name:42} {where:75} was used by {", ".join(Path(x).name for x in lost)}')
print(len(out))
