"""relink.py OUTPUT... [--also REGEX]: inside a layer: compiles what differs from the original source (and files that match REGEX, for changed structures) to the objects of the real build, then links each OUTPUT with the build's own commands."""
import json,os,re,subprocess,sys,shlex
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
a=sys.argv[1:]; also=None
if '--also' in a: i=a.index('--also'); also=a[i+1]; del a[i:i+2]
SRC=Path('/srv/fresh/src/darling'); B='/srv/fresh/build'; L=Path(os.environ['LAYER'])/'su/darling'
DB=json.load(open('/out/tools/db.json'))['c']
changed=[str(SRC/p.relative_to(L)) for p in L.rglob('*') if p.is_file() and not p.is_symlink() and '.git' not in p.parts]
todo={f for f in changed if f.endswith(('.m','.mm','.c','.cpp'))}
if also:
    d={str(Path(f).parent) for f in changed if f.endswith('.h')}; top=os.path.commonpath(list(d)) if d else ''
    for f in DB:
        if f.startswith(str(SRC/'src/external/cocotron/AppKit')) and re.search(also,open(f,errors='replace').read()): todo.add(f)
def sh(c,cwd=B): return subprocess.run(c,shell=True,capture_output=True,text=True,errors='replace',cwd=cwd)
extra=[]
def comp(f):
    c=DB.get(f); new=c is None
    if new:
        d=Path(f).parent
        while True:
            like=next((x for x in sorted(DB) if x.startswith(str(d)+'/') and Path(x).suffix==Path(f).suffix),None)
            if like: break
            d=d.parent
        cwd,cmd=DB[like]; cmd=cmd.replace(like,f); o=re.search(r' -o (\S+)',cmd)[1]; no=str(Path(o).parent/(Path(f).name+'.new.o')); cmd=cmd.replace(o,no); extra.append((like,no))
    else: cwd,cmd=c
    r=sh(cmd,cwd); return f,r.returncode,r.stderr[-1500:]
with ThreadPoolExecutor(10) as p: res=list(p.map(comp,sorted(todo)))
bad=[(f,e) for f,c,e in res if c]
for f,e in bad: print('FAILED',f,e)
print(len(res),'files compiled,',len(bad),'failed')
if bad: sys.exit(1)
for out in a:
    cmds=sh(f'ninja -t commands {shlex.quote(out)}').stdout.splitlines(); link=cmds[-1]
    if extra:
        objs=' '.join(o for _,o in extra)
        m=re.search(r'@(\S+\.rsp)',link)
        rsp=sh(f'ninja -t query {shlex.quote(out)}')
        link=re.sub(r'( -o \S+)',r'\1 '+objs,link,count=1)
    for m in re.findall(r'@(\S+?\.rsp)',link):   # ninja removes its response files: write them again from the graph
        q=sh(f'ninja -t query {shlex.quote(out)}').stdout; ins=re.findall(r'^    (?!\|)(\S+\.(?:o|a|dylib))$',q.split('outputs:')[0],flags=re.M); Path(B,m).write_text(' '.join(ins))
    r=sh(link); print(out,'rc',r.returncode,(r.stderr+r.stdout)[-1800:] if r.returncode else os.path.getsize(Path(B)/out))
    if r.returncode: sys.exit(1)
