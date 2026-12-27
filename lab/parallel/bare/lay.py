"""lay.py: lays what Darling's build would install beside the libraries (pictures, texts, tables, property lists) under WORK/root, as links into the source; nothing that has to be built. Then the folders that a program and its user have."""
import re,sys,os,shutil
WORK=os.environ['WORK']; CFG=WORK+'/cfg'; root=WORK+'/root'; LIST=CFG+'/lay.txt'
def listed():  # from the build description: source, tab, place in the guest; "->TARGET" for a link
    out=[]; missing=0
    for part in ('external/cocotron','external/corefoundation','external/foundation','frameworks','CoreAudio','private-frameworks'):
        for d,_,fs in os.walk(f'{CFG}/src/{part}'):
            if 'cmake_install.cmake' not in fs: continue
            t=open(f'{d}/cmake_install.cmake').read()
            for m in re.finditer(r'file\(INSTALL DESTINATION "([^"]+)" TYPE (\w+)(?: OPTIONAL)?(?: RENAME "([^"]+)")?(?: FILES_MATCHING)? FILES((?:\s+"[^"]+")+)',t):
                dest=m[1].replace('${CMAKE_INSTALL_PREFIX}','')
                if '/libexec/darling' not in dest: continue
                dest=dest.split('/libexec/darling',1)[1]
                for f in re.findall(r'"([^"]+)"',m[4]):
                    to=f'{dest}/{m[3] or os.path.basename(f)}'
                    if os.path.isdir(f) and m[2]=='DIRECTORY':
                        to=dest if f.endswith('/') else to
                        for b,_,ff in os.walk(f): out+=[(f'{b}/{x}',os.path.normpath(f'{to}/{os.path.relpath(b,f)}/{x}')) for x in ff]
                    elif os.path.isfile(f) and os.path.getsize(f)<20e6: out.append((f,to))
                    else: missing+=1
            for m in re.finditer(r'create_symlink\s+"?([^"\s)]+)"?\s+"?\$?\{?[^"\s]*?/libexec/darling([^"\s)]+)',t): out.append(('->'+m[1],m[2]))
    open(LIST,'w').write(''.join(f'{a}\t{b}\n' for a,b in out)); return missing
missing=listed() if os.path.isfile(CFG+'/cmake_install.cmake') else 0; n=0  # a machine that was set up from pack.py's file has the list and no build description
for a,b in (l.rstrip('\n').split('\t') for l in open(LIST)):
    to=root+b; os.makedirs(os.path.dirname(to),exist_ok=True); n+=1
    if os.path.lexists(to):
        if a.startswith('->') or os.path.isdir(to): continue
        os.remove(to)
    os.symlink(a[2:] if a.startswith('->') else a,to)
assert n,LIST+' is empty: programs would find neither the screen nor a picture'
lost=[a for a,b in (l.rstrip('\n').split('\t') for l in open(LIST)) if not a.startswith('->') and not os.path.exists(a)]
print(n,'laid,',missing,'would have to be built'+(f'; {len(lost)} of them lead nowhere, first {lost[0]}' if lost else ''))
for d,ds,_ in os.walk(root):
    if d.endswith('.framework') and 'Versions' in ds:
        v=[x for x in sorted(os.listdir(d+'/Versions')) if x!='Current']; name=os.path.basename(d)[:-10]
        if not v: continue
        if not os.path.lexists(d+'/Versions/Current'): os.symlink(v[-1],d+'/Versions/Current')
        here=os.path.realpath(d+'/Versions/Current')
        if not os.path.lexists(f'{here}/{name}'): open(f'{here}/{name}','w').close()
        for x in os.listdir(here):
            if not os.path.lexists(f'{d}/{x}'): os.symlink(f'Versions/Current/{x}',f'{d}/{x}')
