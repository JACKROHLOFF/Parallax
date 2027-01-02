"""vone.py CASE.json ANSWER.md OUT.json: inside the build container, in a private layer over source and build: applies, compiles, looks for the names."""
import json,sys,os,re,subprocess,time,shlex
from pathlib import Path
sys.path.insert(0,'/out/tools'); from answer import *
case=json.load(open(sys.argv[1])); ans=open(sys.argv[2]).read(); res=dict(id=case['id'],outcome='',detail=''); t0=time.time()
SRC=Path('/srv/fresh/src/darling'); B=Path('/srv/fresh/build'); SW='/nix/store/xc1xblswr5z9ndzsmkcnwyh013a7xfxk-swift-toolchain-6.3.3/usr/bin/'
DB=json.load(open('/out/tools/db.json')) # file -> [cwd command output], x86_64 only
def sh(c,t=600): return subprocess.run(c,shell=isinstance(c,str),capture_output=True,text=True,errors='replace',timeout=t,cwd='/srv/fresh/build')
def errors(t): 
    L=[l for l in t.splitlines() if re.search(r'\berror:|undefined',l)]; return '\n'.join(dict.fromkeys(l.replace('/srv/fresh/src/darling/','')[:420] for l in L))[:3500] or t[-1500:]
def nm(o):
    r=sh([SW+'llvm-nm','--defined-only','--extern-only','-j',str(o)]); return set(r.stdout.split())
def done(o,d=''): res.update(outcome=o,detail=d,seconds=round(time.time()-t0,1)); json.dump(res,open(sys.argv[3],'w')); sys.exit()
try:
    for base in sys.argv[4:]:   # accepted repairs that this one builds on
        apply(parse(open(base).read()),SRC)
    edits=parse(ans); ch=list(dict(apply(edits,SRC)).items())
except Bad as e: done(*e.args)
except OSError as e: done('bad format',str(e)[:200])
res['files']=[n for n,_ in ch]; objs=[]; names=set()
def swiftui(files):
    """one frontend job with our files as the primary ones, the whole module around them"""
    stage=B/'src/external/swift/openswiftui-stage/Sources'; rsp=(B/'src/external/swift/swift-SwiftUI.x86_64-sources.rsp').read_text(); every=[x.strip('"') for x in re.findall(r'"[^"]+"|\S+',rsp)]
    prim=[]; staged=False
    for f in files:
        if f.startswith('src/external/OpenSwiftUI/Sources/'):   # the staged copy is what is compiled
            s=stage/f.removeprefix('src/external/OpenSwiftUI/Sources/')
            if not staged:
                r=sh(['python3',str(SRC/'src/external/swift/overlays/OpenSwiftUI/stage/stage-as-swiftui.py'),str(SRC/'src/external/OpenSwiftUI/Sources'),str(stage)]); staged=True
                if r.returncode: done("doesn't compile",'staging: '+(r.stderr or r.stdout)[-800:])
            prim.append(str(s))
        else: prim.append(str(SRC/f))
    every=[x for x in every if x not in prim]; cmd=json.load(open('/out/tools/swiftui-frontend.json'))
    lst=Path('/tmp/all.rsp'); lst.write_text('\n'.join(shlex.quote(x) for x in every)); out=[]
    args=cmd+[f'@{lst}']
    for i,p in enumerate(prim): args+=['-primary-file',p]
    for i,p in enumerate(prim): args+=['-o',f'/tmp/p{i}.o']; out.append(f'/tmp/p{i}.o')
    return sh(args,900),out
if not any(n.endswith(('.m','.mm','.c','.cpp','.swift')) for n,_ in ch): done('only declared','the answer only declares the names in '+', '.join(res['files'])+'; they also have to be defined in a source file of '+case['lib'])
sf=[n for n,_ in ch if n.endswith('.swift')]; ui=[n for n in sf if 'overlays/OpenSwiftUI/darling/' in n or n.startswith('src/external/OpenSwiftUI/Sources/')]
if ui:
    r,o=swiftui(ui)
    if r.returncode: done("doesn't compile",errors(r.stderr+r.stdout))
    objs+=o
