// build: -framework AppKit
#import <objc/runtime.h>
#import <AppKit/AppKit.h>
int main(void) { @autoreleasepool { [NSApplication sharedApplication];
	NSWindow *w = [[NSWindow alloc] initWithContentRect:NSMakeRect(0,0,300,100) styleMask:NSWindowStyleMaskTitled backing:NSBackingStoreBuffered defer:NO];
	NSTextField *f = [[NSTextField alloc] initWithFrame:NSMakeRect(10,10,200,24)]; f.stringValue = @"old"; [w.contentView addSubview:f]; [w makeKeyAndOrderFront:nil];
	printf("first responder %d cell allowsUndo %d\n", [w makeFirstResponder:f], [f.cell allowsUndo]);
	NSTextView *e = (NSTextView *)f.currentEditor; printf("editor %s allowsUndo %d undoManager %s window's %s same %d\n", object_getClassName(e), e.allowsUndo, object_getClassName(e.undoManager), object_getClassName(w.undoManager), e.undoManager == w.undoManager);
	[e selectAll:nil]; [e insertText:@"new" replacementRange:e.selectedRange]; printf("text %s canUndo %d title %s\n", e.string.UTF8String, e.undoManager.canUndo, e.undoManager.undoMenuItemTitle.UTF8String);
	NSMenuItem *m = [[NSMenuItem alloc] initWithTitle:@"Undo" action:@selector(undo:) keyEquivalent:@"z"]; id t = [NSApp targetForAction:@selector(undo:) to:nil from:m]; printf("target %s valid %d\n", object_getClassName(t), [t respondsToSelector:@selector(validateMenuItem:)] ? [t validateMenuItem:m] : -1);
	[NSRunLoop.currentRunLoop runUntilDate:[NSDate dateWithTimeIntervalSinceNow:.1]];
	[NSApp sendAction:@selector(undo:) to:nil from:m]; printf("after undo %s canRedo %d\n", e.string.UTF8String, e.undoManager.canRedo); } }
