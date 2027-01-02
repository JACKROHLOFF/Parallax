import struct,sys,collections
def read(p):
    d=open(p,'rb').read(); h=struct.unpack_from('<10I',d,10); _,_,no,oo,nk,ok,nv,ov,nc,oc=h
    def vi(a):
        r=s=0
        while 1:
            b=d[a]; r|=(b&127)<<s; s+=7; a+=1
            if b&128: return r,a
    objs=[];a=oo
    for _ in range(no): c,a=vi(a); v,a=vi(a); n,a=vi(a); objs.append((c,v,n))
    keys=[];a=ok
    for _ in range(nk): n,a=vi(a); keys.append(d[a:a+n].decode()); a+=n
    cls=[];a=oc
    for _ in range(nc):
        n,a=vi(a); x,a=vi(a); a+=4*x; cls.append(d[a:a+n].rstrip(b'\0').decode()); a+=n
    vals=[];a=ov
    for _ in range(nv):
        k,a=vi(a); t=d[a]; a+=1
        if t in(0,):v=d[a];a+=1
        elif t==1:v=struct.unpack_from('<h',d,a)[0];a+=2
        elif t==2:v=struct.unpack_from('<i',d,a)[0];a+=4
        elif t==3:v=struct.unpack_from('<q',d,a)[0];a+=8
        elif t in(4,5,9):v={4:False,5:True,9:None}[t]
        elif t==6:v=struct.unpack_from('<f',d,a)[0];a+=4
        elif t==7:v=struct.unpack_from('<d',d,a)[0];a+=8
        elif t==8:n,a=vi(a);v=d[a:a+n];a+=n
        elif t==10:v=('@',struct.unpack_from('<I',d,a)[0]);a+=4
        vals.append((keys[k],t,v))
    return objs,cls,vals
for p in sys.argv[1:]:
    objs,cls,vals=read(p); name=lambda i:cls[objs[i][0]]
    print(p.split('/')[1],len(objs),'objects',dict(collections.Counter(name(i) for i in range(len(objs)))))
    for i,(c,v,n) in enumerate(objs):
        vs=vals[v:v+n]
        if 'Array' in cls[c] or 'Set' in cls[c]:
            for k,t,x in vs:
                if t==9: print('  nil in',cls[c],i,'users',[(name(j),vals[q][0]) for j,(cc,vv,nn) in enumerate(objs) for q in range(vv,vv+nn) if vals[q][2]==('@',i)])
    for i in range(len(objs)):
        if name(i) not in('NSMenuItem','NSString','NSMenu','NSLocalizableString','NSMutableArray','NSArray','NSNibControlConnector'): print('   ',i,name(i),[(k,(name(x[1]) if t==10 else x)) for k,t,x in vals[objs[i][1]:objs[i][1]+objs[i][2]]][:9])
