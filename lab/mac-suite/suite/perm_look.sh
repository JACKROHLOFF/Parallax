#!/bin/bash
# perm_look.sh: who may write where in a fresh Darling, seen from inside and from Linux
. /suite/plain.sh
exec python3 -B - <<'P'
import sys, subprocess; sys.path.insert(0, "/suite")
import mac
from desktop import Desktop
desk = Desktop()
places = "/ /private /private/tmp /private/var /private/var/tmp /private/var/folders /Users /Library /Library/Caches /Applications /Volumes /usr/local /private/etc".split()
print(mac.shell("/usr/bin/id").stdout)
print(mac.shell("/bin/ls", "-lade", *places).stdout)
print(mac.shell("/bin/bash", "-c", "echo $HOME; ls -lade $HOME; ls -la $HOME; for d in " + " ".join(places) + "; do touch $d/perm-look 2>/dev/null && echo may write $d; done").stdout)
P = mac.PREFIX; print(P)
print(subprocess.run(["ls", "-land", *[str(P) + p for p in places]], capture_output=True, text=True).stdout)
print(subprocess.run(["grep", "darling", "/proc/mounts"], capture_output=True, text=True).stdout[:1500])
print(subprocess.run(f"find {P} -xdev -type d ! -perm -u+w | head -60; echo files; find {P} -xdev -type f ! -perm -u+w | head -40; find {P} -xdev -type d | wc -l", shell=True, capture_output=True, text=True).stdout)
mac.stop(); desk.close()
P
