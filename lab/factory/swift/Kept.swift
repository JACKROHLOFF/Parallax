// Kept.swift: what every generated framework shares, compiled into each of them. The generator (make.py) writes the declarations of a framework and bodies that use these few functions; whatever is
// written by hand for a framework (edges/NAME.swift) takes the place of the generated body.
//
// A generated type keeps what it is given and hands it out again. A generated function without a rule of its own answers with a neutral value (nil, nothing, zero), or throws if it can, and says so:
// unfinished(...) counts it, so that the farm's witness can tell an app that works from an app that only isn't stopped.
import Darwin
import ObjectiveC

/// Values by name
internal struct _Kept: @unchecked Sendable {
  var values: [String: Any] = [:]
  mutating func keep(_ name: String, _ value: Any) { values[name] = value }
  func get<T>(_ name: String, _ whole: StaticString) -> T {
    if let any = values[name], let value = any as? T { return value }
    return _neutral(whole)
  }
}

/// A value by its raw value, as macOS gave it
internal func _raw<T: RawRepresentable>(_ value: T.RawValue) -> T { T(rawValue: value)! }

/// Types that can be made out of nothing: each generated structure and class, and the ordinary ones below
internal protocol _Makeable { static func _make() -> Self }
extension Optional: _Makeable { static func _make() -> Self { nil } }
extension Array: _Makeable { static func _make() -> Self { [] } }
extension ContiguousArray: _Makeable { static func _make() -> Self { [] } }
extension Dictionary: _Makeable { static func _make() -> Self { [:] } }
extension Set: _Makeable { static func _make() -> Self { [] } }
extension String: _Makeable { static func _make() -> Self { "" } }
extension Substring: _Makeable { static func _make() -> Self { "" } }
extension Bool: _Makeable { static func _make() -> Self { false } }
extension Int: _Makeable { static func _make() -> Self { 0 } }
extension Int8: _Makeable { static func _make() -> Self { 0 } }
extension Int16: _Makeable { static func _make() -> Self { 0 } }
extension Int32: _Makeable { static func _make() -> Self { 0 } }
extension Int64: _Makeable { static func _make() -> Self { 0 } }
extension UInt: _Makeable { static func _make() -> Self { 0 } }
extension UInt8: _Makeable { static func _make() -> Self { 0 } }
extension UInt16: _Makeable { static func _make() -> Self { 0 } }
extension UInt32: _Makeable { static func _make() -> Self { 0 } }
extension UInt64: _Makeable { static func _make() -> Self { 0 } }
extension Double: _Makeable { static func _make() -> Self { 0 } }
extension Float: _Makeable { static func _make() -> Self { 0 } }
extension Range: _Makeable { static func _make() -> Self { let b: Bound = _neutral("Range"); return b..<b } }
extension ClosedRange: _Makeable { static func _make() -> Self { let b: Bound = _neutral("ClosedRange"); return b...b } }
extension Duration: _Makeable { static func _make() -> Self { .zero } }
extension AsyncStream: _Makeable { static func _make() -> Self { Self { $0.finish() } } }
extension AsyncThrowingStream: _Makeable where Failure == any Error { static func _make() -> Self { Self { $0.finish() } } }
extension AnyHashable: _Makeable { static func _make() -> Self { AnyHashable(0) } }

internal typealias _AnyType = any Any.Type
@inline(never) internal func _neutral<T>(_ what: StaticString) -> T {
  if let kind = T.self as? any _Makeable.Type { return kind._make() as! T }
  if T.self == Void.self { return () as! T }
  if T.self == _AnyType.self { return Any.self as! T }  // a type that isn't known yet: macOS says "Any" too (Schema.Attribute)
  if let kind = T.self as? any FixedWidthInteger.Type { return kind.init(0) as! T }
  if let kind = T.self as? any (CaseIterable).Type, let first = _first(kind) as? T { return first }
  if let kind = T.self as? any OptionSet.Type { return _none(kind) as! T }
  if let kind = T.self as? NSObject.Type { return kind.init() as! T }
  _missing(what)
}
private func _first<C: CaseIterable>(_ kind: C.Type) -> Any? { kind.allCases.first }
private func _none<O: OptionSet>(_ kind: O.Type) -> Any { O([]) }

/// Says that something was asked for that isn't there yet. With DARLING_UNFINISHED=1 on the error output, and to the farm's witness if it is in the process; each name once.
@inline(never) internal func _unfinished(_ what: StaticString) {
  pthread_mutex_lock(_lock); defer { pthread_mutex_unlock(_lock) }
  guard _said.insert(UInt(bitPattern: what.utf8Start)).inserted else { return }
  _tell?(what.utf8Start)
  if getenv("DARLING_UNFINISHED") != nil { fputs("unfinished: \(what)\n", stderr) }
}
nonisolated(unsafe) private let _lock: UnsafeMutablePointer<pthread_mutex_t> = { let l = UnsafeMutablePointer<pthread_mutex_t>.allocate(capacity: 1); pthread_mutex_init(l, nil); return l }()
nonisolated(unsafe) private var _said: Set<UInt> = []
private let _tell: (@convention(c) (UnsafePointer<UInt8>) -> Void)? = {
  guard let f = dlsym(UnsafeMutableRawPointer(bitPattern: -2), "darling_unfinished_called") else { return nil }
  return unsafeBitCast(f, to: (@convention(c) (UnsafePointer<UInt8>) -> Void).self)
}()

