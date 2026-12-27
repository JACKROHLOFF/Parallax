# in a mount namespace: /etc/localtime of the machine is a zone whose midnight comes in 15 seconds
python3 - <<'P'
import struct,time
t=int(time.time())%86400; off=(86400-t-20)%86400
if off>43200: off-=86400
b=b'TZif\0'+b'\0'*15+struct.pack('>6l',0,0,0,0,1,4)+struct.pack('>lbb',off,0,0)+b'TST\0'
open('/tmp/tz','wb').write(b)
P
mount --make-rprivate /; [ -e /etc/localtime ] || touch /etc/localtime; mount --bind /tmp/tz $(readlink -f /etc/localtime); date
PREFIX=/srv/lab/prefix-day$1 TIME=110 bash /srv/work//srv/parallax/lab/runtime/guest.sh run /srv/lab/bugs/t/bin/day-change; echo exit $?
