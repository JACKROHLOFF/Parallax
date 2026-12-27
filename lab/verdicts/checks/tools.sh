#!/bin/sh
# tools.sh: inside Darling. The command-line programs of the corpus lane, called as installers and updaters call them, on real files, users and processes of the guest (the lane's own checks ran beside a stand-in for the kernel).
ok=0; bad=0; is() { if [ "$2" = "$3" ]; then ok=$((ok+1)); else bad=$((bad+1)); echo "FAIL $1: '$2' instead of '$3'"; fi; }
d=$(/usr/bin/mktemp -d /tmp/tools.XXXXXX); cd "$d" || exit 2
for t in xattr dscl pgrep pkill uuidgen bspatch lsappinfo; do [ -x /usr/bin/$t ] || echo "not there: /usr/bin/$t"; done
if [ -x /usr/bin/xattr ]; then
  echo hi > f; mkdir -p App.app/in; echo a > App.app/in/a; ln -s nowhere link
  xattr -w com.apple.quarantine '0081;0;Safari;' f; is "xattr -w, -p" "$(xattr -p com.apple.quarantine f)" "0081;0;Safari;"; is "xattr lists" "$(xattr f)" com.apple.quarantine; is "xattr -l" "$(xattr -l f)" "com.apple.quarantine: 0081;0;Safari;"
  xattr -d com.apple.quarantine f; is "xattr -d" "$(xattr f)" ""; xattr -d com.apple.quarantine f 2> e; is "xattr -d of nothing: code" $? 1; is "words" "$(cat e)" "xattr: f: No such xattr: com.apple.quarantine"
  for x in App.app App.app/in App.app/in/a; do xattr -w com.apple.quarantine q "$x"; done; xattr -dr com.apple.quarantine App.app; is "xattr -dr (every installer script)" "$?$(xattr -lr App.app)" 0
  xattr -w a 1 f; xattr -w b 2 f; xattr -c f; is "xattr -c" "$(xattr f)" ""; xattr -cr App.app; is "xattr -cr" $? 0
  xattr -wx bin '00 01 FF' f; is "xattr -px" "$(xattr -px bin f | tr -d ' \n')" 0001FF
fi
if [ -x /usr/bin/pgrep ]; then
  /bin/cp /bin/sleep "./My Helper"; "./My Helper" 71 & a=$!; "./My Helper" 72 & b=$!; sleep 1
  is "pgrep -x" "$(pgrep -x 'My Helper' | sort -n | tr '\n' ' ')" "$(printf '%s\n' $a $b | sort -n | tr '\n' ' ')"; is "pgrep -f" "$(pgrep -f 'Helper 72')" $b; is "pgrep -P" "$(pgrep -P $$ -f 'Helper 71')" $a; is "pgrep nobody" "$(pgrep -x nosuchprogram; echo $?)" 1
  is "pgrep -u" "$(pgrep -u $(id -u) -x 'My Helper' | wc -l | tr -d ' ')" 2; pkill -x 'My Helper'; wait $a 2>/dev/null; is "pkill: TERM" $? 143; wait $b 2>/dev/null; pgrep -x 'My Helper'; is "pkill: nobody left" $? 1; killall -0 'My Helper' 2>/dev/null; is "killall agrees" $? 1
fi
if [ -x /usr/bin/uuidgen ]; then is "uuidgen" "$(uuidgen | grep -cE '^[0-9A-F]{8}-[0-9A-F]{4}-4[0-9A-F]{3}-[89AB][0-9A-F]{3}-[0-9A-F]{12}$')" 1; is "uuidgen: all different" "$( (for i in 1 2 3 4 5 6 7 8; do uuidgen; done) | sort -u | wc -l | tr -d ' ')" 8; fi
if [ -x /usr/bin/dscl ]; then
  is "dscl root" "$(dscl . -read /Users/root UniqueID)" "UniqueID: 0"; me=$(id -un); is "dscl me" "$(dscl . -read /Users/$me UniqueID)" "UniqueID: $(id -u)"; is "dscl home" "$(dscl . -read /Users/$me NFSHomeDirectory | cut -d' ' -f2-)" "$HOME"
  dscl . -create /Groups/_tst PrimaryGroupID 477; dscl . -create /Users/_tst UniqueID 477; dscl . -create /Users/_tst PrimaryGroupID 477; dscl . -create /Users/_tst UserShell /usr/bin/false; dscl . -create /Users/_tst NFSHomeDirectory /var/empty; dscl . -create /Users/_tst RealName Tester
  is "the system knows the new user" "$(id -u _tst 2>&1)" 477; is "and its group" "$(id -gn _tst 2>&1)" _tst; dscl . -delete /Users/_tst; dscl . -delete /Groups/_tst; id _tst > /dev/null 2>&1; is "and forgets both" $? 1
fi
cd /; rm -rf "$d"; echo "$ok right, $bad wrong"; [ $bad = 0 ]
