import collections, lzma, os, re, sys, pickle
C=os.environ["C"]; W=os.environ["WORK"]+"/calls"; sys.path.insert(0,C)
src=open(C+"/against.py").read(); sp={"re":re}; exec(src[src.index("OUTSIDE = ["):src.index("def lines")],sp)
def clean(s):
    for p,w in sp["OUTSIDE"]: s=p.sub(w,s)
    return s
def load(t): return {n:clean(a) for n,a in (l.split("\t",1) for l in t.splitlines() if "\t" in l)}
mac=load(open("/srv/work/lane/mac.tsv").read()); ours=load(open(sys.argv[1] if len(sys.argv)>1 else W+"/appkit.tsv",errors="replace").read())
cases={p[0]:p[1:] for p in (l.rstrip("\n").split("\t") for l in open(W+"/appkit.cases"))}
MINE=re.compile(r"NS(ObjectC|Outline|P|R|S|T|U|V|W)|UTType")
def parts(a):
    if not a.startswith("void "): return None
    return dict(p.split("=",1) if "=" in p else (p,"") for p in re.split(r"; (?=\w+=)",a[5:]) if p)
single=collections.Counter(); part=collections.Counter(); cl=collections.defaultdict(collections.Counter); whole=collections.Counter(); wc=collections.defaultdict(list)
tot=same=0
for n,c in cases.items():
    if not MINE.match(c[0]): continue
    a,b=mac.get(n),ours.get(n)
    if a is None and b is None: continue
    tot+=1
    if a==b: same+=1; continue
    pa,pb=(parts(a) if a else None),(parts(b) if b else None)
    if pa is not None and pb is not None:
        d=[k for k in {*pa,*pb} if pa.get(k)!=pb.get(k)]
        for k in d:
            key=k+": "+str(pa.get(k))[:60]+" | "+str(pb.get(k))[:60]
            part[key]+=1; cl[key][c[0]]+=1
            if len(d)==1: single[key]+=1
    else:
        key=str(a)[:90]+" | "+str(b)[:90]; whole[key]+=1; wc[key].append(c[0]+" "+c[1]+c[2])
print(tot,same)
T=int(os.environ.get("TOP","60"))
print("--single/part"); 
for k,_ in sorted(part.items(),key=lambda x:(-single[x[0]],-x[1]))[:T]: print(single[k],part[k],k,"  ::",", ".join(f"{x}{y}" for x,y in cl[k].most_common(5)))
print("--whole")
for k,v in whole.most_common(T): print(v,k,"  ::",", ".join(wc[k][:5]))
