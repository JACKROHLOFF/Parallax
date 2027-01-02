"""task.py ROOT APP SCRIPT.json OUTDIR: one task in a fresh offline container"""
import subprocess,sys,json,os
from pathlib import Path
root,app,script,out=sys.argv[1:5]; out=Path(out).resolve(); out.mkdir(parents=True,exist_ok=True); os.chmod(out,0o777); box=f'task-{app}-{os.getpid()}'; pfx=Path('/srv/camp/pfx')/box
def sh(*a,**k): return subprocess.run(a,stdin=subprocess.DEVNULL,capture_output=True,text=True,errors='replace',**k)
pfx.mkdir(parents=True); pfx.chmod(0o777); name=next(Path(f'/srv/camp/farmlab/apps/{app}/app').glob('*.app')).name
Path(out,'script.json').write_text(Path(script).read_text()); Path(out,'inside.py').write_text(Path('/srv/camp/task_inside.py').read_text())
sh('sudo','podman','run','-d','--name',box,'--privileged','--network','none','--pids-limit','-1','--memory','7g','-v',f'{root}:/opt/darling:ro,suid','-v','/srv/camp/farmlab/apps:/apps:ro','-v','/srv/lab/Parallax:/parallax:ro','-v',f'{out}:/out','-v',f'{pfx}:/prefix','-v','/srv/camp/libXtst.so.6:/camp/libXtst.so.6:ro','-v','/srv/camp/state.dylib:/camp/state.dylib:ro','localhost/fresh-test','sleep','infinity')
sh('sudo','podman','exec',box,'bash','-c','useradd -m guest; chown guest /prefix')
sh('sudo','podman','exec','-u','guest','-e','DPREFIX=/prefix/p',box,'timeout','-s','KILL','100','/opt/darling/bin/darling','shell','/usr/bin/true')
r=sh('sudo','podman','exec','-u','guest','-e','LIBGL_ALWAYS_SOFTWARE=1',box,'python3','/out/inside.py',f'/apps/{app}/app/{name}','/out/script.json',f'/out/{app}',timeout=400)
print('\n'.join(l for l in (r.stdout+r.stderr).splitlines())[-3000:]); sh('sudo','podman','rm','-f','-t','0',box); sh('sudo','rm','-rf','--one-file-system',str(pfx))
