import json,glob
J={}
for f in glob.glob(__import__('os').environ['NEEDS']+'/*.json'):
    try:J[f.split('/')[-1][:-5]]=json.load(open(f))
    except Exception as e: print(f,e)
def flat(v): return set(x for l in v.values() for x in l) if isinstance(v,dict) else set(v or ())
def syms(d): return flat(d.get('hard'))|flat(d.get('weak'))
def cnt(n,fn):
    a=sorted(k for k,d in J.items() if fn(d)); print(n,len(a),' '.join(a[:12]))

c=lambda n:(lambda d:any(x.endswith('$_'+n) or x==n for x in syms(d)))
own=lambda *m:(lambda d:flat(d.get('own'))&set(m)); sent=lambda *m:(lambda d:flat(d.get('sent'))&set(m))
if __name__=='__main__':
    for n in('NSPopUpButton','NSMenu','NSComboBox','NSPopover','NSSearchField'): cnt(n,c(n))
    cnt('popupContext',sent('popUpContextMenu:withEvent:forView:','popUpMenuPositioningItem:atLocation:inView:'))
    cnt('aspect',sent('setAspectRatio:','setContentAspectRatio:')); cnt('incr',sent('setResizeIncrements:','setContentResizeIncrements:'))
    cnt('both',lambda d:sent('setAspectRatio:','setContentAspectRatio:','setResizeIncrements:','setContentResizeIncrements:')(d) or own('windowWillResize:toSize:')(d))
    cnt('willResize',own('windowWillResize:toSize:'))
    l=('viewWillStartLiveResize','viewDidEndLiveResize','windowWillStartLiveResize:','windowDidEndLiveResize:')
    cnt('live',lambda d:own(*l)(d) or sent('inLiveResize')(d) or any('LiveResizeNotification' in x for x in syms(d)))
    for m in('smartMagnifyWithEvent:','swipeWithEvent:','pressureChangeWithEvent:','quickLookWithEvent:','cancelOperation:','control:textView:doCommandBySelector:'): cnt(m,own(m))
    cnt('presentErrorSheet',sent('presentError:modalForWindow:delegate:didPresentSelector:contextInfo:'))
