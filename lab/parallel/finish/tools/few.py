import json,sys,collections,re
r=[json.loads(l) for l in open(sys.argv[1])]; k=int(sys.argv[2]); only=sys.argv[3] if len(sys.argv)>3 else ""; n=collections.Counter(); print(len(r),"wrong")
def parts(s): return re.split(r"; (?=\w+=)", s[5:]) if s.startswith("void ") else [s]
for x in r:
    m=x["class"]+" "+x["method"]; 
    if not re.search(only,m): continue
    n[m]+=1
    if n[m]>k: continue
    a,b=parts(x["macos"] or ""),parts(x["ours"] or ""); 
    print(m,f"#{x['receiver']}",",".join(x["arguments"])[:60],"\n    mac:","; ".join(p for p in a if p not in b)[:330],"\n    our:","; ".join(p for p in b if p not in a)[:330])
