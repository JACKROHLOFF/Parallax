"""retry.py WAVE NEWSUFFIX MAX: feedback for every case of a wave whose last answer failed in a way that can be repaired: the measured result, the answer, and the source around names the compiler stumbled over."""
import json,re,sys,subprocess,collections
from pathlib import Path
w=sys.argv[1]; W=Path('/srv/camp/waves')/w; TOP=Path('/srv/camp/src/darling'); last={}
for l in open(W/'verdicts.jsonl'):
    r=json.loads(l); last[r['id']]=r
good={json.loads(l)['id'] for l in open(W/'verdicts.jsonl') if json.loads(l)['outcome'] in('compiles',)}
RETRY={"doesn't compile","names missing","names partly","doesn't fit","hollow","bad format","ruled out","only declared"}
fb=W/'feedback'; fb.mkdir(exist_ok=True); [p.unlink() for p in fb.glob('*')]; n=collections.Counter()
def around(f,l,k=9):
    try: L=(TOP/f).read_text(errors='replace').split('\n')
    except OSError: return ''
    return f'--- {f} lines {max(1,l-k)}-{l+k}\n'+'\n'.join(L[max(0,l-k-1):l+k])
def find(name,near):
    """declarations of a name in Darling, the same library first"""
    r=subprocess.run(['grep','-rnwE','--include=*.h','--include=*.swift','--include=*.m',rf'(struct|class|protocol|enum|func|var|typealias|@interface|@protocol|init|#define)\b.*\b{re.escape(name)}|\b{re.escape(name)};',*near],capture_output=True,text=True,errors='replace',cwd=TOP).stdout.splitlines()
    return [(m[1],int(m[2])) for x in r[:400] if (m:=re.match(r'([^:]+):(\d+):',x))]
for i,r in last.items():
    if i in good or r['outcome'] not in RETRY: continue
    ans=(W/'out'/(r['name']+'.md')).read_text(); d=r.get('detail','')
    t=[f"# Your previous attempt: {r['outcome']}",'The source is as it was before. Write the complete answer again and correct this. What was measured:','',d[:3200],'']
    names=[x for x in dict.fromkeys(re.findall(r"'([A-Za-z_]\w{3,})'",d)) if x not in('self','init','some')][:5]
    files=list(dict.fromkeys(re.findall(r'^(src/\S+?):\d+',d,flags=re.M)))[:3]; near=[]
    for f in files+r.get('files',[]):
        p=str(Path(f).parent); near+=[p] if (TOP/p).is_dir() and p not in near else []
    if any('OpenSwiftUI' in x for x in near): near=['src/external/OpenSwiftUI/Sources','src/external/swift/overlays/OpenSwiftUI/darling']
    got=[]
    for x in names:
        for f,l in find(x,near)[:2] if near else []: got.append(around(f,l))
    if got: t+=['## Where these names are declared in Darling',*got[:6],'']
    t+=['## Your previous answer',ans[:5500]]
    (fb/f'{i}.txt').write_text('\n'.join(t)); n[r['outcome']]+=1
print(dict(n),sum(n.values()),'cases to try again')
