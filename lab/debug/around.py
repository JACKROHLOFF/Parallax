"""F=FILE around.py ADDRESS [BEFORE AFTER]: the Intel code around an address, with the names of the Objective-C methods it calls.

FILE is the Intel half of a Mac program: llvm-lipo PROGRAM -thin x86_64 -output FILE. F=FILE names it."""
import os,re,struct,subprocess,sys,tempfile
def sections(d):
    n=struct.unpack('<I',d[16:20])[0]; at=32; out={}; segs=[]
    for _ in range(n):
        c,s=struct.unpack('<2I',d[at:at+8])
        if c==0x19:
            vm,vs,fo,fs=struct.unpack('<4Q',d[at+24:at+56]); segs.append((vm,vs,fo,fs)); k=struct.unpack('<I',d[at+64:at+68])[0]
            for i in range(k):
                q=at+72+80*i; name=d[q:q+16].split(b'\0')[0].decode(); a,z,o=struct.unpack('<QQI',d[q+32:q+52]); out[name]=(a,z,o)
        at+=s
    return out,segs
F=os.environ['F']; d=open(F,'rb').read(); s,segs=sections(d); a,z,o=s['__objc_methname']; ra,rz,ro=s['__objc_selrefs']
base=min(vm for vm,vs,fo,fs in segs if fs and fo==0)
at=int(sys.argv[1],16); b=int(sys.argv[2]) if len(sys.argv)>2 else 200; e=int(sys.argv[3]) if len(sys.argv)>3 else 200
ta,tz,to=s['__text']; code=tempfile.NamedTemporaryFile(); code.write(d[to+at-b-ta:to+at+e-ta])
code.flush(); t=subprocess.run(["objdump","-D","-b","binary","-m","i386:x86-64",f"--adjust-vma={at-b:#x}",code.name],capture_output=True,text=True).stdout
def nm(m):
    v=int(m[1],16)
    if ra<=v<ra+rz:
        q=struct.unpack('<Q',d[ro+v-ra:ro+v-ra+8])[0]; q=q if a<=q<a+z else base+(q&0xfffffffff)
        if a<=q<a+z: q=q-a+o; return "# @"+d[q:d.index(b'\0',q)].decode()
    return m[0]
for l in t.splitlines()[7:]: print(re.sub(r"# 0x([0-9a-f]+)",nm,l.split('\t',1)[0]+'\t'+l.split('\t')[-1]))
