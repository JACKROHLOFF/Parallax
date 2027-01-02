"""outs.py: for each library of the cases: what the build makes and where the nightly has it -> /srv/camp/libs.json"""
import json,re,subprocess,os
from pathlib import Path
B=Path('/srv/camp/build'); N=Path('/srv/camp/nightly/root/opt/darling/libexec/darling'); cases=json.load(open('/srv/camp/cases.json')); g=open(B/'build.ninja',errors='replace').read(); out={}
outs=re.findall(r'^build ((?:src|tests)/\S+)(?: [^:\n]*)?: \w*(?:SHARED_LIBRARY_LINKER|CXX_SHARED|C_SHARED)\w*',g,flags=re.M); by={}
for m in re.finditer(r'^build (\S+)[^\n]*: (\w*SHARED_LIBRARY_LINKER\w*)[^\n]*\n((?:  [^\n]*\n)*)',g,flags=re.M):
    n=re.search(r'dylib_install_name,(\S+?)[\s"]',m[3]+' ') or re.search(r'-install_name[ ,](\S+)',m[3])
    if n: by.setdefault(n[1],[]).append(m[1])
for c in cases:
    l=c['names'][0][0]
    if l in out: continue
    c2=[x for x in by.get(l,[]) if 'iOSSupport' not in x]; t=N/l.lstrip('/'); out[l]=dict(build=c2,installed=t.exists())
json.dump(out,open('/srv/camp/libs.json','w'),indent=0)
for l,o in out.items(): print(l.split('/')[-1],o)
