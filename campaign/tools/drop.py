"""drop.py NAME...: in a layer: takes repairs out again: every file they touch goes back to the original, then the others that touch it are applied again in order"""
import sys,json,subprocess; sys.path.insert(0,'/out/tools'); from answer import *
from pathlib import Path
import shutil
S=Path('/srv/fresh/src/darling'); ORIG=Path('/out/orig'); a=json.load(open('/out/applied-i3.json')); gone=set(sys.argv[1:]); files=lambda n:{f for f,_ in parse(open(f'/out/ans/{n}.md').read()) if not f.endswith(('CMakeLists.txt','.cmake'))}
touch=set().union(*(files(n) for n in gone)); again=[]
grow=True
while grow:   # others that share a file
    grow=False
    for n in a['done']:
        if n not in gone and n not in again and files(n)&touch: again.append(n); touch|=files(n); grow=True
again=[n for n in a['done'] if n in again]
for f in touch:
    o=ORIG/f; p=S/f
    if o.exists(): shutil.copyfile(o,p)
    else: p.unlink(missing_ok=True)
for n in again: apply(parse(open(f'/out/ans/{n}.md').read()),S)
# files that nobody brings any more leave the lists
for m in {d for f in touch for d in Path(S/f).parents if (d/'CMakeLists.txt').exists() and d!=S and len(d.relative_to(S).parts)>2}:
    for c in [m/'CMakeLists.txt',*m.glob('*.cmake')]:
        t=c.read_text(errors='replace'); u='\n'.join(l for l in t.split('\n') if not any(l.strip().strip('"').endswith('/'+Path(f).name) or l.strip().strip('"')==Path(f).name for f in touch if not (S/f).exists()))
        if u!=t: c.write_text(u); print('list changed',c.relative_to(S))
a['done']=[n for n in a['done'] if n not in gone]; a['removed']=a.get('removed',[])+sorted(gone); json.dump(a,open('/out/applied-i3.json','w')); print('removed',sorted(gone),'applied again',again,len(a['done']),'left')
