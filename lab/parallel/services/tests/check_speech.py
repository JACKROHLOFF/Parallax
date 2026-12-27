#!/usr/bin/env python3
"""A speech-dispatcher that says nothing aloud: its protocol as doc/ssip.texi and src/server/parse.c of speech-dispatcher have it. It is started by the mock systemd, not before."""
import os, re, socket, sys, tempfile, threading, time
import dbus
import mockbus

runtime = tempfile.mkdtemp(); path = f"{runtime}/speech-dispatcher/speechd.sock"; seen, wrong = [], []
S = "org.freedesktop.systemd1.Manager"


class Client:
    number = 0
    def __init__(self, c):
        self.c, self.lock, self.say, self.on, self.queue, self.stop, self.paused, self.voice = c, threading.Lock(), None, False, [], threading.Event(), threading.Event(), None
        threading.Thread(target=self.speak, daemon=True).start()
    def put(self, *lines):
        with self.lock:
            try: self.c.sendall("".join(x + "\r\n" for x in lines).encode())
            except OSError: pass
    def event(self, code, name, n, mark=None):
        if self.on: self.put(f"{code}-{n}", f"{code}-7", *([f"{code}-{mark}"] if mark else []), f"{code} {name}")
    def speak(self):
        while True:
            if not self.queue: time.sleep(0.002); continue
            n, text = self.queue.pop(0); self.stop.clear(); self.event(701, "BEGIN", n); slow = "slow" in text
            for m in re.findall(r'<mark name="([^"]*)"/>', text):
                if self.stop.is_set(): break
                if self.paused.is_set():
                    self.event(704, "PAUSED", n)
                    while self.paused.is_set() and not self.stop.is_set(): time.sleep(0.005)
                    if not self.stop.is_set(): self.event(705, "RESUMED", n)
                self.event(700, "INDEX MARK", n, m); time.sleep(0.05 if slow else 0)
            if slow and not self.stop.is_set(): self.stop.wait(2)
            self.event(703, "CANCELED", n) if self.stop.is_set() else self.event(702, "END", n)
    def serve(self):
        data = []
        for raw in self.c.makefile("rb"):
            if not raw.endswith(b"\r\n"): wrong.append(raw)
            line = raw.rstrip(b"\r\n").decode()
            if self.say is not None:
                if line != ".": self.say.append(line[1:] if line.startswith("..") else line); continue
                text, self.say = "\n".join(self.say), None; seen.append(text)
                if "die" in text: self.c.shutdown(socket.SHUT_RDWR); return
                try: mockbus.ET.fromstring(text)
                except mockbus.ET.ParseError as e: wrong.append(f"{e}: {text}")
                Client.number += 1; self.put(f"225-{Client.number}", "225 OK MESSAGE QUEUED"); self.queue.append((Client.number, text)); continue
            low = line.lower()
            if low.startswith("set self client_name "): self.put("208 OK CLIENT NAME SET"); wrong.extend([line] if len(line.split(" ")[3].split(":")) != 3 else [])
            elif low.startswith("set self notification all on"): self.on = True; self.put("220 OK NOTIFICATION SET")
            elif low.startswith("set self priority message"): self.put("202 OK PRIORITY SET")
            elif low.startswith("set self synthesis_voice "): self.put("209 OK VOICE SET"); self.voice = line[25:]; seen.append("voice " + self.voice)
            elif re.fullmatch(r"set self (rate|pitch|volume) -?\d+", low): self.put("203 OK RATE SET"); seen.append(low)
            elif low.startswith(("set self language ", "set self ssml_mode on")): self.put("201 OK LANGUAGE SET")
            elif low == "speak": self.say = []; self.put("230 OK RECEIVING DATA")
            elif low == "cancel self": self.queue.clear(); self.stop.set(); self.paused.clear(); self.put("210 OK STOPPED")
            elif low == "pause self": self.paused.set(); self.put("211 OK PAUSED")
            elif low == "resume self": self.paused.clear(); self.put("212 OK RESUMED")
            elif low == "list synthesis_voices": self.put("249-English (America)\ten-us\tnone", "249-English (America)+Alicia\ten-us\tAlicia", "249-German (Best)\tde\tnone", "249-Chinese\tzh_hant_tw\tnone", "249 OK VOICE LIST SENT")
            elif low == "quit": self.put("231 HAPPY HACKING"); return
            else: wrong.append(line); self.put("500 ERR INVALID COMMAND")


def listen():
    os.makedirs(os.path.dirname(path), exist_ok=True); s = socket.socket(socket.AF_UNIX); s.bind(path); s.listen()
    def go():
        while True: threading.Thread(target=Client(s.accept()[0]).serve, daemon=True).start()
    threading.Thread(target=go, daemon=True).start()


class Systemd(mockbus.service_object(mockbus.interfaces("systemd.xml"), [S])):
    props = {}
    def on(self, interface, name, args, sender):
        if args[0] != "speech-dispatcher.socket": raise dbus.DBusException("no such unit", name="org.freedesktop.systemd1.NoSuchUnit")
        threading.Timer(0.2, listen).start(); return dbus.ObjectPath("/org/freedesktop/systemd1/job/1")


def set_up(bus): return dbus.service.BusName("org.freedesktop.systemd1", bus), Systemd(bus, "/org/freedesktop/systemd1")


code, said = mockbus.run(set_up, sys.argv[1:], env={"XDG_RUNTIME_DIR": runtime, "USER": "sam"}); print(said, end="")
if os.environ.get("ANY"): print(f"FAIL the server was sent: {wrong[:5]}" if wrong else f"{len(seen)} things heard"); sys.exit(code or bool(wrong))  # another program than check_speech.c, like a guest test that runs natively
first = '<speak><mark name="0:2"/>Hi, <mark name="4:8"/>J\u00fcrgen\'s &lt;<mark name="14:1"/>3 &amp; \U0001f600 <mark name="21:3"/>you!\n.\n..<mark name="30:4"/>dots</speak>'
for want in ("voice German (Best)", "set self rate -20", "set self volume 100"):
    if want not in seen: print("FAIL the server never heard:", want); code = 1
if wrong: print("FAIL the server was sent:", wrong[:5]); code = 1
if first not in seen: print("FAIL not the text that was meant:", seen[3:4]); code = 1
if not any("\n.\n.." in s for s in seen): print("FAIL a line with only a dot got lost"); code = 1
print(f"{said.splitlines()[-1] if said else 'nothing said'}; {len(seen)} things heard"); sys.exit(code)
