"""mstrings.py PATTERN FILE...: the text inside programs that matches PATTERN (there is no `strings` here)."""
import re, sys
from pathlib import Path
want = re.compile(sys.argv[1].encode(), re.I)
for f in sys.argv[2:]:
    seen = dict.fromkeys(s for s in re.findall(rb"[\x20-\x7e]{5,}", Path(f).read_bytes()) if want.search(s))
    for s in seen: print(f"{Path(f).name}: {s.decode()[:300]}")
