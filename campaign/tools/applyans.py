"""applyans.py ANSWER...: in a layer: writes the edits of these answers into the source, one after another; new source files go into the library's file list beside their neighbours. What doesn't fit any more beside the others is named and left out."""
import sys,re,json,subprocess; sys.path.insert(0,'/out/tools'); from answer import *
from pathlib import Path
S=Path('/srv/fresh/src/darling'); done=[]; left=[]
def listed(name):
    p=S/name; d=p.parent; ext=p.suffix
    if 'overlays/OpenSwiftUI/darling/' in name: return 'by itself'
    while d!=S and not (d/'CMakeLists.txt').exists(): d=d.parent
    for m in [d/'CMakeLists.txt',*sorted(d.glob('*.cmake'))]:
        t=m.read_text(errors='replace'); sibs=sorted((x for x in p.parent.iterdir() if x.suffix in ({ext} if ext=='.swift' else {'.m','.mm','.c','.cpp'})),key=lambda x:(x.suffix!=ext,x.name==p.name,x.name))
        for s in sibs:
            if s.name==p.name: continue
            for line in re.finditer(r'^([ \t]*)("?)([^\s"()]*'+re.escape(s.name)+r')("?)[ \t]*$',t,flags=re.M):
                new=line[1]+line[2]+line[3][:-len(s.name)]+p.name+line[4]
                m.write_text(t[:line.end()]+'\n'+new+t[line.end():]); return str(m.relative_to(S))
            k=re.search(r'(?<=[\s"(])([^\s"()]*/)?'+re.escape(s.name)+r'(?=[\s")])',t)
            if k: m.write_text(t[:k.end()]+(' ' if t[k.end()]!='"' else '" "')+(k[1] or '')+p.name+t[k.end():]); return str(m.relative_to(S))
        if re.search(r'GLOB[^\n]*\*'+re.escape(ext),t): return 'by GLOB in '+str(m.relative_to(S))
    return None
for a in sys.argv[1:]:
    keep={}
    try:
        ed=parse(open(a).read())
        for n,_ in ed:
            p=S/n; keep[p]=p.read_bytes() if p.exists() else None
        ch=apply(ed,S)
        for name,new in ch:
            if new and name.endswith(('.m','.mm','.c','.cpp','.swift')):
                w=listed(name)
                if not w: raise Bad('not listed',name)
        done.append(Path(a).stem)
    except (Bad,OSError) as e:
        for p,b in keep.items():
            if b is None: p.unlink(missing_ok=True)
            else: p.write_bytes(b)
        left.append([Path(a).stem,str(e)[:200]])
print(len(done),'applied; left out:',left); json.dump(dict(done=done,left=left),open('/out/applied.json','w'))
