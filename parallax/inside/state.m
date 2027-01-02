// state.dylib: writes what a person could see and use in the app, when asked. The same file runs in macOS and in Darling.
// STATE_DIR: a file ask-NAME there is answered with NAME.json. Nothing in the app is changed.
#import <AppKit/AppKit.h>
#import <objc/runtime.h>
static NSString *dir; static NSMutableArray *log_; static int windowsSeen;
static NSString *kind(id v) { for (Class c = object_getClass(v); c; c = class_getSuperclass(c)) { const char *i = class_getImageName(c); NSString *n = NSStringFromClass(c); if (i && strstr(i, "/AppKit") && ![n hasPrefix:@"_"] && ![n hasPrefix:@"NSKVO"]) return n; } return @"?"; }
static NSString *cut(NSString *s) { s = [s ?: @"" stringByReplacingOccurrencesOfString:@"\n" withString:@"\\n"]; return s.length > 160 ? [[s substringToIndex:160] stringByAppendingString:@"…"] : s; }
static NSDictionary *one(NSView *v, NSView *root) {
    NSRect f = [v convertRect:v.bounds toView:nil], r = root.bounds, vis = [v convertRect:v.visibleRect toView:nil]; CGFloat H = r.size.height; BOOL seen = vis.size.width >= 2 && vis.size.height >= 2 && !v.isHiddenOrHasHiddenAncestor && v.alphaValue > .05;
    NSMutableDictionary *d = [@{@"k": kind(v), @"f": @[@((int)round(f.origin.x)), @((int)round(H - NSMaxY(f))), @((int)round(f.size.width)), @((int)round(f.size.height))], @"seen": @(seen), @"whole": @(seen ? (vis.size.width * vis.size.height) / MAX(1, f.size.width * f.size.height) : 0)} mutableCopy];
    if (v.identifier.length) d[@"id"] = v.identifier;
    if ([v isKindOfClass:NSTableView.class]) { NSTableView *t = (id)v; d[@"rows"] = @(t.numberOfRows); NSMutableArray *s = [NSMutableArray array]; [t.selectedRowIndexes enumerateIndexesUsingBlock:^(NSUInteger i, BOOL *x) { [s addObject:@(i)]; }]; d[@"selected"] = s; NSRange g = [t rowsInRect:t.visibleRect]; d[@"rowsSeen"] = @[@(g.location), @(g.length)]; }
    else if ([v isKindOfClass:NSTextView.class]) { NSTextView *t = (id)v; d[@"text"] = cut(t.string); d[@"exact"] = [[t.string copy] autorelease] ?: @""; d[@"length"] = @(t.string.length); d[@"sel"] = NSStringFromRange(t.selectedRange); d[@"editable"] = @(t.isEditable); d[@"undo"] = @[@(t.undoManager.canUndo), t.undoManager.undoActionName ?: @"", @(t.undoManager.canRedo)]; }
    else if ([v isKindOfClass:NSScrollView.class]) { NSScrollView *s = (id)v; NSRect q = s.documentVisibleRect; d[@"scroll"] = @[@((int)q.origin.x), @((int)q.origin.y)]; d[@"inset"] = @[@((int)s.contentInsets.top), @((int)s.contentInsets.bottom)]; }
    else if ([v isKindOfClass:NSPopUpButton.class]) { d[@"text"] = cut(((NSPopUpButton *)v).titleOfSelectedItem); d[@"items"] = @(((NSPopUpButton *)v).numberOfItems); d[@"on"] = @(((NSControl *)v).isEnabled); }
    else if ([v isKindOfClass:NSButton.class]) { NSButton *b = (id)v; d[@"text"] = cut(b.title); d[@"state"] = @(b.state); d[@"on"] = @(b.isEnabled); }
    else if ([v isKindOfClass:NSImageView.class]) d[@"image"] = @(((NSImageView *)v).image != nil);
    else if ([v isKindOfClass:NSControl.class]) { NSControl *c = (id)v; @try { d[@"text"] = cut(c.stringValue); if (c.stringValue.length > 100) d[@"exact"] = [[c.stringValue copy] autorelease]; } @catch (id e) {} d[@"on"] = @(c.isEnabled); if ([v isKindOfClass:NSTextField.class]) { NSTextField *t = (id)v; if (t.placeholderString.length) d[@"hint"] = cut(t.placeholderString); d[@"editing"] = @(t.currentEditor != nil); } }
    return d;
}
static void walk(NSView *v, NSView *root, NSMutableArray *out, int depth) { if (out.count > 1500) return; NSMutableDictionary *d = [one(v, root) mutableCopy]; d[@"d"] = @(depth); BOOL tell = d[@"text"] || d[@"rows"] || d[@"scroll"] || d[@"image"] || [v isKindOfClass:NSSplitView.class] || [NSStringFromClass(v.class) hasPrefix:@"WK"]; if (tell) [out addObject:d]; for (NSView *s in v.subviews) walk(s, root, out, depth + 1); }
// What is not made of views, like the alerts of macOS 27, is asked for as accessibility tells it: [role, text, x, y from the top, width, height] on the screen.
static void spoken(id e, NSMutableArray *out, int depth) {
    if (depth > 12 || out.count > 200 || ![e respondsToSelector:@selector(accessibilityChildren)]) return; id role = [e respondsToSelector:@selector(accessibilityRole)] ? [e accessibilityRole] : nil; NSString *t = nil;
    for (NSString *q in @[@"accessibilityTitle", @"accessibilityLabel", @"accessibilityValue"]) if (!t.length && [e respondsToSelector:NSSelectorFromString(q)]) { id x = [e performSelector:NSSelectorFromString(q)]; if ([x isKindOfClass:NSString.class]) t = x; }
    if (t.length && role) { NSRect f = [e accessibilityFrame]; [out addObject:@[role, cut(t), @((int)f.origin.x), @((int)(NSMaxY(NSScreen.screens[0].frame) - NSMaxY(f))), @((int)f.size.width), @((int)f.size.height)]]; }
    for (id c in [e accessibilityChildren]) spoken(c, out, depth + 1);
}
static NSDictionary *state(void) {
    NSMutableArray *w = [NSMutableArray array];
    for (NSWindow *x in NSApp.orderedWindows) { if (!x.isVisible || x.alphaValue < .05) continue; NSView *root = x.contentView.superview ?: x.contentView; NSMutableArray *v = [NSMutableArray array]; if (root) walk(root, root, v, 0); id fr = x.firstResponder; if ([fr isKindOfClass:NSTextView.class] && [fr isFieldEditor]) fr = [(NSTextView *)fr delegate];
        NSMutableArray *a = [NSMutableArray array]; BOOL any = NO; for (NSDictionary *q in v) any |= [q[@"text"] length] > 0; if (!any) @try { spoken(x, a, 0); } @catch (id e) {}
        [w addObject:@{@"at": @[@((int)x.frame.origin.x), @((int)(NSMaxY(NSScreen.screens[0].frame) - NSMaxY(x.frame)))], @"spoken": a, @"title": x.title ?: @"", @"k": kind(x), @"size": @[@((int)x.frame.size.width), @((int)x.frame.size.height)], @"key": @(x.isKeyWindow), @"main": @(x.isMainWindow), @"edited": @(x.isDocumentEdited), @"first": fr ? kind(fr) : @"", @"firstId": [fr isKindOfClass:NSView.class] ? ([fr identifier] ?: @"") : @"", @"sheet": @(x.attachedSheet != nil), @"views": v}]; }
    NSMutableArray *m = [NSMutableArray array]; for (NSMenuItem *i in NSApp.mainMenu.itemArray) { NSMutableArray *s = [NSMutableArray array]; [i.submenu update]; for (NSMenuItem *j in i.submenu.itemArray) if (!j.isSeparatorItem && !j.isHidden) [s addObject:@[j.title ?: @"", @(j.isEnabled), @(j.state), [NSString stringWithFormat:@"%lu%@", (unsigned long)(j.keyEquivalentModifierMask >> 17), j.keyEquivalent ?: @""]]]; [m addObject:@[i.submenu.title ?: @"", s]]; }
    return @{@"active": @(NSApp.isActive), @"windows": w, @"menu": m, @"modal": @(NSApp.modalWindow != nil)};
}
@interface PXAsk : NSObject @end
@implementation PXAsk
+ (void)look:(NSTimer *)t { NSFileManager *f = NSFileManager.defaultManager; for (NSString *n in [f contentsOfDirectoryAtPath:dir error:NULL]) if ([n hasPrefix:@"ask-"]) { NSString *q = [n substringFromIndex:4]; [f removeItemAtPath:[dir stringByAppendingPathComponent:n] error:NULL]; id s; @try { s = state(); } @catch (NSException *e) { s = @{@"error": e.description ?: @"?"}; } NSData *d = [NSJSONSerialization dataWithJSONObject:s options:0 error:NULL]; NSString *p = [dir stringByAppendingPathComponent:[q stringByAppendingString:@".part"]]; [d writeToFile:p atomically:NO]; rename(p.fileSystemRepresentation, [dir stringByAppendingPathComponent:[q stringByAppendingString:@".json"]].fileSystemRepresentation); } }
@end
// A crash tells which message was sent to what, and who sent it: enough to begin with.
#include <execinfo.h>
#include <signal.h>
#include <sys/ucontext.h>
#include <mach/mach.h>
static void tell(const char *s) { write(2, s, strlen(s)); }
static BOOL can(const void *p, void *to, size_t n) { vm_size_t got = 0; return vm_read_overwrite(mach_task_self(), (vm_address_t)p, n, (vm_address_t)to, &got) == KERN_SUCCESS && got == n; }
static void died(int sig, siginfo_t *info, void *context) {
    signal(sig, SIG_DFL); char line[400], name[120] = ""; void *self_ = 0, *cmd = 0, *isa = 0;
#if __x86_64__
    _STRUCT_X86_THREAD_STATE64 *r = &((ucontext_t *)context)->uc_mcontext->__ss; self_ = (void *)r->__rdi; cmd = (void *)r->__rsi;
#elif __arm64__
    _STRUCT_ARM_THREAD_STATE64 *r = &((ucontext_t *)context)->uc_mcontext->__ss; self_ = (void *)r->__x[0]; cmd = (void *)r->__x[1];
#endif
    for (int i = 0; i < 119 && can((char *)cmd + i, name + i, 1) && name[i]; i++) if (name[i] < 32 || name[i] > 126) { name[i] = 0; break; }
    can(self_, &isa, sizeof isa); snprintf(line, sizeof line, "CRASH signal %d at %p; receiver %p (its class %p), message \"%s\"\n", sig, info->si_addr, self_, isa, name); tell(line);
    void *frames[60]; int n = backtrace(frames, 60); backtrace_symbols_fd(frames, n, 2); raise(sig);
}
__attribute__((constructor)) static void begin(void) { if (getenv("STATE_DIR")) { static char stack[262144]; stack_t alt = {.ss_sp = stack, .ss_size = sizeof stack}; sigaltstack(&alt, 0); struct sigaction act = {.sa_sigaction = died, .sa_flags = SA_SIGINFO | SA_ONSTACK}; sigaction(SIGSEGV, &act, 0); sigaction(SIGBUS, &act, 0); sigaction(SIGILL, &act, 0); sigaction(SIGABRT, &act, 0); } const char *d = getenv("STATE_DIR"); if (!d) return; dir = [[NSString alloc] initWithUTF8String:d]; unsetenv("DYLD_INSERT_LIBRARIES"); dispatch_async(dispatch_get_main_queue(), ^{ NSTimer *t = [NSTimer timerWithTimeInterval:.15 target:PXAsk.class selector:@selector(look:) userInfo:nil repeats:YES]; [NSRunLoop.mainRunLoop addTimer:t forMode:NSRunLoopCommonModes]; }); }
