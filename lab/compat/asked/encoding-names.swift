// The IANA names of the string encodings, and which names and spellings macOS takes for them.
// Build: swiftc encoding-names.swift
import Foundation
if #available(macOS 26.4, *) {
setvbuf(stdout, nil, _IOLBF, 0)
for r: UInt in 0...31 { if let n = String.Encoding(rawValue: r).ianaName { print(r, n) } }
for e: String.Encoding in [.utf16BigEndian,.utf16LittleEndian,.utf32BigEndian,.utf32LittleEndian] { print(e.rawValue, e.ianaName ?? "nil") }
for c in [0x8000_0503 as UInt,0x8000_0A05,0x8000_0632,0x8000_0A03,0x8000_0940] { print(c, String.Encoding(rawValue: c).ianaName ?? "nil") }
for n in ["utf8","UTF_8","csUTF8","ISO_8859-1","l1","iso8859-1","ascii","ANSI_X3.4-1968","cp1252","sjis","ms_kanji","mac","x-mac-roman","utf-16","utf-16be","utf16","iso-8859-2","latin2","euc-jp","eucjp","big5","gb18030","windows-1251"," utf-8","unicode","ucs-2","ISO-10646-UTF-1","us","CSASCII","UTF-32LE","koi8-r","X-SJIS","iso-ir-100","IBM819","cp819","iso646-us","cp367"] { print(n, String.Encoding(ianaName: n)?.rawValue ?? 0) } }
