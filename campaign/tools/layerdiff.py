"""layerdiff.py LAYER: the whole change of a layer as one patch against Darling's source, without git (fast)"""
import sys,difflib
from pathlib import Path
U=Path(f'/srv/camp/out/layers/{sys.argv[1]}/su/darling'); O=Path('/srv/camp/src/darling')
for p in sorted(U.rglob('*')):
    r=p.relative_to(U)
    if not p.is_file() or p.is_symlink() or '.git' in r.parts: continue
    try: n=p.read_text().splitlines(True); o=(O/r).read_text().splitlines(True) if (O/r).exists() else []
    except UnicodeDecodeError: continue
    if n==o: continue
    for l in difflib.unified_diff(o,n,f'a/{r}' if o else '/dev/null',f'b/{r}'): sys.stdout.write(l if l.endswith('\n') else l+'\n\\ No newline at end of file\n')
