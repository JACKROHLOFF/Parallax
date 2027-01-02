"""compare.py BASE NEW [--totals]: three rounds against three rounds. Worse: something that held in every round before doesn't hold in every round now."""
import json,sys,collections
K={'runs':'goes on or ends by itself without an error','window':'opens a window','draws':'draws something in its windows'}
def load(d):
    by=collections.defaultdict(list)
    for l in open(f'/srv/camp/{d}/runs.jsonl'):
        r=json.loads(l); f={k:bool(r['facts'].get(v)) for k,v in K.items()}; f['draws']=f['draws'] and f['runs']; f['trouble']=bool(r['trouble']); by[r['app']].append(f)
    return by
a,b=load(sys.argv[1]),load(sys.argv[2]); tot='--totals' in sys.argv
for n,d in((sys.argv[1],a),(sys.argv[2],b)):
    print(n,len(d),'apps',sum(map(len,d.values())),'runs; stays running every round',sum(all(r['runs'] for r in v) for v in d.values()),'at least once',sum(any(r['runs'] for r in v) for v in d.values()),'; draws every round',sum(all(r['draws'] for r in v) for v in d.values()),'at least once',sum(any(r['draws'] for r in v) for v in d.values()),'; harness trouble',sum(r['trouble'] for v in d.values() for r in v))
if not tot:
    for app in sorted(a):
        s=[]
        for k in('runs','window','draws'):
            x,y=[sum(r[k] for r in d[app]) for d in(a,b)]; n,m=len(a[app]),len(b[app])
            if x==n and y<m: s.append(f'WORSE {k} {x}/{n}->{y}/{m}')
            elif x<n and y==m: s.append(f'better {k} {x}/{n}->{y}/{m}')
            elif x!=y: s.append(f'changed {k} {x}/{n}->{y}/{m}')
        if s: print(' ',app,'; '.join(s))
