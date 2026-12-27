#!/usr/bin/env python3
"""A NetworkManager with one Ethernet and one Wi-Fi card, five access points and one saved network"""
import sys
import dbus, dbus.service
from gi.repository import GLib
import mockbus

N = "org.freedesktop.NetworkManager"; D, W, A, S, C = (f"{N}.{x}" for x in ("Device", "Device.Wireless", "AccessPoint", "Settings", "Settings.Connection")); R = "/org/freedesktop/NetworkManager"
x = mockbus.interfaces("networkmanager.xml"); wrong = []
later = lambda ms, f: GLib.timeout_add(ms, lambda: f() and False)


class Ethernet(mockbus.service_object(x, [D])): props = {D: {"Interface": "eth0", "DeviceType": 1, "State": 100, "HwAddress": "", "ActiveConnection": "/", "AvailableConnections": []}}


class Point(mockbus.service_object(x, [A])):
    def __init__(self, bus, k, ssid, strength, mhz, flags=0, wpa=0, rsn=0, width=0):
        self.path = f"{R}/AccessPoint/{k}"; self.ssid = ssid
        self.props = {A: {"Flags": flags, "WpaFlags": wpa, "RsnFlags": rsn, "Ssid": ssid, "Frequency": mhz, "Bandwidth": width, "HwAddress": f"00:00:00:00:00:0{k}", "Mode": 2, "MaxBitrate": 54000, "Strength": strength, "LastSeen": 5}}
        super().__init__(bus, self.path)


class Card(mockbus.service_object(x, [D, W])):
    props = {D: {"Interface": "wlan0", "DeviceType": 2, "State": 100, "HwAddress": "AA:BB:CC:00:11:22", "ActiveConnection": R + "/ActiveConnection/1", "AvailableConnections": []},
             W: {"HwAddress": "AA:BB:CC:00:11:22", "PermHwAddress": "AA:BB:CC:00:11:22", "Mode": 2, "Bitrate": 866700, "ActiveAccessPoint": R + "/AccessPoint/1", "WirelessCapabilities": 0, "LastScan": 1000}}
    def on(self, interface, name, args, sender):
        if name == "GetAllAccessPoints": return dbus.Array([p.path for p in points], signature="o")
        if name == "RequestScan": later(300, lambda: self.changed(W, LastScan=2000))
        if name == "Disconnect": self.go(30, 39)
    def go(self, state, reason, point=None):
        old = self.props[D]["State"]; self.props[D]["State"] = state
        if state in (30, 120): self.changed(W, ActiveAccessPoint="/")
        if point: self.changed(W, ActiveAccessPoint=point)
        self.StateChanged(dbus.UInt32(state), dbus.UInt32(old), dbus.UInt32(reason))


class Saved(mockbus.service_object(x, [C])):
    props = {}; count = 0
    def __init__(self, bus, ssid): Saved.count += 1; self.path = f"{R}/Settings/{Saved.count}"; self.ssid = ssid; super().__init__(bus, self.path); saved.append(self)
    def on(self, interface, name, args, sender):
        if name == "Delete": saved.remove(self); return
        return dbus.Dictionary({"connection": dbus.Dictionary({"id": "x"}, signature="sv"), "802-11-wireless": dbus.Dictionary({"ssid": dbus.ByteArray(self.ssid)}, signature="sv")}, signature="sa{sv}")


class Settings(mockbus.service_object(x, [S])):
    props = {}
    def on(self, interface, name, args, sender): return dbus.Array([s.path for s in saved], signature="o")


class Manager(mockbus.service_object(x, [N])):
    props = {N: {"WirelessEnabled": True, "WirelessHardwareEnabled": True, "PrimaryConnection": R + "/ActiveConnection/1", "State": 70}}; switched = 0
    def on(self, interface, name, args, sender):
        if name == "GetDevices": return dbus.Array([R + "/Devices/1", R + "/Devices/2"], signature="o")
        point = next(p for p in points if p.path == args[2]); good = True; made = None
        if name == "AddAndActivateConnection":
            secret = args[0].get("802-11-wireless-security", {}); good = secret.get("psk") == "right password"; made = Saved(self.connection, point.ssid)
            if secret.get("key-mgmt") != "wpa-psk": wrong.append(secret)
        later(10, lambda: card.go(30, 39)); later(20, lambda: card.go(40, 0)); later(60, lambda: card.go(100, 0, point.path) if good else (card.go(60, 0), card.go(120, 7), card.go(30, 0)))
        active = dbus.ObjectPath(R + "/ActiveConnection/2"); return (dbus.ObjectPath(made.path), active) if made else active
    def changed(self, i, **new):
        if "WirelessEnabled" in new:
            Manager.switched += 1
            if Manager.switched > 1: raise dbus.DBusException("no", name=N + ".PermissionDenied")
        super().changed(i, **new)


def set_up(bus):
    global points, saved, card
    saved = []; points = [Point(bus, 1, b"Home", 80, 5180, 1, 0, 0x588, 80), Point(bus, 2, b"Free", 70, 2437), Point(bus, 3, b"Work", 60, 5975, 1, 0, 0x288), Point(bus, 4, b"Cafe", 50, 2412, 1, 0x144, 0x188), Point(bus, 5, b"", 10, 2484, 1)]
    card = Card(bus, R + "/Devices/2"); Saved(bus, b"Home")
    return dbus.service.BusName(N, bus), Manager(bus, R), Ethernet(bus, R + "/Devices/1"), Settings(bus, R + "/Settings")


code, said = mockbus.run(set_up, sys.argv[1:]); print(said, end="")
if wrong: print("FAIL asked with", wrong); code = 1
sys.exit(code)
