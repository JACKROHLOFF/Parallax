"""The draw. Order: random, the seed is the name of Darling's version. Of that order the first 8 whose test fails three times without the repair. 14 are taken back at once to compile once; those that aren't drawn are put back."""
import json,random,subprocess,sys
sys.path.insert(0,'/srv/lab/Parallax'); from pathlib import Path; from parallax import fast,mend
D='/srv/lab/darling'; B=D+'/src/external/'; run=lambda *a,**k:subprocess.run(a,capture_output=True,text=True,errors='replace',**k)
seed=run('git','-C',D,'rev-parse','HEAD').stdout.strip(); pool=sorted(json.load(open('/srv/lab/pool.json')),key=lambda x:x['commit']); random.Random(seed).shuffle(pool); print('seed',seed,'of',len(pool))
lab=fast.Lab(fast.WORK if hasattr(fast,'WORK') else Path.home()/'.cache/parallax/fast'); m=mend.Measure(lab); mend.Tree(lab.source); taken=[]
def patch(x): return run('git','-C','/srv/lab/history/'+x['repo'],'show',x['commit'],'--format=','--',*x['files']).stdout
def turn(x,*how): return run('git','-C',B+x['repo'],'apply',*how,input=patch(x)).returncode==0
for x in pool:
    if len(taken)==14: break
    ok=turn(x,'-R'); print('taken back' if ok else 'clashes with one before it',x['commit'],x['title']); taken+=[x] if ok else []
print('broken:',lab.compile(quiet=True)[:5]); names=[x['test'] for x in taken]; rounds=[m.some(names) for _ in range(3)]; drawn=[]
for x in taken:
    e=[r[x['test']][0] for r in rounds]; good=all(i in('fails','ends','no end') for i in e); use=good and len(drawn)<8; drawn+=[x] if use else []; print('DRAWN ' if use else 'not   ',e,x['lines'],x['commit'],x['title'],'|',rounds[0][x['test']][1][:120])
left=[x for x in taken if x not in drawn]
for x in reversed(left): print('put back',turn(x),x['commit'])
Path('/srv/lab/drawn.json').write_text(json.dumps(drawn,indent=1)); print(len(drawn),'drawn')
