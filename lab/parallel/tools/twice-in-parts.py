"""twice.py PARTS [BASE]: Objective-C classes that two system libraries of a laid Darling define (nm of the class symbols, 64 bit)."""
import subprocess,sys,collections,pathlib,concurrent.futures as F
root=pathlib.Path(sys.argv[1]); files=[f for f in root.rglob("*") if f.is_file() and not f.is_symlink() and f.stat().st_size>4096 and f.open("rb").read(4) in (b"\xca\xfe\xba\xbe",b"\xcf\xfa\xed\xfe")]
nm=sys.argv[2]
def names(f):
    o=subprocess.run([nm,"--defined-only","-g","-arch","x86_64",str(f)],capture_output=True,text=True,errors="replace").stdout
    return f,{l.split()[-1][len("_OBJC_CLASS_$_"):] for l in o.splitlines() if "_OBJC_CLASS_$_" in l}
d=collections.defaultdict(list)
with F.ThreadPoolExecutor(2) as p:
    for f,n in p.map(names,files):
        for c in n: d[c].append(str(f.relative_to(root)))
t=[(c,sorted(v)) for c,v in d.items() if len(v)>1]; print(len(files),"libraries,",len(d),"classes,",len(t),"defined more than once")
for k,n in collections.Counter(" + ".join(x.split("/")[-1] for x in v) for c,v in t).most_common(25): print(n,k,[c for c,v in t if " + ".join(x.split("/")[-1] for x in v)==k][:4])
