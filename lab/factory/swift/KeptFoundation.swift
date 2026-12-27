// KeptFoundation.swift: the part of Kept.swift that needs Foundation: neutral values of its types, and the error that a generated function throws. Modules that Foundation itself is built on get KeptLow.swift instead.
import Foundation

extension CGFloat: _Makeable { static func _make() -> Self { 0 } }
extension CGSize: _Makeable { static func _make() -> Self { .zero } }
extension CGPoint: _Makeable { static func _make() -> Self { .zero } }
extension CGRect: _Makeable { static func _make() -> Self { .zero } }
extension Data: _Makeable { static func _make() -> Self { Data() } }
extension Date: _Makeable { static func _make() -> Self { Date(timeIntervalSinceReferenceDate: 0) } }
extension DateInterval: _Makeable { static func _make() -> Self { DateInterval(start: Date._make(), duration: 0) } }
extension DateComponents: _Makeable { static func _make() -> Self { DateComponents() } }
extension URL: _Makeable { static func _make() -> Self { URL(fileURLWithPath: "/") } }
extension UUID: _Makeable { static func _make() -> Self { UUID(uuid: (0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0)) } }
extension Locale: _Makeable { static func _make() -> Self { Locale.current } }
extension Calendar: _Makeable { static func _make() -> Self { Calendar.current } }
extension TimeZone: _Makeable { static func _make() -> Self { TimeZone.current } }
extension Decimal: _Makeable { static func _make() -> Self { 0 } }
extension IndexSet: _Makeable { static func _make() -> Self { IndexSet() } }
extension CharacterSet: _Makeable { static func _make() -> Self { CharacterSet() } }
extension AttributedString: _Makeable { static func _make() -> Self { AttributedString() } }
extension LocalizedStringResource: _Makeable { static func _make() -> Self { "" } }

internal func _error(_ what: StaticString) -> any Error {
  _unfinished(what)
  return NSError(domain: NSCocoaErrorDomain, code: NSFeatureUnsupportedError, userInfo: [NSLocalizedDescriptionKey: "This isn't available here.", "DarlingUnfinished": "\(what)"])
}
