#!/usr/bin/env python3
"""A desktop portal that opens nothing and writes down what it was asked"""
import os, sys
import dbus, dbus.service
import mockbus

M, O = "org.freedesktop.portal.Email", "org.freedesktop.portal.OpenURI"
asked = []


class Request(dbus.service.Object):
    @dbus.service.signal("org.freedesktop.portal.Request", signature="ua{sv}")
    def Response(self, response, results): pass


def text(fd):
    n = fd.take(); r = os.pread(n, 100, 0).decode(); os.close(n); return r


class Portal(mockbus.service_object(mockbus.interfaces("portal.xml"), [M, O])):
    props = {M: {"version": 4}, O: {"version": 5}}
    def on(self, interface, name, args, sender):
        o = args[-1]; plain = {str(k): v for k, v in o.items() if k not in ("handle_token", "attachment_fds")}
        if name == "OpenURI" and args[1] == "gone:": raise dbus.DBusException("nobody", name="org.freedesktop.DBus.Error.UnknownMethod")
        asked.append((name, text(args[1]) if name == "OpenFile" else str(args[1]) if name == "OpenURI" else [text(f) for f in o.get("attachment_fds", [])],
                      {k: [str(x) for x in v] if isinstance(v, dbus.Array) else bool(v) if isinstance(v, dbus.Boolean) else str(v) for k, v in plain.items()}))
        r = Request(self.connection, f"/org/freedesktop/portal/desktop/request/{sender[1:].replace('.', '_')}/{o['handle_token']}")
        r.Response(dbus.UInt32(2 if args[1:2] == ["fails:"] else 0 if name != "ComposeEmail" or plain else 1), dbus.Dictionary({}, signature="sv")); path = r._object_path; r.remove_from_connection()
        return dbus.ObjectPath(path)


code, said = mockbus.run(lambda bus: (dbus.service.BusName("org.freedesktop.portal.Desktop", bus), Portal(bus, "/org/freedesktop/portal/desktop")), sys.argv[1:])
if os.environ.get("ANY"): print(said, end=""); print(*asked, sep="\n"); sys.exit(code)  # another program than check_share.c, which looks at this itself
host = open("/etc/hostname").read()[:100]
want = [("ComposeEmail", ["attached", host], {"addresses": ["a@example.org", "b+c@example.org"], "subject": "Caf\u00e9 & more", "body": "line one\nline two\r\nthree?"}), ("ComposeEmail", [], {}),
        ("OpenFile", "attached", {"ask": True}), ("OpenURI", "https://example.org/?a=b", {}), ("OpenURI", "fails:", {})]
if asked != want: print("FAIL the desktop was asked:", *asked, sep="\n  "); code = 1
print(said, end=""); sys.exit(code)