rest=[n for n in sf if n not in ui]
if rest:
    for name in rest:
        m=re.match(r'src/external/swift/overlays/(\w+)/',name) or re.match(r'src/(?:private-)?frameworks/(\w+)/',name)
        mod=m[1] if m else ''; c=DB['swift'].get(mod)
        if not c: done('out of reach',f'no Swift module {mod}')
        break
    cwd,cmd,files=c; cmd=cmd.split(' && ')[0 if not cmd.startswith('cd ') else 1]
    extra=[str(SRC/n) for n in rest if str(SRC/n) not in files and str(SRC/n) not in cmd]
    cmd=re.sub(r' -c(?= )',' -c '+' '.join(map(shlex.quote,extra)),cmd,count=1) if extra else cmd
    cmd=re.sub(r'-output-file-map \S+|-emit-dependencies-path \S+|-emit-abi-descriptor-path \S+|-track-system-dependencies|-emit-dependencies\b|-no-whole-module-optimization|-enable-batch-mode|-j \d+','',cmd)
    cmd=re.sub(r'(-emit-module-path) \S+',r'\1 /tmp/m.swiftmodule',cmd); cmd=re.sub(r' -o \S+','',cmd)+' -o /tmp/mod.o'+('' if '-frontend' in cmd else ' -wmo')
    r=subprocess.run(cmd,shell=True,capture_output=True,text=True,cwd=cwd,timeout=900)
    if r.returncode: done("doesn't compile",errors(r.stderr+r.stdout))
    objs.append('/tmp/mod.o')
cs=[(n,new) for n,new in ch if n.endswith(('.m','.mm','.c','.cpp'))]
for k,(name,new) in enumerate(cs):
    f=str(SRC/name); c=DB['c'].get(f); like=f
    if not c:
        ext=Path(name).suffix; d=Path(f).parent; some=None
        while some is None and d!=SRC and len(d.relative_to(SRC).parts)>=3:
            some=next((x for x in sorted(DB['c']) if x.startswith(str(d)+'/') and x.endswith(ext)),None) or next((x for x in sorted(DB['c']) if x.startswith(str(d)+'/') and x.endswith(('.m','.c'))),None); d=d.parent
        if not some: done('out of reach','no library compiles files of this folder: '+name)
        like=some; c=DB['c'][some]
    cwd,cmd=c; cmd=cmd.replace(like,f); cmd=re.sub(r' -o \S+',f' -o /tmp/c{k}.o',cmd); cmd=re.sub(r' -M[FTQ] \S+| -MD','',cmd).replace('ccache ','',1)
    r=subprocess.run(cmd,shell=True,capture_output=True,text=True,cwd=cwd,timeout=600)
    if r.returncode: done("doesn't compile",errors(r.stderr+r.stdout))
    objs.append(f'/tmp/c{k}.o')
if not objs: done('bad format','no source file that compiles: '+', '.join(res['files']))
for o in objs: names|=nm(o)
want=[n for _,n,_ in case['names'] if n!='(the library)']; gone=[n for n in want if n not in names]
res['right']=len(want)-len(gone); res['asked']=len(want)
if want and gone:
    near=[x for x in names if any(w[:22]==x[:22] for w in gone)][:400]; dem=lambda L: sh([SW+'swift-demangle','-compact',*L]).stdout.strip()
    done('names missing' if len(gone)==len(want) else 'names partly',f'{len(gone)} of {len(want)} names did not come out:\n'+dem(gone[:12])[:2200]+'\nwhat the new code exports instead:\n'+dem(sorted(near,key=len)[:14])[:1800])
# a public header has to stay readable for plain C where it was, and for Objective-C
for n,new in ch:
    m=re.search(r'/include/(\w+)/\w+\.h$',n) or re.search(r'^src/(?:private-)?frameworks/(\w+)/(?:include/\1/)?\w+\.h$',n)
    if not n.endswith('.h') or not m: continue
    fw=m[1]; top=SRC/('framework-include/'+fw+'/'+fw+'.h')
    if not top.exists(): continue
    like=next((x for x in DB['c'] if x.endswith('.c') and os.path.isfile(x) and re.search(r'#\s*(include|import)\s*<'+fw+'/'+fw+r'\.h>',open(x,errors='replace').read())),None)
    if like:
        cwd,cmd=DB['c'][like]; cmd=re.sub(r' -o \S+',' -o /tmp/h.o',cmd); cmd=re.sub(r' -M[FTQ] \S+| -MD','',cmd)
        r=subprocess.run(cmd,shell=True,capture_output=True,text=True,cwd=cwd,timeout=600)
        if r.returncode: done("doesn't compile",'The header is included from plain C files too, and they no longer compile (guard Objective-C with #ifdef __OBJC__):\n'+errors(r.stderr))
    break
# hollow Objective-C classes: a public class that has nothing but init
code='\n'.join((SRC/n).read_text(errors='replace') for n,_ in cs)
for c in re.findall(r'@implementation (\w+)\s*(?:\{.*?\})?(.*?)@end',code,flags=re.S):
    if any(c[0]==w.split('$_')[-1] for w in want) and len(re.findall(r'^[-+] ?\(',c[1],flags=re.M))+len(re.findall(r'@property',code))<2: done('hollow',f'{c[0]} has no more than init')
done('compiles')
