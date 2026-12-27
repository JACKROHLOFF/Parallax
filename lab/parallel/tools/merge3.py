"""merge3.py PURE SAVED UP PATCHES OUT: our saved source (PURE + patches = SAVED) moved onto a newer upstream UP, file by file, three ways. Writes into UP."""
import subprocess,sys,json,re,os,shutil
from pathlib import Path
pure,saved,up=map(Path,sys.argv[1:4]); pat=Path(sys.argv[4]); mods=json.loads((pat/'modules.json').read_text()); files=set()
for n,m in mods.items():
    for l in open(pat/n,errors='replace'):
        if l.startswith('diff --git a/'): files.add(os.path.normpath(os.path.join(m,l.split(' b/')[-1].strip())))
same=took=merged=0; clashes=[]
for f in sorted(files):
    a,b,c=pure/f,saved/f,up/f
    if not b.is_file(): continue
    if not c.exists() or (a.exists() and a.read_bytes()==c.read_bytes()):
        c.parent.mkdir(parents=True,exist_ok=True); c.unlink(missing_ok=True); shutil.copy(b,c); took+=1; continue
    if b.read_bytes()==c.read_bytes(): same+=1; continue
    first=str(a) if a.exists() else '/dev/null'
    clash=subprocess.run(['git','merge-file','-p','--diff3',str(b),first,str(c)],capture_output=True)
    if clash.returncode: clashes.append((f,clash.returncode,clash.stdout))
    r=subprocess.run(['git','merge-file','-p','--ours',str(b),first,str(c)],capture_output=True)
    mode=c.stat().st_mode; c.unlink(); c.write_bytes(r.stdout); c.chmod(mode); merged+=1
print(len(files),'files',took,'taken',merged,'merged',same,'the same upstream')
# Where both sides changed the same lines ours stands now, and the file may not fit its neighbours any more: OUT gets each such file with both versions marked.
if len(sys.argv)>5:
    out=Path(sys.argv[5]); shutil.rmtree(out,ignore_errors=True)
    for f,n,text in clashes: (out/f).parent.mkdir(parents=True,exist_ok=True); (out/f).write_bytes(text)
print(len(clashes),'files clashed'+(', both versions marked in '+sys.argv[5] if len(sys.argv)>5 and clashes else ''))
for f,n,_ in clashes: print('  ',n if n<127 else 'many',f)
