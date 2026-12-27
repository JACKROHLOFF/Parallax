"""get.py FRAMEWORK/PATH... - Apple's public documentation pages (the JSON behind developer.apple.com/documentation), kept in scratch/docs/appkit."""
import json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
here = os.environ.get('LAB', os.path.expanduser('~/maclab-darling-lab')) + '/scratch/docs'
def get(path):
    out = os.path.join(here, 'appkit', path.replace('/', '__') + '.json')
    if not (os.path.exists(out) and os.path.getsize(out) > 200):
        subprocess.run(['curl', '-s', '-g', '-f', '--max-time', '20', '-A', 'docs-reader', '-o', out,
                        'https://developer.apple.com/tutorials/data/documentation/' + path + '.json'])
    return path, out, os.path.exists(out) and os.path.getsize(out) > 200
def decl(page):
    r = {}
    for s in page.get('primaryContentSections', []):
        if s.get('kind') == 'declarations':
            for d in s['declarations']:
                r[d['languages'][0]] = ''.join(t['text'] for t in d['tokens'])
    return r
if __name__ == '__main__':
    with ThreadPoolExecutor(4) as pool:
        for path, out, ok in pool.map(get, sys.argv[1:]):
            print('ok ' if ok else 'NO ', path)
