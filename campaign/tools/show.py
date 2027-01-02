import json,sys,collections,re
d=sys.argv[1]; base=collections.defaultdict(list)
for f in('/srv/camp/base-dev/runs.jsonl',):
    for l in open(f): r=json.loads(l); base[r['app']].append(r)
S=lambda r:''.join(str(int(r['facts'].get(k,0))) for k in('goes on or ends by itself without an error','opens a window','draws something in its windows'))
for l in open(d+'/runs.jsonl'):
    r=json.loads(l); b='/'.join(S(x) for x in base[r['app']]); n=S(r); print('**' if n>max((S(x) for x in base[r['app']]),default='') else '--' if n<min((S(x) for x in base[r['app']]),default='') else '  ',r['app'],r['round'],b,'->',n,[c[:150] for c in r['causes'] if 'not implemented' not in c][:3],r['trouble'] or '')
