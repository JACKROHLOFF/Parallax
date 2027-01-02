"""wire.py: in a layer: new SwiftUI files and the ExtensionFoundation file go into Darling's own lists, which name each file"""
from pathlib import Path; import re
W=Path('/srv/fresh/src/darling/src/external/swift/overlays'); p=W/'OpenSwiftUI/openswiftui.cmake'; t=p.read_text(); a='list(APPEND openswiftui_swift_sources "${OPENSWIFTUI_DIR}/darling/SharedStyles.swift")\n'; assert t.count(a)==1
t=re.sub(re.escape(a)+r'(?:list\(APPEND openswiftui_swift_sources "\$\{OPENSWIFTUI_DIR\}/darling/[^"]+"\)\n)*',lambda m:a+''.join(f'list(APPEND openswiftui_swift_sources "${{OPENSWIFTUI_DIR}}/darling/{f.name}")\n' for f in sorted((W/'OpenSwiftUI/darling').glob('*.swift')) if f.name!='SharedStyles.swift'),t); p.write_text(t)
n=t.count('/darling/')-0; q=W/'ExtensionFoundation/extensionfoundation.cmake'; s=q.read_text()
if 'AppExtensionMain.swift' not in s:
    m=re.search(r'^([^\n]*?)([\w$\{\}/.-]*?)(\w+)\.swift("?)[ \t]*$',s,flags=re.M); line=m[0]; s=s[:m.end()]+'\n'+line.replace(m[3]+'.swift','AppExtensionMain.swift')+s[m.end():]; q.write_text(s)
print([l.strip() for l in s.split('\n') if '.swift' in l][:6]); print(len(list((W/'OpenSwiftUI/darling').glob('*.swift'))),'SwiftUI files listed')
