"""context.py CASES(json) OUT ID...: one file for each case with all that a model needs: the exact names, who lacks them, and the source around, found by a program and not by a person."""
import json,re,sys,os,math,collections,functools
from pathlib import Path
TOP=Path('/srv/camp/src/darling'); STAGE=Path('/srv/camp/build/src/external/swift/openswiftui-stage/Sources'); LIMIT=int(os.environ.get('LIMIT','62000'))
cases={r['id']:r for r in json.load(open(sys.argv[1]))}; out=Path(sys.argv[2]); out.mkdir(parents=True,exist_ok=True)
SRC=('.m','.mm','.c','.cpp','.h','.swift','.exp','.txt','.cmake','.tbd')
@functools.lru_cache(None)
def dirs():
    d=collections.defaultdict(list)
    for base in ('src/frameworks','src/external/cocotron','src/private-frameworks','src/lib','src/external/swift/overlays','src/CoreAudio','src/external'):
        for p in (TOP/base).iterdir() if (TOP/base).is_dir() else []:
            if p.is_dir(): d[p.name.lower()].append(p)
    for p in (TOP/'src').rglob('CMakeLists.txt'):
        if len(p.relative_to(TOP).parts)>7: continue
        try: t=p.read_text(errors='replace')
        except OSError: continue
        for m in re.finditer(r'add_(?:framework|separated_framework|darling_framework|darling_library)\(\s*([\w.]+)',t): d[m[1].lower()].append(p.parent)
    return d
def places(lib):
    n=lib.lower().removesuffix('.dylib'); n=n.split('.')[0]; names=[n]
    if n.startswith('libswift'): names=[n[8:]]; 
    found=[]
    for x in names:
        for p in dirs().get(x,[]):
            if p not in found: found.append(p)
    if lib.startswith('libswift'): found=[p for p in found if 'swift/overlays' in str(p)] or found
    return found
def words(s): return [w.lower() for w in re.findall(r'[A-Z]?[a-z]+|[A-Z]+(?![a-z])|\d+',s) if len(w)>2]
STOP={'init','swift','ui','where','some','view','string','self','bool','getter','the','for','nsobject','objc','class'}
def files_of(ps):
    got=[]
    for p in ps:
        for f in p.rglob('*'):
            if f.suffix in SRC and f.is_file() and '/tests/' not in str(f) and f.stat().st_size<900_000: got.append(f)
    return list(dict.fromkeys(got))
def blocks(text,suffix):
    """(first line, last line, head) of the top-level pieces"""
    L=text.split('\n'); starts=[i for i,l in enumerate(L) if l and not l[0].isspace() and not l.startswith(('//','*','/*','#','}',')','{','@available','@MainActor','@frozen','@usableFromInline','@propertyWrapper','@resultBuilder','import'))]
    for a,b in zip(starts,starts[1:]+[len(L)]):
        while a>0 and (L[a-1].startswith(('@','//','///')) ): a-=1
        yield a,b,L
