"""mkdb.py: from ninja's list: how each x86_64 C/ObjC file and each Swift module is compiled"""
import json,re,os
d=json.load(open('/srv/camp/logs/compdb.json')); c={}; sw={}
for e in d:
    o,cmd,f=e.get('output',''),e['command'],e['file']
    if f.endswith(('.m','.mm','.c','.cpp','.cc')) and '.o' in o:
        k=f if f.startswith('/') else os.path.normpath(os.path.join(e['directory'],f))
        if k not in c or ('_obj.dir' in o and '_obj.dir' not in c[k][2]): c[k]=[e['directory'],cmd,o]
    elif 'x86_64' in o and 'swiftc' in cmd and 'iOSSupport' not in o:
        m=re.search(r'-module-name (\w+)',cmd)
        if m and m[1]!='SwiftUI':
            files=[]; r=re.search(r'@(\S+-sources\.rsp)',cmd)
            if r and os.path.exists(r[1].replace('/srv/fresh/build','/srv/camp/build')): files=re.findall(r'[^\s"]+\.swift',open(r[1].replace('/srv/fresh/build','/srv/camp/build')).read())
            m2=re.search(r'overlays/(\w+)/',cmd) ; names={m[1]}|({m2[1]} if m2 else set())
            for n in names: sw.setdefault(n,[e['directory'],cmd,files])
json.dump(dict(c={k:v[:2] for k,v in c.items()},swift=sw),open('/srv/camp/out/tools/db.json','w')); print(len(c),'C files',len(sw),'Swift modules',[k for k in sw][:60])
