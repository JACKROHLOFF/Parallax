"""convert.py [--write] CLASS... - turn the plain getter/setter pairs that Apple documents as properties into @property declarations.
Prints each change; the implementation's types are compared with the new declaration."""
import glob, json, os, re, sys
A = os.path.expanduser('~/maclab-darling-lab/src/darling-work/src/external/cocotron/AppKit/')
write = '--write' in sys.argv
classes = [a for a in sys.argv[1:] if not a.startswith('--')]
# where the header's type is not the documented one
TYPES = {
 ('NSScrollView', 'documentView'): '__kindof NSView *', ('NSClipView', 'documentView'): '__kindof NSView *',
 ('NSText', 'delegate'): 'id<NSTextDelegate>', ('NSTextField', 'delegate'): 'id<NSTextFieldDelegate>',
 ('NSButtonCell', 'keyEquivalentModifierMask'): 'NSEventModifierFlags', ('NSButtonCell', 'highlightsBy'): 'NSCellStyleMask',
 ('NSButtonCell', 'showsStateBy'): 'NSCellStyleMask', ('NSSlider', 'isVertical'): 'BOOL', ('NSSliderCell', 'isVertical'): 'BOOL',
 ('NSLevelIndicator', 'numberOfTickMarks'): 'NSInteger', ('NSLevelIndicator', 'numberOfMajorTickMarks'): 'NSInteger',
 ('NSPopUpButtonCell', 'itemArray'): 'NSArray<NSMenuItem *> *', ('NSPopUpButtonCell', 'itemTitles'): 'NSArray<NSString *> *',
 ('NSCell', 'nextState'): 'NSInteger', ('NSImage', 'delegate'): 'id<NSImageDelegate>',
}
SKIP = {('NSSlider', 'isVertical'), ('NSSliderCell', 'isVertical'), ('NSCell', 'nextState'), ('NSCell', 'objectValue')}
VALUE = re.compile(r'^(BOOL|int|unsigned|unsigned int|float|double|CGFloat|NSInteger|NSUInteger|NS(Size|Rect|Point|Range|RectEdge)|SEL|Class)$')
cap = lambda s: s[0].upper() + s[1:]
squash = lambda t: re.sub(r'\s+', '', re.sub(r'\b(nullable|null_unspecified|nonnull|const|__kindof)\b', '', t))
def impl(name, sel_re):
    out = []
    for m in glob.glob(A + '*.m') + glob.glob(A + '*.mm') + glob.glob(A + '*.subproj/*.m'):
        s = open(m, errors='replace').read()
        for c in re.finditer(r'@implementation ' + name + r'\b\s*(\([^)]*\))?(.*?)\n@end', s, re.S):
            for d in re.finditer(sel_re, c[2], re.M): out.append((os.path.basename(m), c[1] or 'main', d[1]))
            if re.search(r'@(synthesize|dynamic)[^;]*\b' + 'XX' + r'\b', c[2]): pass
    return out
for name in classes:
    f = f'appkit/appkit__{name.lower()}.json'; p = json.load(open(f))
    h = A + f'include/AppKit/{name}.h'; s = open(h).read()
    for sec in p['topicSections']:
        for i in sec['identifiers']:
            r = p['references'].get(i, {}); fr = ''.join(x['text'] for x in r.get('fragments', []))
            g = re.match(r'(class var|static var|var) (\w+): (.*)', fr)
            if not g or r.get('deprecated') or (name, g[2]) in SKIP: continue
            sign = '-' if g[1] == 'var' else '+'; n = g[2]; swift = g[3]
            for block in re.finditer(r'@interface ' + name + r'\b.*?\n@end', s, re.S):
                b = block[0]
                get = re.search(r'^' + re.escape(sign) + r' ?(?:\(((?:[^()]|\([^()]*\))*)\) ?)?' + n + r'((?:\s+[A-Z_]+\([^;]*\))?);\n', b, re.M)
                if not get: continue
                prop = n[2].lower() + n[3:] if re.match(r'is[A-Z]', n) else n
                if re.match(r'is[A-Z]{2}', n): prop = n[2:]
                st = re.search(r'^' + re.escape(sign) + r' ?\(void\) ?set' + cap(prop) + r': ?(?:\(((?:[^()]|\([^()]*\))*)\) ?)?\w+(?:\s+[A-Z_]+\([^;]*\))?;\n', b, re.M)
                old = get[1] or 'id'; t = TYPES.get((name, n)) or re.sub(r'\b(nullable|null_unspecified|nonnull|null_resettable) ', '', old)
                attr = ['class'] if sign == '+' else []
                obj = t.strip().endswith('*') or t.startswith('id')
                if obj:
                    if swift.endswith('?'): attr.append('nullable')
                    elif swift.endswith('!'): attr.append('null_unspecified')
                if prop != n: attr.append('getter=' + n)
                if not st: attr.append('readonly')
                elif obj: attr.append('copy' if re.match(r'NS(String|Array|AttributedString|\w*(Identifier|Name))\b', t) else 'assign' if n in ('delegate', 'target') or t == 'id<NSObject>' else 'retain')
                line = f'@property{"(" + ", ".join(attr) + ")" if attr else ""} {t}{"" if t.endswith("*") else " "}{prop}{get[2]};\n'
                if re.search(r'@property[^;]*\b' + prop + r'\b[^;\w]*;', s):
                    line = ''; print(f'{name}: {n} is a property already, plain declaration dropped')
                    st = st or re.search(r'^' + re.escape(sign) + r' ?\(void\) ?set' + cap(prop) + r':[^;]*;\n', b, re.M)
                nb = b.replace(get[0], line, 1)
                if st: nb = nb.replace(st[0], '', 1)
                gi = impl(name, r'^' + re.escape(sign) + r' ?(?:\(((?:[^()]|\([^()]*\))*)\) ?)?' + n + r'\s*\{')
                si = impl(name, r'^' + re.escape(sign) + r' ?\(void\) ?set' + cap(prop) + r': ?(?:\(((?:[^()]|\([^()]*\))*)\) ?)?\w+\s*\{') if st else []
                notes = []
                if not gi: notes.append('GETTER NOT FOUND')
                for w, c, ty in gi + si:
                    if c != 'main': notes.append(f'in {w} {c}')
                    if squash(ty or 'id') != squash(t): notes.append(f'{w}: {ty}')
                if st and not si: notes.append('SETTER NOT FOUND')
                if line: print(f'{name}: {line.strip()}' + ('      <-- ' + '; '.join(notes) if notes else ''))
                s = s.replace(b, nb, 1); break
    if write: open(h, 'w').write(s)
