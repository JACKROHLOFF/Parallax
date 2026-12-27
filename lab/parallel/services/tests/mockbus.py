"""mockbus.py: a private D-Bus daemon and mock services on it, whose methods, signals and properties come from the same XML (libdarlingservices/xml) as the C code. A call
with another signature than the XML has is refused by the bus library, so that both sides are held to one description. Needs python3 with dbus and gi (Debian: python3-dbus, python3-gi)."""
import os, subprocess, sys, tempfile, threading
import xml.etree.ElementTree as ET
from pathlib import Path
import dbus, dbus.service, dbus.mainloop.glib
from gi.repository import GLib

XML = Path(__file__).resolve().parent.parent / "libdarlingservices/xml"
PROPS = "org.freedesktop.DBus.Properties"
CONFIG = """<!DOCTYPE busconfig PUBLIC "-//freedesktop//DTD D-Bus Bus Configuration 1.0//EN" "http://www.freedesktop.org/standards/dbus/1.0/busconfig.dtd">
<busconfig><type>session</type><listen>unix:path={0}</listen><auth>EXTERNAL</auth>
<policy context="default"><allow send_destination="*" eavesdrop="true"/><allow eavesdrop="true"/><allow own="*"/></policy></busconfig>"""


class Daemon:
    def __init__(self):
        self.dir = tempfile.mkdtemp(prefix="mockbus"); conf = f"{self.dir}/conf"; Path(conf).write_text(CONFIG.format(f"{self.dir}/bus"))
        self.p = subprocess.Popen(["dbus-daemon", f"--config-file={conf}", "--nofork", "--print-address=1"], stdout=subprocess.PIPE, text=True)
        self.address = self.p.stdout.readline().strip()
    def stop(self): self.p.kill(); self.p.wait()


def interfaces(file): return {i.get("name"): i for i in ET.parse(XML / file).getroot().findall("interface")}


def service_object(described, implements, base=dbus.service.Object):
    """A class whose D-Bus face is what the XML says of the interfaces `implements`; the methods are looked up in `self` under the same name"""
    body = {}
    for name in implements:
        for m in described[name].findall("method"):
            ins, outs = (["".join(a.get("type") for a in m.findall("arg") if a.get("direction", "in") == way)] for way in ("in", "out"))
            names = [a.get("name") for a in m.findall("arg") if a.get("direction", "in") == "in"]
            scope = {}
            exec(f"def {m.get('name')}(self, {', '.join(names + ['sender=None'])}): return self.on({name!r}, {m.get('name')!r}, [{', '.join(names)}], sender)", scope)
            body[m.get("name")] = dbus.service.method(name, in_signature=ins[0], out_signature=outs[0], sender_keyword="sender", byte_arrays=True)(scope[m.get("name")])
        for s in described[name].findall("signal"):
            names = [a.get("name") for a in s.findall("arg")]; scope = {}
            exec(f"def {s.get('name')}(self, {', '.join(names)}): pass", scope)
            body[s.get("name")] = dbus.service.signal(name, signature="".join(a.get("type") for a in s.findall("arg")))(scope[s.get("name")])
    types = {(i, p.get("name")): p.get("type") for i in implements for p in described[i].findall("property")}

    def typed(self, i, n):
        v, t = self.props[i][n], types[i, n]
        return {"b": dbus.Boolean, "u": dbus.UInt32, "i": dbus.Int32, "y": dbus.Byte, "x": dbus.Int64, "t": dbus.UInt64, "d": dbus.Double, "s": dbus.String, "o": dbus.ObjectPath}[t](v) if len(t) == 1 else dbus.ByteArray(v) if t == "ay" else dbus.Array(v, signature=t[1:]) if t[0] == "a" else v
    body["GetAll"] = dbus.service.method(PROPS, in_signature="s", out_signature="a{sv}")(lambda self, i: {n: typed(self, i, n) for n in self.props.get(i, {})})
    body["Get"] = dbus.service.method(PROPS, in_signature="ss", out_signature="v")(lambda self, i, n: typed(self, i, n))
    def put(self, i, n, v): self.changed(i, **{n: v})
    body["Set"] = dbus.service.method(PROPS, in_signature="ssv")(put)
    def PropertiesChanged(self, i, c, v): pass
    body["PropertiesChanged"] = dbus.service.signal(PROPS, signature="sa{sv}as")(PropertiesChanged)
    def changed(self, i, **new):
        self.props[i].update(new); self.PropertiesChanged(i, {n: typed(self, i, n) for n in new}, [])
    body["changed"] = changed
    for n in ("GetAll", "Get", "Set", "PropertiesChanged"): body[n].__name__ = n
    return type("Mock", (base,), body)


def run(set_up, command, timeout=60, env=None):
    """Starts the bus, calls set_up(connection) on it, runs the command with both bus addresses set, and answers (exit code, output)"""
    dbus.mainloop.glib.DBusGMainLoop(set_as_default=True); dbus.mainloop.glib.threads_init()
    daemon, loop, answer = Daemon(), GLib.MainLoop(), []
    try:
        bus = dbus.bus.BusConnection(daemon.address); keep = set_up(bus)
        def go():
            e = {**os.environ, "DBUS_SESSION_BUS_ADDRESS": daemon.address, "DBUS_SYSTEM_BUS_ADDRESS": daemon.address, **(env or {})}
            try: r = subprocess.run(command, env=e, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=timeout); answer.extend((r.returncode, r.stdout))
            except subprocess.TimeoutExpired as x: answer.extend((-1, (x.stdout or b"").decode() + "\nTIMEOUT"))
            except OSError as x: answer.extend((-1, f"FAIL {x}\n"))
            GLib.idle_add(loop.quit)
        threading.Thread(target=go).start(); loop.run(); del keep
    finally: daemon.stop()
    return tuple(answer)
