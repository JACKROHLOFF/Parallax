"""quiet.py [REGEX]: in a layer: changed headers keep the date of the originals, so that only changed sources are compiled. Files that match REGEX (they depend on a changed structure) are compiled, too."""
import os,re,sys,json
from pathlib import Path
U=Path(os.environ['LAYER'])/'su/darling'; S=Path('/srv/fresh/src/darling'); n=0
for p in U.rglob('*.h'):
    if p.is_file(): os.utime(S/p.relative_to(U),(1,1766700000)); n+=1
k=0
if len(sys.argv)>1:
    for f in json.load(open('/out/tools/db.json'))['c']:
        if f.startswith(str(S/'src/external/cocotron/AppKit')) and re.search(sys.argv[1],open(f,errors='replace').read()): os.utime(f); k+=1
print(n,'headers keep their date;',k,'files touched')
