"""frag.py PAGE.json [PATTERN] - the Swift declarations a documentation page lists."""
import json, re, sys
p = json.load(open(sys.argv[1])); pat = re.compile(sys.argv[2]) if len(sys.argv) > 2 else None
seen = set()
for s in p['topicSections']:
    for i in s['identifiers']:
        r = p['references'].get(i, {})
        f = ''.join(x['text'] for x in r.get('fragments', [])) or r.get('title', '')
        if f in seen or (pat and not pat.search(f)): continue
        seen.add(f); print(f)
