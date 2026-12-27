"""tcshow.py [PATTERN] - each error of the last type check with its line of source."""
import os, re, sys
lab = os.environ.get('LAB', os.path.expanduser('~/maclab-darling-lab')) + '/'
pat = re.compile(sys.argv[1]) if len(sys.argv) > 1 else None
for line in open(lab + 'scratch/tc.txt', encoding='utf-8'):
    m = re.match(r'(.*?):(\d+): (.*)', line)
    if not m or (pat and not pat.search(line)): continue
    f, n, msg = m[1], int(m[2]), m[3]
    src = ''
    for root in ('scratch/tc/Sources/', 'upstream-watch/with-authors/Sources/'):
        p = lab + root + f
        if os.path.exists(p):
            src = open(p, encoding='utf-8').read().split('\n')[n - 1].strip(); break
    short = f.replace('OpenSwiftUICore/', 'C/').replace('OpenSwiftUI/', 'U/')
    print(f'{short.split("/")[0]}/{short.split("/")[-1]}:{n}: {msg[:130]}\n      {src[:170]}')
