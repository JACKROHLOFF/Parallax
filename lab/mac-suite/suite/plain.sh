# source this: Darling refuses to start with the debugger's right, so it gets a front that drops it. Sets D and MACLAB_DARLING.
export PATH=$PATH:$MACLAB_DEVTOOLS/bin REAL_DARLING=$MACLAB_DARLING
[[ -d /tmp/plain ]] && { D=/tmp/plain/bin/darling; return; }  # already
P=/tmp/plain; mkdir -p $P/bin; ln -s $REAL_DARLING/opt $P/opt; ln -s $REAL_DARLING/ourdesktop.json $P/
for f in $REAL_DARLING/bin/*; do [[ ${f##*/} == darling ]] || ln -s $f $P/bin/; done
printf '#!/bin/bash\nexec %s --ambient-caps -all --inh-caps -all %s/bin/darling "$@"\n' "$SETPRIV" "$REAL_DARLING" > $P/bin/darling; chmod +x $P/bin/darling
export MACLAB_DARLING=$P; D=$P/bin/darling
