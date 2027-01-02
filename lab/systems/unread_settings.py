"""nibkeys.py: which archived keys of interface files (nib) no code of Darling reads, by class, over the development apps. A key that nobody reads is a setting that the app's author made and that is silently lost."""
import struct,collections,json,os,re,plistlib,sys
from pathlib import Path
def parse(b):
    h=struct.unpack('<10I',b[10:50]); n_obj,o_obj,n_key,o_key,n_val,o_val,n_cls,o_cls=h[2:10]
    def vi(i):
        r=s=0
        while 1:
            c=b[i]; i+=1; r|=(c&127)<<s; s+=7
            if c&128: return r,i
    i=o_obj; O=[]
    for _ in range(n_obj): c,i=vi(i); s,i=vi(i); n,i=vi(i); O.append((c,s,n))
    i=o_key; K=[]
    for _ in range(n_key): l,i=vi(i); K.append(b[i:i+l].decode('utf8','replace')); i+=l
    i=o_cls; C=[]
    for _ in range(n_cls): l,i=vi(i); x,i=vi(i); i+=4*x; C.append(b[i:i+l].decode('utf8','replace').rstrip('\0')); i+=l
    i=o_val; V=[]
    for _ in range(n_val):
        k,i=vi(i); t=b[i]; i+=1; v=None
        if t in(0,1,2,3): w=1<<t; v=int.from_bytes(b[i:i+w],'little'); i+=w
        elif t in(4,5): v=t==5
        elif t==6: i+=4; v=0.5
        elif t==7: i+=8; v=0.5
        elif t==8: l,i=vi(i); v='bytes'; i+=l
        elif t==10: i+=4; v='obj'
        V.append((K[k],v))
    for c,s,n in O: yield C[c],V[s:s+n]
def keyed(b):
    d=plistlib.loads(b)
    if d.get('$archiver')!='NSKeyedArchiver': return
    o=d['$objects']
    for x in o:
        if isinstance(x,dict) and '$class' in x: yield o[x['$class'].data]['$classname'],[(k,'obj' if isinstance(v,plistlib.UID) else v) for k,v in x.items() if k!='$class']
apps=Path('/srv/camp/farmlab/apps'); dev=json.load(open('/srv/camp/split.json'))['dev']; cnt=collections.Counter(); who=collections.defaultdict(set); files=bad=0
for a in dev:
    for p in (apps/a).rglob('*.nib'):
        if p.is_dir(): continue
        b=p.read_bytes(); files+=1
        try:
            for c,kv in (parse(b) if b[:10]==b'NIBArchive' else keyed(b)):
                for k,v in kv:
                    if v in(False,0,None): continue
                    cnt[c,k]+=1; who[c,k].add(a)
        except Exception as e: bad+=1
src='\n'.join(p.read_text(errors='replace') for d in('external/cocotron/AppKit','private-frameworks/UIFoundation','external/foundation','external/cocotron','frameworks/AppKit') if (r:=Path('/srv/camp/src/darling/src')/d).exists() for p in r.rglob('*.m'))
read=set(re.findall(r'@"([A-Za-z][\w. ]+)"',src)); miss=[(len(who[k]),n,*k) for k,n in cnt.items() if k[1] not in read and not k[1].startswith(('UINib','NS.object','$','NS.'))]
print(files,'files',bad,'unreadable;',len(cnt),'settings,',len(miss),'never read')
by=collections.defaultdict(lambda:[0,set(),set()])
for w,n,c,k in miss: by[k][0]+=n; by[k][1]|=who[c,k]; by[k][2].add(c)
for k,(n,w,c) in sorted(by.items(),key=lambda x:-len(x[1][1])): print(len(w),n,k,','.join(sorted(c))[:90])