@inline(never) internal func _missing(_ what: StaticString) -> Never {
  _unfinished(what)
  fatalError("Darling: \(what) isn't written yet, and it has no neutral answer")
}

/// For functions whose result the compiler has to see although they always throw
nonisolated(unsafe) internal var _no = false


/// A value as another type, or a neutral one
internal func _fit<T>(_ value: Any?, _ what: StaticString) -> T {
  if let value = value as? T { return value }
  return _neutral(what)
}

internal func _same(_ a: Any?, _ b: Any?) -> Bool {
  if let a = a as? AnyHashable, let b = b as? AnyHashable { return a == b }
  guard let a, let b else { return a == nil && b == nil }
  if let a = a as? any Equatable { return _equal(a, b) }
  if let a = a as? _Kept, let b = b as? _Kept { return a.values.count == b.values.count && a.values.allSatisfy { _same($0.value, b.values[$0.key]) } }
  return type(of: a) == type(of: b) && String(describing: a) == String(describing: b)
}
private func _equal<E: Equatable>(_ a: E, _ b: Any) -> Bool { (b as? E).map { a == $0 } ?? false }

/// What `==` of a type says when only its declaration is known: the same object, or the same contents. It doesn't ask the type's own `==`, which is what calls it.
internal func _alike<T>(_ a: T, _ b: T) -> Bool {
  if T.self is AnyClass { return (a as AnyObject) === (b as AnyObject) }
  if let a = a as? any RawRepresentable, let b = b as? any RawRepresentable { return _same(a.rawValue, b.rawValue) }
  let x = Mirror(reflecting: a), y = Mirror(reflecting: b)
  if x.children.isEmpty, y.children.isEmpty { return withUnsafeBytes(of: a) { a in withUnsafeBytes(of: b) { b in a.elementsEqual(b) } } }
  return x.children.count == y.children.count && zip(x.children, y.children).allSatisfy { $0.label == $1.label && _same($0.value, $1.value) }
}

/// What `<` of a type says when only its declaration is known: by the raw value, by the order of an enumeration's cases, or by the first content that differs.
internal func _before<T>(_ a: T, _ b: T) -> Bool {
  if let a = a as? any RawRepresentable, let b = b as? any RawRepresentable, let order = _order(a.rawValue, b.rawValue) { return order < 0 }
  let x = Mirror(reflecting: a), y = Mirror(reflecting: b)
  if x.displayStyle == .enum, x.children.isEmpty, y.children.isEmpty, MemoryLayout<T>.size == 1 { return withUnsafeBytes(of: a) { $0[0] } < withUnsafeBytes(of: b) { $0[0] } }
  for (one, other) in zip(x.children, y.children) { if let order = _order(one.value, other.value), order != 0 { return order < 0 } }
  return false
}
private func _order(_ a: Any, _ b: Any) -> Int? {
  if let a = a as? any Comparable { return _order(a, b) }
  let x = Mirror(reflecting: a), y = Mirror(reflecting: b)
  for (one, other) in zip(x.children, y.children) { if let order = _order(one.value, other.value), order != 0 { return order } }
  return x.children.isEmpty ? nil : 0
}
private func _order<C: Comparable>(_ a: C, _ b: Any) -> Int? { (b as? C).map { a < $0 ? -1 : $0 < a ? 1 : 0 } }

internal func _hash(_ a: Any?, into hasher: inout Hasher) {
  if let a = a as? AnyHashable { hasher.combine(a) } else if let a = a as? _Kept { for k in a.values.keys.sorted() { hasher.combine(k); _hash(a.values[k], into: &hasher) } } else if a == nil { hasher.combine(0) }
}

internal struct _Name: CodingKey {
  var stringValue: String; var intValue: Int? { nil }
  init(_ name: String) { stringValue = name }
  init?(stringValue: String) { self.stringValue = stringValue }
  init?(intValue: Int) { return nil }
}
internal func _encoded(_ value: Any?, _ name: String, _ to: inout KeyedEncodingContainer<_Name>) throws {
  if let value = value as? any Encodable { try to.encode(value, forKey: _Name(name)) }
}
internal func _decoded<T>(_ from: KeyedDecodingContainer<_Name>, _ name: String, _ what: StaticString) throws -> T {
  guard let kind = T.self as? any Decodable.Type, from.contains(_Name(name)) else { return _neutral(what) }
  return try from.decode(kind, forKey: _Name(name)) as! T
}

// The name of an enumeration's case, without its values. String(reflecting:) would ask description, and that is where this is used
@_silgen_name("swift_EnumCaseName") private func _enumCaseName<T>(_ value: T) -> UnsafePointer<CChar>?
internal func _caseName<T>(_ value: T) -> Swift.String { _enumCaseName(value).map { Swift.String(cString: $0) } ?? "" }
