#!/bin/bash
# run.sh DSCL.C: builds dscl for this computer with a root folder of its own and goes through what installers of the survey do with it: ask, make a service account, change it, take it away.
set -euo pipefail
t=$(mktemp -d); trap 'rm -rf "$t"' EXIT; export DSCL_ROOT=$t/root
${CC:-cc} -w -D_GNU_SOURCE '-DROOT=getenv("DSCL_ROOT")' -o "$t/dscl" "$1"
mkdir -p "$DSCL_ROOT/private/etc"; cd "$DSCL_ROOT/private/etc"
printf '##\n# User Database\n##\nnobody:*:-2:-2:Unprivileged User:/var/empty:/usr/bin/false\nroot:*:0:0:System Administrator:/var/root:/bin/sh\njack:*:501:20:Sam Example:/Users/sam:/bin/zsh\n' > passwd
printf '##\nnobody:*:-2:-2::0:0:Unprivileged User:/var/empty:/usr/bin/false\nroot:*:0:0::0:0:System Administrator:/var/root:/bin/sh\njack:secret:501:20:staff:0:0:Sam Example:/Users/sam:/bin/zsh\n' > master.passwd
printf 'nobody:*:-2:\nwheel:*:0:root\nstaff:*:20:root\nadmin:*:80:root,sam\n' > group
d=$t/dscl; ok=0
is() { if [[ $2 == "$3" ]]; then ok=$((ok + 1)); else printf 'WRONG %s:\n%s\ninstead of\n%s\n' "$1" "$2" "$3"; exit 1; fi; }
is "read one key" "$($d . -read /Users/sam NFSHomeDirectory)" "NFSHomeDirectory: /Users/sam"
is "value with a space" "$($d . -read /Users/sam RealName)" $'RealName:\n Sam Example'
is "read without a dash, localhost" "$($d localhost read /Local/Default/Users/sam UserShell)" "UserShell: /bin/zsh"
is "awk as the scripts do" "$($d . -read /Groups/admin PrimaryGroupID | awk '{print $2}')" 80
is "who is in the group" "$($d . -read /Groups/admin GroupMembership)" "GroupMembership: root sam"
is "list" "$($d . -list /Users | tr '\n' ' ')" "sam nobody root "
is "list with numbers" "$($d . -list /Users UniqueID)" $'sam     501\nnobody   -2\nroot     0'
is "search" "$($d . -search /Users UniqueID 501)" $'sam\t\tUniqueID = (\n    501\n)'
is "search, nobody" "$($d . -search /Users RecordName _svc)" ""
is "no such record, code" "$($d . -read /Users/_svc 2>/dev/null || echo $?)" 56
is "no such record, words" "$($d . -read /Users/_svc 2>&1 || true)" "<dscl_cmd> DS Error: -14136 (eDSRecordNotFound)"
is "no such key" "$($d . -read /Users/sam Picture 2>&1; echo $?)" $'No such key: Picture\n0'
$d . -create /Groups/_svc; $d . -create /Groups/_svc PrimaryGroupID 333
$d . -create /Users/_svc                                       # a record without numbers yet, one key at a time, as all scripts do it
is "not yet in passwd" "$(grep -c _svc passwd master.passwd | tr '\n' ' ')" "passwd:0 master.passwd:0 "
is "but it is there" "$($d . -read /Users/_svc RecordName)" "RecordName: _svc"
$d . -create /Users/_svc UserShell /usr/bin/false; $d . -create /Users/_svc RealName "The Service: Helper"; $d . -create /Users/_svc UniqueID 333
$d . -create /Users/_svc PrimaryGroupID 333; $d . -create /Users/_svc NFSHomeDirectory /var/empty; $d . -create /Users/_svc Password '*'; $d . -create /Users/_svc IsHidden 1
is "passwd" "$(tail -1 passwd)" "_svc:*:333:333:The Service Helper:/var/empty:/usr/bin/false"
is "master.passwd" "$(tail -1 master.passwd)" "_svc:*:333:333::0:0:The Service Helper:/var/empty:/usr/bin/false"
is "group" "$(tail -1 group)" "_svc:*:333:"
is "what has no place in passwd" "$($d . -read /Users/_svc IsHidden)" "dsAttrTypeNative:IsHidden: 1"
is "others untouched" "$(grep -c 'sam:secret:501:20:staff:0:0:Sam Example' master.passwd) $(head -1 passwd)" "1 ##"
$d . -append /Groups/_svc GroupMembership sam; $d . -merge /Groups/_svc GroupMembership sam root
is "members" "$(tail -1 group)" "_svc:*:333:sam,root"
$d . -delete /Groups/_svc GroupMembership sam; is "one member less" "$(tail -1 group)" "_svc:*:333:root"
$d . -change /Users/sam UserShell /bin/zsh /bin/bash; is "change" "$(grep ^sam: passwd) $(grep ^sam master.passwd)" "sam:*:501:20:Sam Example:/Users/sam:/bin/bash sam:secret:501:20:staff:0:0:Sam Example:/Users/sam:/bin/bash"
$d . -delete /Users/_svc AuthenticationAuthority 2>/dev/null && exit 1 || is "delete a key that isn't there" $? 54
$d . -delete /Users/_svc; $d . -delete /Groups/_svc
is "gone" "$(cat passwd master.passwd group "$DSCL_ROOT/private/var/db/dslocal/darling-attributes" | grep -c _svc || true)" 0
for i in $(seq 20); do $d . -append /Groups/staff GroupMembership "u$i" & done; wait
is "twenty at once" "$(grep ^staff group | tr , '\n' | wc -l)" 21
is "rights kept" "$(stat -c %a passwd)" "$(stat -c %a master.passwd)"
echo "$ok checks of dscl are right"
