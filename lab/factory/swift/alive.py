"""alive.py: neutral answers for the functions with which SwiftUI builds a view tree. Nothing can stand for a _ViewOutputs that wasn't made by a view, so a generated view that isn't written yet ended the application
that shows it (Dorso, with one chart among its settings). What is neutral here: a view is an empty area that takes the place it is offered, and a modifier leaves what it modifies as it is.

alive(text) puts these bodies in place of "return _neutral(...)"; the call is still counted as unfinished."""
import re

HEAD = r"static func (?P<name>_makeView|_makeViewList)\((?P<kind>view|modifier): SwiftUI\._GraphValue<[^{}]*?>, inputs: SwiftUI\.\w+(?P<body>, body: @escaping [^{}]*?)?\) -> SwiftUI\.\w+ \{ "
NOTHING = "\nextension SwiftUI.View { nonisolated internal var _nothingYet: SwiftUI.Color { SwiftUI.Color.clear } }\n"
DEAD = re.compile("(?P<head>" + HEAD + r'_unfinished\("[^"]+"\); )return _neutral\("[^"]+"\)')


def alive(text):
    def put(m):
        if m["kind"] == "modifier": return m["head"] + "return body(SwiftUI._Graph(), inputs)" if m["body"] else m[0]
        return m["head"] + f"return SwiftUI.Color.{m['name']}(view: view[\\._nothingYet], inputs: inputs)"
    out = DEAD.sub(put, text)
    return out + NOTHING if "_nothingYet" in out and NOTHING not in out else out
