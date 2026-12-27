"""nomethod.py ROOT APP...: Objective-C methods an app calls that neither the app nor this Darling has (some are only tried after asking first)"""
import os,struct,subprocess,sys,pickle,re
ROOT=sys.argv[1]
def slices(p):
    d=open(p,'rb').read()
    if d[:4]==b'\xca\xfe\xba\xbe':
        for i in range(struct.unpack('>I',d[4:8])[0]):
            c,_,o,s,_=struct.unpack('>5I',d[8+20*i:28+20*i])
            if c==0x1000007: return d[o:o+s]
        return b''
    return d if d[:4]==b'\xcf\xfa\xed\xfe' and struct.unpack('<I',d[4:8])[0]==0x1000007 else b''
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
def names(d):
    if not d: return set()
    s,_=sections(d)
    if '__objc_methname' not in s: return set()
    a,z,o=s['__objc_methname']; return set(d[o:o+z].split(b'\0'))
def walk(r):
    for a,_,fs in os.walk(r):
        for f in fs:
            p=os.path.join(a,f)
            if os.path.islink(p) or not os.path.isfile(p): continue
            with open(p,'rb') as h: m=h.read(4)
            if m in (b"\xca\xfe\xba\xbe",b"\xcf\xfa\xed\xfe"): yield p
def defined(d,p):
    # method names in the app's own method lists: through the symbol-free metadata, by following selector offsets
    s,segs=sections(d); out=set(); a,z,o=s.get('__objc_methname',(0,0,0))
    def off(v):
        for vm,vs,fo,fs in segs:
            if vm<=v<vm+vs: return v-vm+fo
    def text(v):
        q=off(v)
        return d[q:d.index(b'\0',q)] if q else b''
    base=min(vm for vm,vs,fo,fs in segs if fs and fo==0)
    fix=lambda v: v if a<=v<a+z else ((v&0xffffffffff)|0) if a<=(v&0xffffffffff)<a+z else base+(v&0xfffffffff)
    if '__objc_methlist' in s: # small lists: relative offsets to selector references
        la,lz,lo=s['__objc_methlist']; at=lo
        while at+8<=lo+lz:
            fl,cnt=struct.unpack('<2I',d[at:at+8])
            if not fl&0x80000000: at+=8; continue
            for i in range(cnt):
                e=at+8+12*i; r=struct.unpack('<i',d[e:e+4])[0]; ref=la+(e-lo)+r; q=off(ref)
                if q: out.add(text(fix(struct.unpack('<Q',d[q:q+8])[0])))
            at+=8+12*cnt; at=(at+7)&~7
    if '__objc_const' in s:
        ca,cz,co=s['__objc_const']; w=struct.unpack(f'<{cz//8}Q',d[co:co+cz//8*8])
        for i,v in enumerate(w):
            if v&0xffffffff==24 and 0<v>>32<20000:
                for k in range(v>>32):
                    if i+1+3*k>=len(w): break
                    x=fix(w[i+1+3*k])
                    if not a<=x<a+z: break
                    out.add(text(x))
    return out
cache=os.path.join(os.environ.get('DEVDIR','/tmp'),'nomethod.'+re.sub(r'\W+','_',os.path.realpath(ROOT))[-60:])
if not os.path.exists(cache) or '-r' in os.environ.get('OPT',''):
    have=set()
    for p in walk(ROOT):
        have|=names(slices(p))
    pickle.dump(have,open(cache,'wb'))
have=pickle.load(open(cache,'rb'))
for app in sys.argv[2:]:
    used,own=set(),set()
    for p in walk(app):
        d=slices(p)
        if d: used|=names(d); own|=defined(d,p)
    left=sorted(x.decode(errors='replace') for x in used-have-own if x)
    print("==",os.path.basename(app),len(used),"names,",len(own),"its own,",len(left),"unknown here"); print(" ".join(left))
