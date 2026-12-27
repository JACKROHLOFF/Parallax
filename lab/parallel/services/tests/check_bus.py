#!/usr/bin/env python3
"""The bus layer and the generator against a mock service: check_bus.py PROGRAM"""
import sys
import dbus, dbus.service
from gi.repository import GLib
import mockbus
from pathlib import Path

E, P = "org.darlinghq.Echo", "org.freedesktop.portal.OpenURI"
echo = {i.get("name"): i for i in mockbus.ET.parse(Path(__file__).parent / "echo.xml").getroot().findall("interface")}
portal = mockbus.interfaces("portal.xml")


class Echo(mockbus.service_object(echo, [E])):
    props = {E: {"Name": "first", "Level": 3, "Tags": ["a", "b"]}}
    def on(self, interface, name, args, sender):
        if name == "All": return tuple(args)
        if name == "Lists": return args[0], args[1]
        if name == "Free": return args[0] if len(args[0]) else dbus.Dictionary({}, signature="sv")
        if name == "Fail": raise dbus.DBusException("no", name="org.darlinghq.Echo.Refused")
        if name == "Twice": return args[0] * 2
        if name == "PleaseTick":
            for k in range(1, args[0] + 1): self.Tick(dbus.UInt32(k), f"tick {k}")


class Request(dbus.service.Object):
    @dbus.service.signal("org.freedesktop.portal.Request", signature="ua{sv}")
    def Response(self, response, results): pass


class Portal(mockbus.service_object(portal, [P])):
    props = {P: {"version": 4}}
    def on(self, interface, name, args, sender):
        way = str(args[1])
        if way == "refuse": raise dbus.DBusException("not allowed", name="org.freedesktop.portal.Error.NotAllowed")
        path = f"/org/freedesktop/portal/desktop/request/{sender[1:].replace('.', '_')}/{args[2]['handle_token']}" if way != "old" else "/org/freedesktop/portal/desktop/request/77"
        r = Request(self.connection, path)
        send = lambda: (r.Response(dbus.UInt32(1 if way == "cancel" else 0), dbus.Dictionary({"colour": way}, signature="sv")), r.remove_from_connection()) and False
        if way == "old": GLib.timeout_add(50, send)
        else: send()  # before the call has even been answered: the watch must stand already
        return dbus.ObjectPath(path)


def set_up(bus):
    names = [dbus.service.BusName(E, bus), dbus.service.BusName("org.freedesktop.portal.Desktop", bus)]
    return names, Echo(bus, "/org/darlinghq/Echo"), Portal(bus, "/org/freedesktop/portal/desktop")


code, said = mockbus.run(set_up, sys.argv[1:]); print(said, end=""); sys.exit(code)
