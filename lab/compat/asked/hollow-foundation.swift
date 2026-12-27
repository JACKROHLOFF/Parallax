// What Swift's Foundation answers where our own supplement had nothing to say: scanners, a locale's measurement system, collation and variant, weekends, single bytes, and the resource values of files.
// Build: swiftc hollow-foundation.swift
import Foundation
setvbuf(stdout, nil, _IOLBF, 0)
func say(_ a: String, _ b: Any?) { print(a + ":", b.map { "\($0)" } ?? "nil") }
for t in ["24292e", "0x1F", "12", "-5", "zz", " 7f x", "99999999999999999999", "ffffffffffffffffff", "8000000000000000", "+3", ""] {
  let a = Scanner(string: t), b = Scanner(string: t), c = Scanner(string: t)
  say("scan '\(t)' hex", a.scanUInt64(representation: .hexadecimal)); say(" at", a.scanLocation); say(" decimal", b.scanUInt64()); say(" at", b.scanLocation); say(" Decimal", c.scanDecimal()); say(" at", c.scanLocation)
}
for i in ["en_US", "en_GB", "de_DE", "en_LR", "my_MM", "en", "de", "en_CA", "en_US@measure=metric", "de_DE@measure=ussystem", "en_US_POSIX", "de_DE@collation=phonebook", "ca_ES_VALENCIA", "sl_SI_ROZAJ", "", "en-GB-u-ms-ussystem", "zh_Hans_CN@numbers=hanidec", "ar_EG", "hi_IN"] {
  let l = Locale(identifier: i); print("locale '\(i)': system \(l.measurementSystem.identifier) metric \(l.usesMetricSystem) collation \(l.collation.identifier) variant \(l.variant?.identifier ?? "nil") numbers \(l.numberingSystem.identifier) all \(l.availableNumberingSystems.map(\.identifier).sorted()) region \(l.region?.identifier ?? "nil")")
}
print("systems \(Locale.MeasurementSystem.measurementSystems.map(\.identifier)) us \(Locale.MeasurementSystem.us.identifier) uk \(Locale.MeasurementSystem.uk.identifier) metric \(Locale.MeasurementSystem.metric.identifier)")
var cal = Calendar(identifier: .gregorian); cal.locale = Locale(identifier: "en_US"); cal.timeZone = TimeZone(identifier: "UTC")!
for t in [1_790_000_000.0, 1_790_200_000, 1_790_300_000] {
  let d = Date(timeIntervalSince1970: t); let n = cal.nextWeekend(startingAfter: d), p = cal.nextWeekend(startingAfter: d, direction: .backward), w = cal.dateIntervalOfWeekend(containing: d)
  for (k, i) in [("next", n), ("before", p), ("in", w)] { say("weekend \(k) \(t)", i.map { "\($0.start.timeIntervalSince1970) \($0.duration)" }) }
  var s = Date(timeIntervalSince1970: 1), v = 2.0; say(" as before", cal.nextWeekend(startingAfter: d, start: &s, interval: &v)); say(" start", s.timeIntervalSince1970); say(" long", v)
}
let keys: Set<URLResourceKey> = [.fileResourceTypeKey, .addedToDirectoryDateKey, .tagNamesKey, .volumeTypeNameKey, .volumeSubtypeKey, .volumeIsEncryptedKey, .volumeMountFromLocationKey, .mayHaveExtendedAttributesKey, .mayShareFileContentKey, .isSparseKey, .directoryEntryCountKey, .applicationIsScriptableKey, .ubiquitousItemDownloadingErrorKey, .ubiquitousItemUploadingErrorKey, .ubiquitousItemIsSharedKey, .ubiquitousItemContainerDisplayNameKey]
let folder = FileManager.default.temporaryDirectory.appendingPathComponent("hollow-\(getpid())"); try! FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)
let file = folder.appendingPathComponent("a.txt"); try! Data("hello".utf8).write(to: file)
for u in [file, folder, URL(fileURLWithPath: "/dev/null"), URL(fileURLWithPath: "/etc")] {
  let v = try! u.resourceValues(forKeys: keys); let n = u == file ? "file" : u == folder ? "folder" : u.path
  say("\(n) type", v.fileResourceType?.rawValue); say(" added", v.addedToDirectoryDate != nil); say(" tags", v.tagNames); say(" volume", v.volumeTypeName); say(" subtype", v.volumeSubtype); say(" encrypted known", v.volumeIsEncrypted != nil); say(" xattr", v.mayHaveExtendedAttributes); say(" sparse", v.isSparse)
  say(" shares", v.mayShareFileContent); say(" entries", v.directoryEntryCount); say(" scriptable", v.applicationIsScriptable); say(" errors", [v.ubiquitousItemDownloadingError, v.ubiquitousItemUploadingError].map { $0 == nil }); say(" shared", v.ubiquitousItemIsShared); say(" container", v.ubiquitousItemContainerDisplayName)
}
try? FileManager.default.removeItem(at: folder)
say("home", URL.homeDirectory.path == NSHomeDirectory()); say("home of nobody", URL.homeDirectory(forUser: "no such user")); say("home slash", URL.homeDirectory.absoluteString.hasSuffix("/"))
for e: String.Encoding in [.utf8, .ascii, .isoLatin1, .utf16, .utf16LittleEndian, .utf32, .macOSRoman, .windowsCP1252, .shiftJIS, .japaneseEUC, .iso2022JP, .symbol, .nextstep, .nonLossyASCII] { if #available(macOS 26.4, *) { say("name of \(e.rawValue)", e.ianaName) } }
if #available(macOS 26.4, *) { for n in ["utf-8", "UTF-8", "latin1", "iso-8859-1", "us-ascii", "shift_jis", "windows-1252", "macintosh", "nothing"] { say("encoding \(n)", String.Encoding(ianaName: n)?.rawValue) } }
