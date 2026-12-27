"""props.py [CLASS...] - what Apple documents as a property and Darling's header declares as a plain method, or not at all."""
import glob, json, os, re, sys
H = os.path.expanduser('~/maclab-darling-lab/src/darling-work/src/external/cocotron/AppKit/include/AppKit/')
want = [c.lower() for c in sys.argv[1:]]
total = {}
for f in sorted(glob.glob('appkit/appkit__ns*.json')):
    p = json.load(open(f)); m = p['metadata']
    if m.get('symbolKind') != 'class': continue
    name = m['title']
    if want and name.lower() not in want: continue
    h = H + name + '.h'
    if not os.path.exists(h): print('no header', name); continue
    s = open(h).read()
    # declarations inside @interface NAME ... @end (and its categories)
    body = '\n'.join(re.findall(r'@interface ' + name + r'\b(.*?)\n@end', s, re.S))
    body = re.sub(r'//.*|/\*.*?\*/', '', body)
    methods = {(k, n): t.strip() for k, t, n in re.findall(r'^\s*([-+])\s*\(((?:[^()]|\([^()]*\))*)\)\s*(\w+)(?:\s+\w+\([^;]*\))?\s*;', body, re.M)}
    methods |= {(k, n): 'id' for k, n in re.findall(r'^\s*([-+])\s*(\w+)\s*;', body, re.M)}
    props = set()
    for a, d in re.findall(r'@property\s*(\([^)]*\))?\s*([^;]*);', body):
        g = re.search(r'getter\s*=\s*(\w+)', a); d = re.sub(r'\s+[A-Z_]+\(.*', '', d)
        n = re.findall(r'(\w+)\s*$', d.strip()); props.add(g[1] if g else n[0] if n else d)
    meth, miss = [], []
    for s2 in p['topicSections']:
        for i in s2['identifiers']:
            r = p['references'].get(i, {}); fr = ''.join(x['text'] for x in r.get('fragments', []))
            g = re.match(r'(class var|static var|var) (\w+)(.*)', fr)
            if not g or r.get('deprecated'): continue
            k = '+' if g[1] != 'var' else '-'; n = g[2]
            if n in props: continue
            if (k, n) in methods: meth.append((k + n, methods[(k, n)], g[3]))
            else: miss.append(k + n)
    total[name] = (len(meth), len(miss))
    if want:
        print('==', name)
        for m1 in meth: print('   method ', m1)
        print('   absent ', ' '.join(miss))
if not want:
    for n, (a, b) in sorted(total.items(), key=lambda x: -x[1][0]): print(f'{n:28} methods {a:3}   not in the header {b:3}')
    print(len(total), 'classes', sum(a for a, _ in total.values()), 'as methods', sum(b for _, b in total.values()), 'absent')
