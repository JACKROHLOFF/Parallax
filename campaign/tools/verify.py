"""verify.py WAVE JOBS [only-regex]: judges every answer in /srv/camp/waves/WAVE/out that has no verdict yet. Verdicts: waves/WAVE/verdicts.jsonl"""
import json,sys,re,subprocess,threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
w=sys.argv[1]; J=int(sys.argv[2]); only=re.compile(sys.argv[3] if len(sys.argv)>3 else '.'); W=Path('/srv/camp/waves')/w; cases={r['id']:r for r in json.load(open('/srv/camp/cases.json'))}
if Path('/srv/camp/bcases.json').exists(): cases|={r['id']:r for r in json.load(open('/srv/camp/bcases.json'))}
V=W/'verdicts.jsonl'; seen={json.loads(l)['name'] for l in open(V) if json.loads(l)['outcome']!='verifier failed' and 'duplicate input file' not in json.loads(l).get('detail','')} if V.exists() else set(); lock=threading.Lock(); BASE=' '.join(sys.argv[4:])
T=Path('/srv/camp/out/run'); T.mkdir(exist_ok=True)
def one(p):
    n=p.stem; c=cases[n.split('.')[0]]; d=T/f'{w}-{n}'; subprocess.run(['sudo','rm','-rf',str(d)]); [(d/x).mkdir(parents=True) for x in('su','sw','bu','bw')]
    (d/'case.json').write_text(json.dumps(c)); (d/'answer.md').write_text(p.read_text()); q=f'/out/run/{w}-{n}'
    sc=f'mount -t tmpfs tmpfs /tmp && mount -t overlay overlay -o lowerdir=/srv/fresh/src,upperdir={q}/su,workdir={q}/sw /srv/fresh/src && mount -t overlay overlay -o lowerdir=/srv/fresh/build,upperdir={q}/bu,workdir={q}/bw /srv/fresh/build && cd / && python3 /out/tools/vone.py {q}/case.json {q}/answer.md {q}/res.json {BASE}'
    try: r=subprocess.run(['sudo','podman','exec','camp-build','unshare','-m','bash','-c',sc],capture_output=True,text=True,errors='replace',timeout=1200); err=(r.stderr+r.stdout)[-600:]
    except subprocess.TimeoutExpired: err='timeout'
    try: res=json.loads((d/'res.json').read_text())
    except Exception: res=dict(id=c['id'],outcome='verifier failed',detail=err)
    res|=dict(name=n,what=c.get('what'),lib=c.get('lib'),value=c.get('value'))
    subprocess.run(['sudo','rm','-rf',str(d)])
    with lock: open(V,'a').write(json.dumps(res)+'\n')
todo=[p for p in sorted((W/'out').glob('*.md')) if p.stem not in seen and only.search(cases[p.stem.split('.')[0]]['lib']+' '+p.stem)]
with ThreadPoolExecutor(J) as ex: list(ex.map(one,todo))
import collections
rows=[json.loads(l) for l in open(V)] if V.exists() else []; print(len(todo),'judged now;',dict(collections.Counter(r['outcome'] for r in rows)))
