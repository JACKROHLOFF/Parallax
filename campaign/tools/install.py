"""install.py LAYER ROOT: what the layer built for the accepted repairs, into a copy of the nightly. The loader (mldr) stays the nightly's."""
import json,subprocess,sys,os
l,r=sys.argv[1:3]; m=json.load(open('/srv/camp/out/libs-now.json')); B=f'/srv/camp/out/layers/{l}/bu'; a=[]; miss=[]
for o,i in m.items():
    if os.path.exists(f'{B}/{o}'): a.append(f'{B.lstrip("/")}/{o}=libexec/darling{i}')
    else: miss.append(o)
print('not rebuilt:',miss); subprocess.run(['python3','/srv/camp/mkroot.py',r,'/',*a],check=True)
