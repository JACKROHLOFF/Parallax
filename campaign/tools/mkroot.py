"""mkroot.py NAME BUILD FROM=TO ...: a Darling like the nightly (hard links, no space) with single files exchanged. FROM below BUILD, TO below the installation. --base OTHER starts from another root."""
import sys,os,subprocess,json,shutil
from pathlib import Path
a=sys.argv[1:]; base='/srv/camp/nightly/root/opt/darling'
if '--base' in a: i=a.index('--base'); base='/srv/camp/roots/'+a[i+1]; del a[i:i+2]
name,build=a[:2]; R=Path('/srv/camp/roots')/name
def sh(*c): subprocess.run(['sudo',*map(str,c)],check=True)
R.parent.mkdir(exist_ok=True); sh('rm','-rf',R); sh('cp','-al',base,R); log=[]
for x in a[2:]:
    f,t=x.split('='); f=Path(build)/f; t=R/t; t=Path(os.path.realpath(t)) if t.exists() else t
    assert str(t).startswith(str(R)),t
    mode=oct(t.stat().st_mode&0o7777)[2:] if t.exists() else '755'
    sh('rm','-f',t); sh('mkdir','-p',t.parent); sh('cp',f,t); sh('chmod',mode,t); log.append([str(f),str(t.relative_to(R))])
print(name,len(log),'files exchanged')
