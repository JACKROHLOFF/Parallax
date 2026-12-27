"""F=FILE xref.py STRING...: the code that uses a piece of text (an error message, say).

FILE is the Intel half of a Mac program: llvm-lipo PROGRAM -thin x86_64 -output FILE. F=FILE names it."""
import numpy as np,os,sys,struct
f=os.environ["F"]; d=np.memmap(f,dtype=np.uint8,mode="r"); b=open(f,"rb").read(40000)
n=struct.unpack_from("<I",b,16)[0]; o=32; secs=[]
for _ in range(n):
    c,l=struct.unpack_from("<2I",b,o)
    if c==0x19:
        k=struct.unpack_from("<I",b,o+64)[0]
        for i in range(k):
            q=o+72+i*80; name=b[q:q+16].rstrip(b"\0").decode(); a,s,off=struct.unpack_from("<2QI",b,q+32); secs.append((name,a,s,off))
    o+=l
text=[s for s in secs if s[0]=="__text"][0]; raw=open(f,"rb").read()
for want in sys.argv[1:]:
    w=want.encode(); at=-1
    while (at:=raw.find(w,at+1))>=0:
        a=[(s[1]+at-s[3]) for s in secs if s[3]<=at<s[3]+s[2] and s[3]]
        if not a: continue
        t=text; hits=[]
        for k in range(4):
            v=np.frombuffer(raw,dtype="<i4",offset=t[3]+k,count=(t[2]-k)//4).astype(np.int64); pc=t[1]+k+np.arange(len(v),dtype=np.int64)*4+4
            hits+=[hex(int(x)-7) for x in pc[v+pc==a[0]]]
        print(repr(want),hex(a[0]),hits)
