import json,re
from pathlib import Path
TOP=Path('/srv/camp/src/darling'); A='src/external/cocotron/AppKit/'
def f(p,a=None,b=None):
    t=(TOP/p).read_text(errors='replace'); L=t.split('\n')
    return f'--- {p} (the whole file)\n{t}\n' if a is None else f'--- {p} lines {a}-{b}\n'+'\n'.join(L[a-1:b])+'\n'
B=[
dict(id='b00',lib='AppKit',what='storyboard segue templates: show, modal, sheet, popover',apps=['d:archipelago','d:syntax-highlight'],files=[f(A+'NSStoryboardSegueTemplate-Private.h'),f(A+'NSStoryboardSegueTemplate.m'),f(A+'NSStoryboardSegue.m'),f(A+'include/AppKit/NSStoryboardSegue.h'),f(A+'NSStoryboard.m'),f(A+'nib.subproj/NSNibOutletConnector.m')],
 text='''Two applications end at launch: "NSNib: cannot read the nib: NSArray contains a nil element", then "Unable to load nib MainMenu of storyboard". Their MainMenu.nib (a storyboard scene) holds objects of the classes NSStoryboardShowSegueTemplate and NSStoryboardModalSegueTemplate, which Darling doesn't have, so they decode to nil. Darling only has NSStoryboardEmbedSegueTemplate.

What the archive holds:
- NSStoryboardShowSegueTemplate: NSTrigger (string: the selector, e.g. "perform:"), NSDestinationControllerIdentifier (string), NSUniqueControllerIdentifier (string, may be missing)
- NSStoryboardModalSegueTemplate: NSTrigger, NSDestinationControllerIdentifier
- NSNibOutletConnector objects connect them. Source the template, destination the NSMenu, label "containingMenu" or similar; source the template, destination NSNibExternalObjectPlaceholder (the storyboard), label "storyboard" or similar. The menu item's target is the template, through NSNibControlConnector, with the action in NSTrigger.

Write the missing template classes: NSStoryboardShowSegueTemplate, NSStoryboardModalSegueTemplate, NSStoryboardSheetSegueTemplate and NSStoryboardPopoverSegueTemplate, on top of NSStoryboardSegueTemplate, in the manner of the embed segue that is there. When the action comes, the destination controller is instantiated from the storyboard by its identifier, an NSStoryboardSegue is made, the source controller's prepareForSegue:sender: is asked (and shouldPerformSegueWithIdentifier:sender: before it), and the segue is performed: show puts a window controller's window on screen (a view controller gets a window of its own), modal runs or presents it modally, sheet uses presentViewControllerAsSheet:, popover presentViewController:asPopoverRelativeToRect:ofView:preferredEdge:behavior:. A "unique" show segue (NSUniqueControllerIdentifier present) uses the same controller again when its window is still open. Setting outlets with setValue:forKey: on the templates must not raise. Keep what is shown alive until its window closes.'''),
dict(id='b01',lib='AppKit',what='external objects of prototype cells in storyboards',apps=['d:fsnotes','d:miaoyan'],grep=['ExternalObject','PrototypeNib','externalNameTable','registerNib','NSTableViewCellPrototype'],files=[f(A+'nib.subproj/NSNibExternalObjectPlaceholder.m')],
 text='''Two applications (an editor and its sibling) end after their main window is built: "NSNib: cannot read the nib: No object in the external name table for nib placeholder 'UpstreamPlaceholder-1'", then a Swift trap since a view is nil. In their storyboard, nibs of views and of table cell prototypes hold NSNibExternalObjectPlaceholder objects, which stand for objects of the scene that loads them. The scene's archive gives a table for each: a view controller has NSExternalObjectsTableForViewLoading (Darling reads it already), and a table view has the key NSTableViewCellPrototypeNibExternalObjects (beside the dictionary of its prototype nibs): a dictionary from the cell's identifier to a dictionary from placeholder name to object. Darling ignores the second one, so a prototype cell that refers to its scene can't be loaded.

Read that key where NSTableView reads its prototype nibs, keep it, and hand the table for the identifier over as the external name table when makeViewWithIdentifier:owner: instantiates a prototype nib. Nibs registered by the program itself have no such table. The table may refer back to the table view's controller, so don't make a retain cycle that macOS wouldn't have: say how you decided.'''),
dict(id='b02',lib='libSystem',what='page-aligned address of the main thread stack',apps=['d:keystore-explorer'],files=[f('src/startup/mldr/stack.c'),f('src/startup/mldr/mldr.c',200,460),f('src/startup/mldr/elfcalls/threads.c',520,600),f('src/external/libpthread/src/pthread.c',1990,2070)],
 text='''Every Java application ends at launch: the JVM asks pthread_get_stackaddr_np() and pthread_get_stacksize_np() for the main thread, takes the address as the top of the stack, subtracts the size, and protects the lowest pages with mprotect: "Attempt to protect stack guard pages failed (0x00007fffff5ffa80-0x00007fffff603a80)". The address isn't aligned to a page, so mprotect refuses it. On macOS the top of the main stack is page-aligned: it comes from the kernel's "main_stack=ADDR,SIZE,ALLOCADDR,ALLOCSIZE" entry of the apple strings (hexadecimal, 0x...), or else from sysctl KERN_USRSTACK64. In Darling neither is right: stack.c has a TODO for main_stack, and KERN_USRSTACK gives __mldr_main_stack_top, which is the raw stack pointer after the strings.

Make the reported top of the main thread's stack page-aligned and not below the real contents (strings, argv), and keep the size so that the lowest address that follows from it lies inside the mapped or growable stack of Linux (RLIMIT_STACK). 16 KB pages must work as well as 4 KB. Change as little as possible.'''),
]
def grep(words,limit=42000):
    out=[];size=0
    for p in sorted((TOP/A).rglob('*.[mh]')):
        t=p.read_text(errors='replace'); L=t.split('\n'); hit=[i for i,l in enumerate(L) if any(w in l for w in words)]
        if not hit or 'NibExternalObjectPlaceholder' in p.name: continue
        last=-1
        for i in hit:
            a=max(last+1,i-25);b=min(len(L),i+35)
            if a>=b: continue
            s=f'--- {p.relative_to(TOP)} lines {a+1}-{b}\n'+'\n'.join(L[a:b])+'\n'; last=b
            if size+len(s)<limit: out.append(s);size+=len(s)
    return out
Path('/srv/camp/ctxb').mkdir(exist_ok=True); js=[]
for b in B:
    src=b['files']+(grep(b['grep']) if 'grep' in b else [])
    Path(f"/srv/camp/ctxb/{b['id']}.md").write_text(f"# Case {b['id']}: {b['what']}\n\n{b['text']}\n\n## The source\n"+'\n'.join(src)); print(b['id'],sum(map(len,src)))
    js.append(dict(id=b['id'],lib=b['lib'],what=b['what'],apps=b['apps'],names=[],value=len(b['apps'])))
json.dump(js,open('/srv/camp/bcases.json','w'))
