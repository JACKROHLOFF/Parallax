#!/usr/bin/env python3
"""unplugged.py [SOURCES]: what SwiftUI's code reads but nobody ever sets, and what it is told but drops.

Two shared faults had the same form: the receiving side was finished and nothing was plugged into it. The hosting view never handed over its safe area (its method
said "// TODO"), and selected rows never told their content that the background is prominent. This lists every place of that form:
  1. environment values that are read inside the library, but set nowhere in it (an app can still set the public ones: marked "public")
  2. functions whose whole body is a remark or a warning, with the number of places that call them
"""
import os, re, sys
from collections import Counter
from pathlib import Path

lab = os.environ.get('LAB', '/srv/lab')
root = Path(sys.argv[1] if len(sys.argv) > 1 else f'{lab}/worlds/merged/src/src/external/OpenSwiftUI/Sources')
other = re.compile(r'/(UIKit|iOS|visionOS|watchOS|Test|Tests|Stubs)/')
texts = {}
for path in sorted(root.rglob('*.swift')):
    name = str(path.relative_to(root))
    if not other.search('/' + name) and '/UIKit' not in name:
        texts[name] = re.sub(r'^\s*///?.*$', '', path.read_text(errors='replace'), flags=re.M)
raw = {n: (root / n).read_text(errors='replace') for n in texts}
everything = '\n'.join(texts.values())

# 1. the values
values = {}
for name, text in texts.items():
    for m in re.finditer(r'extension\s+(?:\w+\.)?(?:EnvironmentValues|CachedEnvironment)\b[^{]*\{', text):
        depth, i = 1, m.end()
        while depth and i < len(text):
            depth += {'{': 1, '}': -1}.get(text[i], 0)
            i += 1
        for v in re.finditer(r'^(.*)\bvar (\w+)\s*:\s*[^={\n]+\{([^{}]*(?:\{[^{}]*\}[^{}]*)*)\}', text[m.end():i], re.M):
            if 'set' in v[3]:
                values[v[2]] = (name, 'public' if 'public' in v[1] else '')
sets = Counter(re.findall(r'\.(\w+)\s*(?:=(?!=)|\+=|\.\w+\s*=(?!=))', everything))
sets.update(re.findall(r'(?:[eE]nvironment|keyPath:|transform)\(?\s*\\(?:EnvironmentValues)?\.(\w+)', re.sub(r'@Environment\(\\', '@Read(', everything)))
reads = Counter(re.findall(r'@Environment\(\\\.(\w+)', everything))
reads.update(re.findall(r'\b(?:environment|env|values|self)\.(\w+)\b(?!\s*=[^=])', everything))
reads.update(re.findall(r'\\EnvironmentValues\.(\w+)', everything))
print('Environment values that are read here and set nowhere here')
found = []
for value, (name, public) in values.items():
    if reads[value] and not sets[value]:
        found.append((reads[value], value, public, name))
for count, value, public, name in sorted(found, key=lambda f: (f[2], -f[0])):
    print(f'  {count:3} reads  {value:44} {public:7} {name}')

# 2. the functions
print('\nFunctions that drop what they are told, by the calls to them')
empty = []
called, declared = Counter(re.findall(r'\b(\w+)\(', everything)), Counter(re.findall(r'\bfunc (\w+)', everything))
nothing = re.compile(r'\s*(//.*|_openSwiftUI(Unimplemented\w*|EmptyStub)\(.*|return( \.?[\w.]+(\(\))?)?|nil|false|true|\.zero)?\s*$')
for name, text in raw.items():
    lines = text.split('\n')
    for n, line in enumerate(lines):
        m = re.match(r'(\s*)(.*)\bfunc (\w+)', line)
        if not m or line.lstrip().startswith('//'):
            continue
        k = n
        while k < min(n + 14, len(lines)) and not lines[k].rstrip().endswith('{'):
            k += 1
        body = []
        while k + 1 < len(lines) and len(body) < 12 and lines[k + 1] != m[1] + '}':
            body.append(lines[k + 1])
            k += 1
        whole = '\n'.join(body)
        if not body or len(body) >= 12 or not all(nothing.match(b) for b in body) or not re.search(r'TODO|FIXME|Unimplemented|WIP', whole):
            continue
        # The declaration itself looks like a call.
        empty.append((called[m[3]] - declared[m[3]], m[3], 'override' if 'override' in m[2] else '', f'{name}:{n + 1}'))
for calls, function, kind, where in sorted(empty, reverse=True):
    print(f'  {calls:3} calls  {function:44} {kind:8} {where}')
print(f'\n{len(found)} values, {len(empty)} functions')
