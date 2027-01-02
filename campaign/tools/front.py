import json,re,subprocess,shlex
d=json.load(open('/srv/camp/logs/compdb.json')); e=next(e for e in d if e.get('output','').endswith('swift-objects/SwiftUI.x86_64/0.o') and 'iOSSupport' not in e['output'])
cmd=e['command'].split(' && '); cmd=next(c for c in cmd if 'swiftc' in c)
r=subprocess.run(['sudo','podman','exec','camp-build','bash','-c','cd /srv/fresh/build/src/external/swift && '+cmd+' -driver-print-jobs'],capture_output=True,text=True)
jobs=[l for l in r.stdout.splitlines() if '-frontend' in l]; print(len(jobs),r.stderr[:300]); w=shlex.split(jobs[0]); out=[]; i=0
files=0
while i<len(w):
    x=w[i]
    if x=='-primary-file': i+=2; files+=1; continue
    if x.endswith('.swift') and x.startswith('/'): i+=1; files+=1; continue
    if x in('-o','-emit-module-path','-emit-module-doc-path','-emit-module-source-info-path','-emit-dependencies-path','-emit-reference-dependencies-path','-supplementary-output-file-map','-filelist','-primary-filelist','-output-filelist','-serialize-diagnostics-path','-emit-abi-descriptor-path','-num-threads','-index-store-path','-emit-const-values-path'): i+=2; continue
    if x in('-emit-module','-track-system-dependencies'): i+=1; continue
    if x.startswith('@'): i+=1; continue
    out.append(x); i+=1
json.dump(out,open('/srv/camp/out/tools/swiftui-frontend.json','w')); print(files,len(out),' '.join(out)[:300]); print([x for x in w if 'filelist' in x or x.startswith('@')][:5])
