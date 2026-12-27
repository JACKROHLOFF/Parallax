import os,json,subprocess,shutil,re
from pathlib import Path
L=Path.home()/"maclab-darling-lab"; R=L/"src/work/desktop-config"; T=Path(os.environ["S"])/"chk"; shutil.rmtree(T,ignore_errors=True); T.mkdir()
src=(L/"mkpatches.py").read_text(); names=set(re.findall(r'^    \("([a-z0-9-]+)", ',src,re.M))
data=json.loads((R/"nixos/darling-upstream.json").read_text()); ps=[p for p in data["patches"] if p["file"][:-6] in names]; print(len(ps),"of",len(data["patches"]))
seen=set()
for p in ps:
    t=(R/"nixos/darling/patches"/p["file"]).read_text()
    for f in re.findall(r"^\+\+\+ b/(.*)$",t,re.M):
        q=Path(p["module"])/f
        if q not in seen:
            seen.add(q); (T/q).parent.mkdir(parents=True,exist_ok=True)
            if (L/"src/darling-patched"/q).exists(): shutil.copy(L/"src/darling-patched"/q,T/q); (T/q).chmod(0o644)
for p in ps:
    r=subprocess.run(["patch","-p1","--no-backup-if-mismatch","-i",str(R/"nixos/darling/patches"/p["file"])],cwd=T/p["module"],capture_output=True,text=True)
    if r.returncode or "fuzz" in r.stdout: print(p["file"],r.stdout[-300:],r.stderr)
bad=[str(q) for q in seen if (T/q).read_bytes()!=(L/"src/darling-work"/q).read_bytes()]; print(len(seen),"files, differing:",bad)
