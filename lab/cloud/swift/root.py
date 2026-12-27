"""root.py BUILD ROOT: links every built library under its install name below ROOT, so that a linker finds what a library re-exports"""
import sys,os,struct
from pathlib import Path
b,r=(Path(os.path.abspath(a)) for a in sys.argv[1:3]); n=0
def ident(f):
    with open(f,'rb') as h:
        m=h.read(32)
        if len(m)<32: return
        base=0
        if m[:4] in (b'\xca\xfe\xba\xbe',):
            base=struct.unpack('>5I',m[8:28])[2]; h.seek(base); m=h.read(32)
        if m[:4]!=b'\xcf\xfa\xed\xfe': return
        c,s=struct.unpack('<2I',m[16:24]); d=h.read(s); o=0
        for _ in range(c):
            t,z=struct.unpack('<2I',d[o:o+8])
            if t==13: k=struct.unpack('<I',d[o+8:o+12])[0]; return d[o+k:o+z].split(b'\0')[0].decode()
            o+=z
for p,ds,fs in os.walk(b):
    for f in fs:
        q=Path(p)/f
        if "firstpass" in f or q.is_symlink() or not (f.endswith('.dylib') or '.' not in f) or q.stat().st_size<4096: continue
        i=ident(q)
        if i and i.startswith('/'):
            t=Path(str(r)+i); t.parent.mkdir(parents=True,exist_ok=True); t.unlink(missing_ok=True); t.symlink_to(q); n+=1
u=r/'usr/lib'
for a,c in (('libSystem.dylib','libSystem.B.dylib'),('libobjc.dylib','libobjc.A.dylib'),('libc++.dylib','libc++.1.dylib')):
    (u/a).unlink(missing_ok=True); (u/a).symlink_to(c)
for fw in r.glob('System/Library/Frameworks/*.framework/Versions/A'):
    for x in fw.iterdir():
        t=fw.parent.parent/x.name
        if not t.is_symlink(): t.symlink_to('Versions/A/'+x.name)
print(n,'libraries')
