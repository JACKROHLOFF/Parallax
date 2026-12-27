"""objcmeta.py OLD NEW [ARCH]: classes whose instance size or instance variables differ between two builds of a library (64-bit)."""
import re, subprocess, sys
def classes(path, arch):
    t = subprocess.run(['tools/bin/llvm-objdump', '--macho', '--arch', arch, '--objc-meta-data', path], capture_output=True, text=True).stdout
    out = {}; size = None; cur = None; inivar = False; want = False
    for l in t.splitlines():
        m = re.match(r'\s+instanceSize (\d+)', l)
        if m: size = int(m[1]); want = True; inivar = False; continue
        m = re.match(r'\s+name 0x[0-9a-f]+ (\S+)', l)
        if m and want:
            want = False
            cur = m[1] if m[1] not in out else None       # the second one is the metaclass
            if cur: out[cur] = [size, []]
        elif m and inivar and cur: out[cur][1].append(m[1])
        elif re.match(r'\s+ivars 0x[0-9a-f]+ \(struct', l): inivar = True
        elif re.match(r'\s+(weakIvarLayout|baseProperties|baseProtocols)\b', l): inivar = False
    return out
arch = sys.argv[3] if len(sys.argv) > 3 else 'arm64'
a, b = classes(sys.argv[1], arch), classes(sys.argv[2], arch)
print(arch, len(a), 'and', len(b), 'classes,', sum(len(v[1]) for v in a.values()), 'and', sum(len(v[1]) for v in b.values()), 'variables')
for n in sorted(set(a) | set(b)):
    if n not in a: print('new class', n, b[n][0])
    elif n not in b: print('class gone', n)
    elif a[n] != b[n]: print(n, a[n][0], '->', b[n][0], 'added', sorted(set(b[n][1]) - set(a[n][1])), 'gone', sorted(set(a[n][1]) - set(b[n][1])))
