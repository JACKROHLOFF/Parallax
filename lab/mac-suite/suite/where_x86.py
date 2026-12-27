"""where_x86.py: while the Intel Metal program hangs, which library and which bytes is the translator stuck on? A diagnosis."""
import os, re, subprocess, time
from pathlib import Path
import mac
from desktop import OUT
mac.setup()
job = subprocess.Popen([str(mac.DARLING / "bin/darling"), "shell", mac.guest("/probes/metal-x86_64")], stdout=(OUT / "m.log").open("w"), stderr=subprocess.STDOUT, cwd="/")
time.sleep(9)
address = int(re.search(r"entry block: ([0-9A-F]+)", (OUT / "m.log").read_text())[1], 16)
p = next(p for p in mac.processes() if any(a.endswith("metal-x86_64") for a in p["argv"][:3]) and "mldr" in p["exe"])
for line in Path(f"/proc/{p['pid']}/maps").read_text().splitlines():
    a, b = (int(x, 16) for x in line.split()[0].split("-"))
    if a <= address < b:
        print(line); offset = address - a + int(line.split()[2], 16); print("offset in file", hex(offset))
with open(f"/proc/{p['pid']}/mem", "rb") as m:
    m.seek(address - 32); data = m.read(64)
print("before", data[:32].hex(" ")); print("at    ", data[32:].hex(" "))
(OUT / "code.bin").write_bytes(data[32:])
for t in Path(f"/proc/{p['pid']}/task").iterdir():
    print((t / "comm").read_text().strip(), (t / "stat").read_text().rsplit(")", 1)[1].split()[0], (t / "wchan").read_text())
job.kill(); mac.stop()
