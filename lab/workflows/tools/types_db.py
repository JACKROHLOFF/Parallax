#!/usr/bin/env python3
"""types_db.py TREE WORK [GUEST_APP...]: gives bare/ the registry that LaunchServices reads (/private/var/db/launchservices.db): file types by extension and what conforms to what. In Darling launchservicesd fills it at
the first start, from the Info.plist of the libraries and apps; bare has no such service, so every file there was without a type and each document app failed at its first file. The same schema.sql and the same
Info.plist files are read here, in the order of LSBundle.m. GUEST_APP: a bundle's path in the guest (/Applications/TextEdit.app), for the documents it says it opens."""
import plistlib, sqlite3, sys
from pathlib import Path
tree, work = Path(sys.argv[1]), Path(sys.argv[2]); root = work / "root"
db = root / "private/var/db/launchservices.db"; db.parent.mkdir(parents=True, exist_ok=True); db.unlink(missing_ok=True)
q = sqlite3.connect(db); q.executescript((tree / "src/frameworks/CoreServices/src/LaunchServices/launchservicesd/schema.sql").read_text())
if q.in_transaction: q.commit()
many = lambda v: [v] if isinstance(v, str) else [x for x in v or [] if isinstance(x, str)]


def bundle(path, plist):
    p = plistlib.loads(plist.read_bytes())
    b = q.execute("insert into bundle (path, bundle_id, checksum, package_type, creator) values (?,?,0,?,?)", (path, p.get("CFBundleIdentifier", path), p.get("CFBundlePackageType"), p.get("CFBundleSignature"))).lastrowid
    for t in p.get("UTExportedTypeDeclarations", []) + p.get("UTImportedTypeDeclarations", []):
        if not isinstance(t.get("UTTypeIdentifier"), str): continue
        u = q.execute("insert into uti (type_identifier, description, bundle) values (?,?,?)", (t["UTTypeIdentifier"], t.get("UTTypeDescription", t["UTTypeIdentifier"]), b)).lastrowid
        q.executemany("insert into uti_conforms (uti, conforms_to) values (?,?)", [(u, c) for c in many(t.get("UTTypeConformsTo"))])
        q.executemany("insert into uti_icon (uti, file) values (?,?)", [(u, c) for c in many(t.get("UTTypeIconFile")) + many(t.get("UTTypeIconFiles"))])
        q.executemany("insert into uti_tag (uti, tag, value) values (?,?,?)", [(u, k, x) for k, v in t.get("UTTypeTagSpecification", {}).items() for x in many(v)])
    for d in p.get("CFBundleDocumentTypes", []):
        n = q.execute("insert into app_doc (icon, name, role, rank, class, is_package, bundle) values (?,?,?,?,?,?,?)", (d.get("CFBundleTypeIconFile"), d.get("CFBundleTypeName"), d.get("CFBundleTypeRole"), d.get("LSHandlerRank"), d.get("NSDocumentClass"), int(bool(d.get("LSTypeIsPackage"))), b)).lastrowid
        if d.get("LSItemContentTypes"): q.executemany("insert into app_doc_uti (doc, uti) values (?,?)", [(n, x) for x in many(d["LSItemContentTypes"])])
        else: q.executemany("insert into app_doc_extension (doc, extension) values (?,?)", [(n, x) for x in many(d.get("CFBundleTypeExtensions"))])


bundle("/System/Library/CoreServices/CoreTypes.bundle", tree / "src/frameworks/CoreServices/CoreTypes/Info.plist")
for app in sys.argv[3:]: bundle(app, root / app.lstrip("/") / "Contents/Info.plist")
q.commit(); print(f"{q.execute('select count(*) from uti').fetchone()[0]} types, {q.execute('select count(*) from uti_tag').fetchone()[0]} of their extensions and names, {q.execute('select count(*) from app_doc').fetchone()[0]} kinds of documents")
