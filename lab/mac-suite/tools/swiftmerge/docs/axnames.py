import json, os, re, glob
H = os.path.expanduser('~/maclab-darling-lab/src/darling-work/src/external/cocotron/AppKit/include/AppKit/')
T = {'attribute': 'NSAccessibilityAttributeName', 'action': 'NSAccessibilityActionName', 'role': 'NSAccessibilityRole', 'subrole': 'NSAccessibilitySubrole',
     'notification': 'NSAccessibilityNotificationName', 'parameterizedattribute': 'NSAccessibilityParameterizedAttributeName', 'notificationuserinfokey': 'NSAccessibilityNotificationUserInfoKey'}
src = ''.join(open(f, errors='replace').read() for f in glob.glob(H + '*.h'))
decl = {}
for m in re.finditer(r'(?:APPKIT_EXPORT|extern)\s+(?:const\s+)?([A-Za-z]+)\s*\*?\s*(?:const\s+)?(NSAccessibility\w+)', src): decl.setdefault(m[2], set()).add(m[1])
notes = open(H + 'AppKit.apinotes').read()
name = dict(re.findall(r'^- Name: (NSAccessibility\w+)\n  SwiftName: (\S+)$', notes, re.M))
for t, o in T.items():
    d = json.load(open(f'appkit/appkit__nsaccessibility-swift.struct__{t}.json'))
    have = {}
    for c, ty in decl.items():
        if o in ty: have[name.get(c, '(' + c + ')')] = c
    want = []
    for s in d['topicSections']:
        for i in s['identifiers']:
            r = d['references'].get(i, {}); fr = ''.join(x['text'] for x in r.get('fragments', []))
            m = re.match(r'static let (\w+):', fr)
            if m: want.append(m[1])
    miss = [w for w in want if w not in have]
    print(t, len(want), 'documented,', len(miss), 'missing:', ' '.join(miss)); print('   declared without name:', ' '.join(k for k in have if k[0] == '('))
