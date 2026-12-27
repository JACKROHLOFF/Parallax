// What size Swift's value types have, and where their fields lie. The same program runs on macOS and on Darling.
//
// An app has the size and the fields of every "frozen" type of the system compiled into itself. Where Darling's type is laid out
// differently, the app reads and writes the wrong bytes, without any missing name to warn of it.
//
//   layout find LIBRARY... < names     Darling: which of the names (mangled, one per line) make a type; generic ones get arguments
//   layout LIBRARY... < names          one line per name: name, size, stride, alignment, fields with their offsets, how many bit patterns are unused
//
// A name that begins with "=" is a frozen type: its fields stand in the public interface and are told. Of the others only the size.
// Build: swiftc -swift-version 5 layout.swift. No interface of the libraries is needed: the types are looked up by name.
// How a type describes itself is written down in Swift's open source, docs/ABI/TypeMetadata.rst and include/swift/ABI/Metadata.h.
import Darwin

// Bit patterns that mean no value: with them Optional and if/else pack a type into fewer bytes, in the app's own code too
func unused(_ type: Any.Type) -> UInt32 {
    unsafeBitCast(type, to: UnsafeRawPointer.self).load(fromByteOffset: -8, as: UnsafeRawPointer.self).load(fromByteOffset: 84, as: UInt32.self)
}

func size<T>(_: T.Type) -> String { "\(MemoryLayout<T>.size)\t\(MemoryLayout<T>.stride)\t\(MemoryLayout<T>.alignment)" }

// The address that a relative pointer of 32 bits leads to
func follow(_ at: UnsafeRawPointer) -> UnsafeRawPointer? {
    let far = at.load(as: Int32.self)
    return far == 0 ? nil : at + Int(far)
}

func fields(_ type: Any.Type) -> String {
    let metadata = unsafeBitCast(type, to: UnsafeRawPointer.self)
    guard metadata.load(as: Int.self) == 0x200 else { return "enum" }  // only a struct has fields
    let description = UnsafeRawPointer(bitPattern: metadata.load(fromByteOffset: 8, as: UInt.self) & 0x7fff_ffff_ffff)!
    let count = Int(description.load(fromByteOffset: 20, as: UInt32.self)), first = Int(description.load(fromByteOffset: 24, as: UInt32.self))
    guard count > 0 else { return "empty" }
    guard first != 0, let table = follow(description + 16) else { return "no table" }
    return (0..<count).map { i in
        let offset = metadata.load(fromByteOffset: first * 8 + i * 4, as: UInt32.self)
        let name = follow(table + 16 + i * 12 + 8).map { String(cString: $0.assumingMemoryBound(to: CChar.self)) } ?? "?"
        return "\(name)@\(offset)"
    }.joined(separator: " ")
}

var libraries = Array(CommandLine.arguments.dropFirst())
// in=FILE and out=FILE where the program can't be given a pipe
for (word, mode, stream) in [("in=", "r", stdin), ("out=", "w", stdout)] {
    if let at = libraries.firstIndex(where: { $0.hasPrefix(word) }) { freopen(String(libraries.remove(at: at).dropFirst(word.count)), mode, stream) }
}
setvbuf(stdout, nil, _IOLBF, 0)
let find = libraries.first == "find"
if find { libraries.removeFirst() }
for library in libraries where dlopen(library, RTLD_NOW) == nil {
    fputs("not here: \(library)\n", stderr)
}

// What a generic type is tried with, one after the other: shapes, views, modifiers, numbers, words
let candidates = ["7SwiftUI6CircleV", "7SwiftUI5ColorV", "7SwiftUI4TextV", "7SwiftUI13EmptyModifierV", "Si", "12CoreGraphics7CGFloatV", "SS", "Sb", "SNySiG", "SaySSG", "7SwiftUI11AnyGradientV"]
var many: [[String]] = [[]]
var tries: [String] = []
for _ in 1...3 {
    many = many.flatMap { have in candidates.map { have + [$0] } }
    for arguments in many {
        tries += ["y" + arguments.joined() + "G", "y" + arguments.joined() + "_G"]
        if arguments.count == 2 { tries.append("y" + arguments.joined(separator: "_") + "G") }
    }
}

while let line = readLine() {
    let frozen = line.hasPrefix("="), name = String(frozen ? line.dropFirst() : line[...])
    if find {
        if _typeByName(name) != nil { print(line); continue }
        if let with = tries.first(where: { _typeByName(name + $0) != nil }) { print(line + with) }
        continue
    }
    guard let type = _typeByName(name) else { print("\(line)\tnone"); continue }
    print("\(line)\t\(_openExistential(type, do: size))\t\(frozen ? fields(type) : "")\tunused \(unused(type))")
}
