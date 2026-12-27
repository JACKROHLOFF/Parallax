#!/usr/bin/env python3
"""why.py N 'NSView -window' ...: arguments, macOS's answer and ours for these methods, most apps first. In env.sh's setting. A helper, not checked further."""
import json,glob,collections,sys
D=[json.load(open(f)) for f in glob.glob(__import__("os").environ["WORK"]+"/player/*.json")]
for want in sys.argv[2:]:
    c=collections.defaultdict(lambda:[0,set()])
    for d in D:
        for n,cl,s,a,b,args in d["wrong"]:
            if f"{cl} {s}"==want: k=(" ".join(args)[:70],a[:60],b[:60]); c[k][0]+=1; c[k][1].add(d["app"])
    print("##",want,sum(v[0] for v in c.values()),len({a for v in c.values() for a in v[1]}))
    for k,v in sorted(c.items(),key=lambda x:-len(x[1][1]))[:int(sys.argv[1])]: print("  ",len(v[1]),v[0],k[0],"| mac",k[1],"| here",k[2],"|",sorted(v[1])[0])
