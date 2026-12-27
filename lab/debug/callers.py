"""F=FILE callers.py ADDRESS...: every direct call or jump to a function. FILE is the Intel half of a Mac program: llvm-lipo PROGRAM -thin x86_64 -output FILE. F=FILE names it."""
import numpy as np,sys,struct
f=__import__("os").environ["F"]; raw=open(f,"rb").read(); n=struct.unpack_from("<I",raw,16)[0]; o=32
for _ in range(n):
    c,l=struct.unpack_from("<2I",raw,o)
    if c==0x19:
        for i in range(struct.unpack_from("<I",raw,o+64)[0]):
            q=o+72+i*80
            if raw[q:q+16].rstrip(b"\0")==b"__text": ta,tz,to=struct.unpack_from("<2QI",raw,q+32)
    o+=l
for w in sys.argv[1:]:
    w=int(w,16); hits=[]
    for k in range(4):
        v=np.frombuffer(raw,dtype="<i4",offset=to+k,count=(tz-k)//4).astype(np.int64); pc=ta+k+np.arange(len(v),dtype=np.int64)*4+4
        for x in pc[v+pc==w]:
            b=raw[to+int(x)-5-ta]
            if b in (0xe8,0xe9): hits.append(hex(int(x)-5)+("" if b==0xe8 else "j"))
    print(hex(w),hits)
