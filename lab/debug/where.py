#!/usr/bin/env python3
"""where.py FILE OFFSET...: which function a place in a Mac library's file belongs to. ARCH=arm64 for the Apple Silicon half (default x86_64)."""
import os,struct,subprocess,sys
ARCH=os.environ.get("ARCH","x86_64"); CPU={"x86_64":0x1000007,"arm64":0x100000c}[ARCH]
p=sys.argv[1]; d=open(p,'rb').read(4096); base=0
if d[:4]==b'\xca\xfe\xba\xbe':
    for i in range(struct.unpack('>I',d[4:8])[0]):
        c,_,o,s,_=struct.unpack('>5I',d[8+20*i:28+20*i])
        if c==CPU: base=o
syms=[]
for l in subprocess.run(['llvm-nm','-arch',ARCH,'-n',p],capture_output=True,text=True).stdout.splitlines():
    q=l.split(None,2)
    if len(q)==3 and q[1] in 'tT': syms.append((int(q[0],16),q[2]))
low=min([s[0] for s in syms],default=0)&~0xffffffff # programs start at 4 GB, libraries at 0
for o in sys.argv[2:]:
    want=int(o,16)-base+low; best=[s for s in syms if s[0]<=want][-1:]
    print(p.split('/')[-1],o,best and f"{best[0][1]}+{want-best[0][0]:#x}")
