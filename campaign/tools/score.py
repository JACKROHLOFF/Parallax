"""score.py DIR [--names]: how many apps stay alive, and how many show a window with something in it. Each: in every round / at least once."""
import json,sys,collections
by=collections.defaultdict(list)
for l in open(sys.argv[1]+'/runs.jsonl'):
    r=json.loads(l); by[r['app']].append(r)
A='goes on or ends by itself without an error'; D='draws something in its windows'
def f(r,k): return bool(r['facts'].get(k))
res={a:dict(alive=[f(r,A) for r in rs],draws=[f(r,A) and f(r,D) for r in rs],trouble=sum(bool(r['trouble']) for r in rs)) for a,rs in by.items()}
for k in('alive','draws'): print(k,'every round',sum(all(v[k]) for v in res.values()),'once',sum(any(v[k]) for v in res.values()),'of',len(res))
print('trouble',sum(v['trouble'] for v in res.values()),'runs',sum(map(len,by.values())))
if '--names' in sys.argv:
    for a,v in sorted(res.items()):
        if not all(v['draws']): print(a,'alive',''.join(str(int(x)) for x in v['alive']),'draws',''.join(str(int(x)) for x in v['draws']),by[a][0]['causes'][:3] if not all(v['alive']) else '')