import shutil as _s
for fw,cls,v in (('AppKit','BareDisplay','C'),('CoreGraphics','BareConnection','A')):
    b=os.path.realpath(f'{root}/System/Library/Frameworks/{fw}.framework/Versions/Current')+'/Resources/Backends/Bare.backend/Contents'; _s.rmtree(os.path.dirname(os.path.dirname(b)),ignore_errors=True); os.makedirs(b+'/MacOS',exist_ok=True); open(b+'/MacOS/Bare','w').close()
    open(b+'/Info.plist','w').write(f'<?xml version="1.0"?><plist version="1.0"><dict><key>CFBundleExecutable</key><string>Bare</string><key>CFBundleIdentifier</key><string>bare.backend.{fw}</string><key>CFBundlePackageType</key><string>BNDL</string><key>NSPriority</key><integer>900</integer><key>NSPrincipalClass</key><string>{cls}</string></dict></plist>')
for d in ('Users/bare/work-calls','Users/bare/Library/Preferences','Users/bare/Documents','Users/bare/Desktop','Users/bare/Downloads','private/var/db','Applications','Library/Preferences'): os.makedirs(f'{root}/{d}',exist_ok=True)
open(root+'/Users/bare/work-calls/calls','w').close(); os.chmod(root+'/Users/bare/work-calls/calls',0o755)
open(root+'/Users/bare/Library/Preferences/.GlobalPreferences.plist','w').write('<?xml version="1.0" encoding="UTF-8"?><plist version="1.0"><dict><key>AppleLocale</key><string>en_US</string><key>AppleLanguages</key><array><string>en-US</string></array></dict></plist>')
# The registry of file types, as launchservicesd writes it from CoreTypes' property list on the first start
import plistlib, sqlite3, uuid
db = f"{root}/private/var/db/launchservices.db"; types = f"{root}/System/Library/CoreServices/CoreTypes.bundle/Contents/Info.plist"
if os.path.exists(types):
    if os.path.exists(db): os.remove(db)
    c = sqlite3.connect(db, isolation_level=None); c.executescript(open(os.environ["TREE"] + "/src/frameworks/CoreServices/src/LaunchServices/launchservicesd/schema.sql").read()); info = plistlib.load(open(types, "rb")); c.execute("BEGIN")
    b = c.execute("insert into bundle (path, bundle_id, checksum, package_type, creator, signature) values (?,?,?,?,?,?)", ("/System/Library/CoreServices/CoreTypes.bundle", info["CFBundleIdentifier"], 1, "BNDL", None, None)).lastrowid
    several = lambda v: [] if v is None else [v] if isinstance(v, str) else list(v)
    for t in info.get("UTExportedTypeDeclarations", []) + info.get("UTImportedTypeDeclarations", []):
        n = c.execute("insert into uti (type_identifier, description, bundle) values (?,?,?)", (t["UTTypeIdentifier"], t.get("UTTypeDescription"), b)).lastrowid
        for x in several(t.get("UTTypeConformsTo")): c.execute("insert into uti_conforms (uti, conforms_to) values (?,?)", (n, x))
        for x in several(t.get("UTTypeIconFile")) + several(t.get("UTTypeIconFiles")): c.execute("insert into uti_icon (uti, file) values (?,?)", (n, x))
        for k, v in t.get("UTTypeTagSpecification", {}).items():
            for x in several(v): c.execute("insert into uti_tag (uti, tag, value) values (?,?,?)", (n, k, x))
    c.execute("CREATE TABLE bundle_identifier (sequence INTEGER PRIMARY KEY AUTOINCREMENT, bundle INTEGER NOT NULL UNIQUE REFERENCES bundle(id) ON DELETE CASCADE)"); c.execute("INSERT INTO bundle_identifier(bundle) SELECT id FROM bundle ORDER BY id")
    c.execute("INSERT OR IGNORE INTO globals(key, value) VALUES ('knowledge_uuid', ?)", (uuid.uuid4().bytes,)); c.execute("UPDATE globals SET value = '4' WHERE key = 'version'"); c.execute("COMMIT"); c.close()
