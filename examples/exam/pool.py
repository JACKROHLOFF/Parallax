"""Darling's own repairs since 18 December that brought one test and changed one or two sources, as they are in this version."""
import subprocess,json
B='/srv/lab/darling/src/external/'; st=json.load(open(sorted(__import__('glob').glob('/home/*/.cache/parallax/fast/state-*.json'))[-1])); T=st['tests']; out=[]
for r in ('cocotron','foundation','corefoundation'):
    pin=subprocess.run(['git','-C',B+r,'rev-parse','HEAD'],capture_output=True,text=True).stdout.strip(); g=lambda *a:subprocess.run(['git','-C','/srv/lab/history/'+r,*a],capture_output=True,text=True,errors='replace')
    print(r,g('log','-1','--format=%h %cI',pin).stdout.strip()); n=[0]*5
    for b in g('log','--no-merges','--since=2026-12-18','--format=%x01%h%x02%cI%x02%s','--name-status',pin).stdout.split('\x01')[1:]:
        L=b.split('\n'); h,d,s=L[0].split('\x02'); f=[x.split('\t') for x in L[1:] if x]; n[0]+=1
        t=[x for x in f if 'test' in x[1].lower()]; c=[x[1] for x in f if x not in t]
        if len(t)!=1 or t[0][0]!='A' or not t[0][1].endswith(('.m','.c')) or not 0<len(c)<=2 or not all(x.endswith(('.m','.c','.h','.mm')) for x in c): continue
        n[1]+=1; name=f'external/{r}/{t[0][1]}'
        if T.get(name) not in ('ok','ok old'): continue
        n[2]+=1; p=g('show',h,'--format=','--',*c).stdout
        if subprocess.run(['git','-C',B+r,'apply','-R','--check'],input=p,capture_output=True,text=True).returncode: continue
        n[3]+=1; size=sum(l[:1] in '+-' and l[:3] not in('+++','---') for l in p.split('\n')); out.append(dict(repo=r,commit=h,date=d,title=s,test=name,files=c,lines=size))
    print('  commits, one new test, passes in the lab, can be taken back:',n[:4])
json.dump(out,open('/srv/lab/pool.json','w'),indent=1); print(len(out),sorted(x['lines'] for x in out))
