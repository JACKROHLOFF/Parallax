"""edit.py - exact replacements; stops when a text is not there exactly once."""
import os, sys
ROOT = os.environ.get('LAB', os.path.expanduser('~/maclab-darling-lab')) + '/upstream-watch/with-authors/Sources/'

def rep(path, old, new, count=1):
    p = path if path.startswith('/') else ROOT + path
    s = open(p, encoding='utf-8').read()
    n = s.count(old)
    if n != count:
        sys.exit(f'{path}: found {n} times, not {count}: {old[:90]!r}')
    open(p, 'w', encoding='utf-8').write(s.replace(old, new))

def write(path, text):
    p = path if path.startswith('/') else ROOT + path
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, 'w', encoding='utf-8').write(text)

def drop(path):
    os.remove(ROOT + path)
