"""integ.py LAYER FIRST... -- : writes list.txt and targets for all accepted repairs (best order: w1, families, diagnosed)"""
import json,shutil,sys
from pathlib import Path
C=Path('/srv/camp'); bad=set(json.load(open(C/'notaccepted.json'))) if (C/'notaccepted.json').exists() else set(); cs={r['id']:r for r in json.load(open(C/'cases.json'))}; L=json.load(open(C/'libs.json')); names=[]; libs={'/System/Library/Frameworks/AppKit.framework/Versions/C/AppKit'}
def add(wave,acc,cs):
    for i,n in acc.items():
        if i in bad or n in bad: continue
        shutil.copy(C/f'waves/{wave}/out/{n}.md',C/'out/ans'); names.append(n); libs.update(x[0] for x in cs[i]['names'])
add('w1',json.load(open(C/'accepted.json')),cs)
for w in ('f1','f2','f3'):
    p=C/f'accepted-{w}.json'
    if p.exists(): add(w,json.load(open(p)),{r['id']:r for r in json.load(open(C/f'families-{w}.json'))})
m={}
for l in libs:
    o=[x for x in L.get(l,{'build':[]})['build'] if not any(y in x for y in('stub','placeholder','firstpass','LinkStub'))]
    if o: m[o[0]]=l
    else: print('no build output for',l)
if any('SwiftUI' in x for x in m.values()): m['src/external/swift/SwiftUICore.framework/Versions/A/SwiftUICore']='/System/Library/Frameworks/SwiftUICore.framework/Versions/A/SwiftUICore'
json.dump(m,open(C/'out/libs-now.json','w'),indent=0); (C/'out/targets.txt').write_text(' '.join(m)); (C/'out/list.txt').write_text(' '.join(f'/out/ans/{n}.md' for n in names)); print(len(names),'repairs',len(m),'libraries')
