#import <AppKit/AppKit.h>
#import <WebKit/WebKit.h>
static NSWindow *W(void) { NSWindow *w = [[NSWindow alloc] initWithContentRect:NSMakeRect(0, 0, 400, 300) styleMask:NSWindowStyleMaskTitled backing:NSBackingStoreBuffered defer:YES]; w.releasedWhenClosed = NO; return w; }
int main(int c, char **v) { @autoreleasepool { setvbuf(stdout, NULL, _IONBF, 0); [NSApplication sharedApplication]; int k = atoi(v[1]); WKWebView *web = [[WKWebView alloc] initWithFrame:NSMakeRect(0, 0, 300, 200) configuration:[WKWebViewConfiguration new]]; printf("%d made\n", k);
    if (k == 0) { NSWindow *w = W(); [w.contentView addSubview:web]; printf("in\n"); [web removeFromSuperview]; printf("out\n"); }
    if (k == 1) { NSWindow *a = W(), *b = W(); [a.contentView addSubview:web]; [b.contentView addSubview:web]; printf("moved\n"); }
    if (k == 2) { @autoreleasepool { NSWindow *w = W(); [w.contentView addSubview:web]; w = nil; } printf("window gone\n"); NSWindow *b = W(); [b.contentView addSubview:web]; printf("in another\n"); }
    if (k == 3) { @autoreleasepool { NSWindow *w = W(); NSView *h = [NSView new]; [h addSubview:web]; [w.contentView addSubview:h]; web = nil; h = nil; w = nil; } printf("all gone\n"); }
    if (k == 4) { NSWindow *w = W(); NSView *h = [[NSView alloc] initWithFrame:NSMakeRect(0, 0, 300, 200)]; [h addSubview:web]; w.contentView = h; printf("content\n"); w.contentView = [NSView new]; printf("replaced\n"); [w.contentView addSubview:web]; [web loadHTMLString:@"<p>hi" baseURL:nil]; [NSRunLoop.currentRunLoop runUntilDate:[NSDate dateWithTimeIntervalSinceNow:2]]; printf("loaded\n"); [web removeFromSuperview]; web = nil; [NSRunLoop.currentRunLoop runUntilDate:[NSDate dateWithTimeIntervalSinceNow:1]]; printf("freed\n"); }
    printf("%d done\n", k); _exit(0); } }
