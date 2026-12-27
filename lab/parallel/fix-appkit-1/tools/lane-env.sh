export TREE=$HOME/darling-tree WORK=$HOME/bare-work L=/srv/work//srv/parallax/lab/parallel P=/srv/work//srv/parallax/lab; A=$TREE/src/external/cocotron/AppKit; cd $L/bare; . ./env.sh
export MINE=$(cut -f2 $WORK/calls/appkit.cases | sort -u | awk '$1<"NSO" && $1!="NSDocument"' | grep -v "^UT" | paste -sd,)
build(){ cd $L/bare;  python3 $L/bare/cc.py Onyx2D CoreText_obj AppKit_obj "$@" 2>&1 | tail -${N:-12}; }
mine(){ cd $L/bare; TOP=${TOP:-0} SHOWN=${SHOWN:-1} WORSE=${WORSE:-60} ./calls.sh appkit ${1:-$MINE} 2>&1 | cut -c1-${W:-260}; [ -f $WORK/cur.tsv ] || cp $WORK/appkit0.tsv $WORK/cur.tsv; python3 -c "import sys;r=lambda p:dict(l.split(chr(9),1) for l in open(p,errors=\"replace\") if chr(9) in l);a=r(sys.argv[1]);a.update(r(sys.argv[2]));open(sys.argv[1],\"w\").writelines(k+chr(9)+v for k,v in a.items())" $WORK/cur.tsv $WORK/calls/appkit-some.tsv; }
tst(){ cd $L/bare; python3 tests.py "$@" 2>&1 | tail -${N:-25} | cut -c1-600; }
base(){ (cd $P/compat/calls; CLASS=$MINE TOP=0 python3 against.py appkit $WORK/calls/appkit0.tsv $WORK/calls/appkit.cases); }
worse(){ (cd $P/compat/calls; rm -f $WORK/b.agree; CLASS= TOP=0 AGREE=$WORK/b.agree ACCEPT=1 python3 against.py appkit $WORK/calls/appkit0.tsv $WORK/calls/appkit.cases >/dev/null; CLASS=${1:-$MINE} TOP=0 WORSE=60 AGREE=$WORK/b.agree python3 against.py appkit $WORK/calls/appkit-some.tsv $WORK/calls/appkit.cases | cut -c1-300); }
snap(){ rm -rf $HOME/snap-work; cp -al $HOME/bare-work $HOME/snap-work; rm -rf $HOME/snap-work/tests; mkdir $HOME/snap-work/tests; ls $HOME/bare-work/tests/*.o >/dev/null 2>&1 && cp -al $HOME/bare-work/tests/. $HOME/snap-work/tests/; true; }
build () 
{ 
    cd $L/bare;
    python3 cc.py Onyx2D CoreText_obj AppKit_obj UIFoundation 2>&1 | grep -v dbus
}