MENT=json.load(open('/srv/camp/mentions.json')) if Path('/srv/camp/mentions.json').exists() else {}
def mentions(c):
    """Declarations and uses of the very names elsewhere in Darling, with the lines around"""
    got=[]; seen=set()
    for n in c.get('plain',[]):
        if len(n)<7 or n[0].islower() and c['lib'] in('SwiftUI','SwiftUICore'): continue
        hs=[h for h in MENT.get(n,[]) if '/tests/' not in h[0]]
        if len(hs)>60: continue
        for f,l in sorted(hs,key=lambda h:('SDKs/' in h[0],not h[0].endswith('.h'),h[0]))[:4]:
            k=(f.split('/')[-1],l//12)
            if k in seen: continue
            seen.add(k)
            try: L=(TOP/f).read_text(errors='replace').split('\n')
            except OSError: continue
            got.append(f'--- {f} lines {max(1,l-7)}-{l+10}\n'+'\n'.join(L[max(0,l-8):l+10]))
    return got[:16]
import struct
@functools.lru_cache(None)
def methnames(app):
    sys.path.insert(0,'/srv/lab/Parallax'); from parallax import survey,macho; out=set()
    a=next(Path(f'/srv/camp/farmlab/apps/{app}/app').glob('*.app'),None)
    for f in survey.binaries(a) if a else []:
        d=f.read_bytes()
        for part in (x for x in macho._slices(d) if x[:4]==b'\xcf\xfa\xed\xfe' and x[4:8]==b'\x07\0\0\x01'):
            at=32
            for _ in range(struct.unpack_from('<I',part,16)[0]):
                cmd,size=struct.unpack_from('<II',part,at)
                if cmd==0x19:
                    for i in range(struct.unpack_from('<I',part,at+64)[0]):
                        q=at+72+80*i
                        if part[q:q+16].rstrip(b'\0')==b'__objc_methname':
                            n=struct.unpack_from('<Q',part,q+40)[0]; o=struct.unpack_from('<I',part,q+48)[0]
                            out|={x.decode('ascii','ignore') for x in part[o:o+n].split(b'\0') if x}
                at+=size
    return out
def selectors(c):
    if not any(n.startswith('_OBJC_') for _,n,_ in c['names']): return ''
    w=[x for x in words(c['what']) if x not in STOP]; some=set()
    if len(w)>1: w=w[-2:]
    for a in c['apps']:
        if a.startswith('d:'): some|={m for m in methnames(a[2:]) if all(x in m.lower() for x in w) or ''.join(w) in m.lower()}
    return '## Method names in these applications that may concern it\n'+', '.join(sorted(some)[:70])+'\n\n' if some else ''
def earlier(c):
    "what accepted repairs have added to this library, and how attempts on the members of this family failed"
    acc=json.load(open('/srv/camp/accepted.json')) if Path('/srv/camp/accepted.json').exists() else {}; allc={r['id']:r for r in json.load(open('/srv/camp/cases.json'))}; out=[]; size=0
    w=set(words(c['what']))-STOP|{x.lower() for n in c['names'] for x in re.findall(r'[A-Z][a-z]+',n[2])[:0]}
    for i,n in acc.items():
        if allc[i]['lib']!=c['lib']: continue
        t=(Path('/srv/camp/waves/w1/out')/f'{n}.md').read_text(); rel=len(w&set(words(t)))
        for name,body in re.findall(r'### FILE: (\S+)\n<{5,}[^\n]*\n\s*={5,}\n(.*?)>{5,}',t,flags=re.S):
            b=re.sub(r'/\*.*?\*/','',body,flags=re.S).strip()
            if size+len(b)<(14000 if rel else 4000): out.append(f'--- {name} (new file)\n{b}\n'); size+=len(b)
    s='## Already added to this library by accepted repairs (it is in the source now: build on it, never declare it again)\n'+('\n'.join(out) or '(nothing)')+'\n\n'
    last={}
    for w_ in ('w1',):
        f=Path(f'/srv/camp/waves/{w_}/verdicts.jsonl')
        for l in open(f) if f.exists() else []:
            r=json.loads(l)
            if r['id'] in c.get('members',[]) and r['outcome'] not in('compiles','verifier failed','declined'): last[r['id']]=r
    if last: s+='## How earlier attempts on parts of this failed\n'+'\n'.join(f"- {r['what']}: {r['outcome']}: {r['detail'][:420]}" for r in list(last.values())[:9])+'\n\n'
    return s
def context(c):
    lib=c['lib']; sw=lib in('SwiftUI','SwiftUICore'); ps=[STAGE] if sw else places(lib)
    extra=[]
    if sw: extra=[TOP/'src/external/swift/overlays/OpenSwiftUI/darling']
    fs=files_of(ps+extra); want=collections.Counter()
    for l,n,d in c['names']:
        want.update(set(words(c['what']))-STOP); want.update({w:.35 for w in set(words(re.sub(r'__C|Swift\.\w+|SwiftUI|opaque type descriptor|protocol conformance','',d)))-STOP})
    types=set(re.findall(r'\b(?:\w+\.)*([A-Z]\w+)',' '.join(d for _,_,d in c['names'])))-{'SwiftUI','Swift','String','Bool','Int','Self'}
    texts={}; df=collections.Counter()
    pieces=[]
    for f in fs:
        try: t=f.read_text(errors='replace')
        except OSError: continue
        texts[f]=t
        if f.suffix in('.exp','.tbd','.txt'): continue
        for a,b,L in blocks(t,f.suffix):
            if b-a>260: 
                for k in range(a,b,120): pieces.append((f,k,min(b,k+120),L))
            else: pieces.append((f,a,b,L))
    sets=[]
    for f,a,b,L in pieces:
        head=' '.join(L[a:min(b,a+12)]); body='\n'.join(L[a:b]); w=set(words(head)); sets.append((w,set(re.findall(r'\b[A-Z]\w+',body)) & types, head,body)); df.update(w)
    N=len(pieces) or 1; scored=[]
    for (f,a,b,L),(w,ty,head,body) in zip(pieces,sets):
        s=sum(v*math.log(1+N/(1+df[x])) for x,v in want.items() if x in w)
        s+=sum(5 for x in types if re.search(rf'\b(struct|class|enum|protocol|extension|interface|implementation|typealias)\s+(\w+\.)?{x}\b',head))+1.2*len(ty)
        if s>0: scored.append((s/(1+math.log(1+(b-a)/40)),f,a,b,L))
    scored.sort(key=lambda x:-x[0]); txt=[]; size=0; used=set()
    def show(f): return str(f.relative_to(TOP)) if f.is_relative_to(TOP) else 'src/external/OpenSwiftUI/Sources/'+str(f.relative_to(STAGE)) if f.is_relative_to(STAGE) else str(f)
    best=collections.Counter()
    for s,f,a,b,L in scored[:60]: best[f]+=s
    for f,_ in best.most_common(6):
        if f.suffix in('.m','.mm','.c','.cpp','.swift','.h') and len(texts[f])<15000 and size+len(texts[f])<LIMIT*.62:
            used.add((f,0,10**9)); txt.append(f'--- {show(f)} (the whole file)\n{texts[f].rstrip()}\n'); size+=len(texts[f])
    for s,f,a,b,L in scored:
        if size>LIMIT or len(txt)>45: break
        if any(f==g and a<y and b>x for g,x,y in used): continue
        used.add((f,a,b)); p='\n'.join(L[a:b]).rstrip(); txt.append(f'--- {show(f)} lines {a+1}-{b}\n{p}\n'); size+=len(p)
    builds=[]
    if not sw:
        for p in ps[:4]:
            m=p/'CMakeLists.txt'
            if m.exists(): builds.append(f'--- {show(m)}\n'+m.read_text(errors='replace')[:7000])
        listing='\n'.join(sorted(show(f) for f in fs if f.suffix!='.h' or any(w in f.name.lower() for w in words(c['what']) if w not in STOP))[:130])
    else: listing='(about 1,500 Swift files of the module SwiftUI; the nearest pieces are below)'
    apps=len(c['apps'])
    def said(n,d):
        if n!=d: return f'- `{n}`\n  {d}'
        m=re.match(r'_OBJC_(META)?CLASS_\$_(\w+)',n)
        if m: return '' if m[1] else f'- the Objective-C class `{m[2]}`'
        return f'- `{n[1:]}`  (a C name as you write it in source; the compiler itself puts the underscore in front)' if n[0]=='_' else f'- {n}'
    names='\n'.join(filter(None,(said(n,d) for l,n,d in c['names'])))
    lp=c['names'][0][0]
    return f"""# Case {c['id']}: {lib} lacks {c['what']}

{apps} of the Mac applications that we have looked at need this and do not start without it. They look for exactly these names in `{lp}`:

{names}

{earlier(c)}{selectors(c)}## Where Darling already declares or uses these names
{chr(10).join(mentions(c)) or '(nowhere)'}

## Files of this library in Darling's source
{listing}

## Build file
{chr(10).join(builds) or '(new Swift files for SwiftUI go in src/external/swift/overlays/OpenSwiftUI/darling/, they are picked up by themselves)'}

## The nearest source, found by a program (pieces, not whole files)
{chr(10).join(txt)}
"""
ids=sys.argv[3:]
if ids==['top']: ids=list(cases)[int(os.environ.get('FROM','0')):int(os.environ['N'])]
if len(ids)>8:
    from concurrent.futures import ProcessPoolExecutor
    def go(i):
        t=context(cases[i]); (out/f'{i}.md').write_text(t); return i,len(t)
    with ProcessPoolExecutor(5) as p:
        for x in p.map(go,ids,chunksize=3): print(*x,flush=True)
    sys.exit()
for i in ids:
    t=context(cases[i]); (out/f'{i}.md').write_text(t); print(i,cases[i]['what'],len(t),t.count('\n--- '))
