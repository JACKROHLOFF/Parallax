# appledoc.py PATH...: the text of public documentation pages (developer.apple.com/documentation/PATH)
import json, sys, urllib.request, urllib.parse, concurrent.futures as f
def text(c):
    if isinstance(c, list): return ''.join(text(x) for x in c)
    if isinstance(c, dict):
        if c.get('type') == 'text': return c['text']
        if c.get('type') == 'codeVoice': return '`' + c['code'] + '`'
        if c.get('type') == 'reference': return '[' + c['identifier'].split('/')[-1] + ']'
        return ''.join(text(c[k]) for k in ('inlineContent', 'content', 'items', 'rows') if k in c) + ('\n' if c.get('type') in ('paragraph', 'heading') else '')
    return ''
def page(p):
    u = 'https://developer.apple.com/tutorials/data/documentation/' + urllib.parse.quote(p) + '.json'
    try: d = json.load(urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'curl/8'}), timeout=20))
    except Exception as e: return p + ': ' + str(e)
    o = ['== ' + p, text(d.get('abstract', []))]
    for s in d.get('primaryContentSections', []):
        if s['kind'] == 'parameters': o += [q['name'] + ': ' + text(q['content']) for q in s['parameters']]
        elif s['kind'] == 'content': o.append(text(s['content']))
    return '\n'.join(o)
with f.ThreadPoolExecutor(6) as e: print('\n'.join(e.map(page, sys.argv[1:])))
