// KeptLow.swift: in place of KeptFoundation.swift for modules that Foundation itself is built on.
internal struct _Unavailable: Error, CustomStringConvertible { let what: StaticString; var description: String { "This isn't available here. (\(what))" } }
internal func _error(_ what: StaticString) -> any Error {
  _unfinished(what)
  return _Unavailable(what: what)
}

