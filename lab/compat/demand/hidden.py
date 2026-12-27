"""hidden.py PARTS (a folder in LAB/exp/parts): names that real apps demand (compat/demand/needs-*.tar.xz and parallel/corpus/needs-*.tar.xz, unpacked into LAB/scratch/needs), that no library of this Darling exports,
and of those the ones that a library has but keeps to itself. Writes LAB/scratch/hidden.json with both lists. Sealed apps are left out."""
import json,glob,collections,subprocess,os,sys,re
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
LAB=Path("/srv/lab"); T=LAB/"swift-compiler/usr/bin"; parts=LAB/"exp/parts"/sys.argv[1]/"libexec/darling"; base=Path(os.path.realpath(LAB/"builds/all95-lab/darling"))/"opt/libexec/darling"
files={}
for root in (base,parts):
    for d in ("usr/lib","System/Library/Frameworks","System/Library/PrivateFrameworks","System/iOSSupport/System/Library"):
        for dp,_,fs in os.walk(root/d):
            for f in fs:
                p=Path(dp,f)
                if p.is_symlink() or p.stat().st_size<4096: continue
                with p.open("rb") as h:
                    if h.read(4) in (b"\xca\xfe\xba\xbe",b"\xcf\xfa\xed\xfe"): files[str(p.relative_to(root))]=p
print(len(files),"libraries",file=sys.stderr)
def nm(item):
    r,p=item; ex,lo=set(),set()
    for l in subprocess.run([T/"llvm-nm","-arch","x86_64",p],capture_output=True,text=True,errors="replace").stdout.split("\n"):
        f=l.split()
        if len(f)<2: continue
        k,n=f[-2],f[-1]
        if k in "UI" : continue
        (ex if k.isupper() else lo).add(n)
    return r,ex,lo
want=collections.defaultdict(set); where={}
sealed=set(json.loads(Path("/srv/work/intel/lab/factory-next/reconstruction/loop/unseen.json").read_text())["sealed"])
for f in glob.glob("/srv/lab/scratch/needs/**/*.json",recursive=True):
    a=Path(f).stem
    if a in sealed: continue
    try: d=json.load(open(f))
    except Exception: continue
    if not isinstance(d,dict): continue
    for lib,ns in (d.get("hard") or {}).items():
        for n in ns: want[n].add(a); where.setdefault(n,lib)
exported,hidden=set(),collections.defaultdict(list)
with ThreadPoolExecutor(4) as pool:
    for r,ex,lo in pool.map(nm,files.items()):
        exported|=ex
        for n in lo:
            if n in want: hidden[n].append(r)
gone={n:a for n,a in want.items() if n not in exported}; h={n:a for n,a in gone.items() if n in hidden}
print(len(want),"names demanded,",len(gone),"not exported by any library,",len(h),"of them there but hidden")
json.dump({"gone":{n:sorted(a) for n,a in gone.items()},"where":{n:where[n] for n in gone},"hidden":{n:hidden[n] for n in h}},open("/srv/lab/scratch/hidden.json","w"))
say=dict(zip(h,subprocess.run([T/"swift-demangle","-compact"],input="\n".join(h),capture_output=True,text=True).stdout.split("\n")))
c=collections.Counter()
for n in h: c[hidden[n][0]]+=1
print(c.most_common(20))
for n in sorted(h,key=lambda n:-len(h[n]))[:45]: print(len(h[n]),say[n][:130],"|",hidden[n][0].split("/")[-1],"|",*sorted(h[n])[:3])
