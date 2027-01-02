"""uicheck.py: in a layer: do all new SwiftUI files compile together?"""
import json,re,shlex,subprocess,sys
from pathlib import Path
SRC=Path('/srv/fresh/src/darling'); B=Path('/srv/fresh/build'); D=SRC/'src/external/swift/overlays/OpenSwiftUI/darling'
rsp=(B/'src/external/swift/swift-SwiftUI.x86_64-sources.rsp').read_text(); every=[x.strip('"') for x in re.findall(r'"[^"]+"|\S+',rsp)]; new=sorted(str(p) for p in D.glob('*.swift'))
every=[x for x in every if x not in new]; Path('/tmp/all.rsp').write_text('\n'.join(map(shlex.quote,every))); cmd=json.load(open('/out/tools/swiftui-frontend.json')); cmd=[('-typecheck' if x=='-c' else x) for x in cmd]+['@/tmp/all.rsp']
for p in new: cmd+=['-primary-file',p]
r=subprocess.run(cmd,capture_output=True,text=True,errors='replace',cwd=B); E=[l.replace('/srv/fresh/src/darling/src/external/swift/overlays/OpenSwiftUI/darling/','').replace('/srv/fresh/build/src/external/swift/openswiftui-stage/','') for l in r.stderr.splitlines() if re.match(r'^\S+:\d+:\d+: (error|note: .*previously)',l)]
print(len(new),'files rc',r.returncode); print('\n'.join(list(dict.fromkeys(e[:230] for e in E))[:30]))
