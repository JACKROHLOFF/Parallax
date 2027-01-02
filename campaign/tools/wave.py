"""wave.py WAVE SUFFIX [ids...]: the worklist for one wave. Notes of earlier attempts (feedback/ID.txt) go along."""
import json,sys,os
from pathlib import Path
w,suf=sys.argv[1:3]; d=Path.home()/'Parallax-Offload'/w; ids=sys.argv[3:] or sorted(p.stem for p in (d/'ctx').glob('*.md'))
n=0
with open(d/f'work-{suf}.jsonl','w') as f:
    for i in ids:
        if (d/'ctx'/f'{i}.md').exists():
            fb=d/'feedback'/f'{i}.txt'; f.write(json.dumps(dict(name=f'{i}.{suf}.md',files=[str(d/'ctx'/f'{i}.md')],note=fb.read_text()[:9000] if fb.exists() else ''))+'\n'); n+=1
print(n,d/f'work-{suf}.jsonl')
