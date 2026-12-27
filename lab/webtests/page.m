// CFLAGS: -framework AppKit -framework WebKit
// Shows Contents/Resources/page.html in a window of 1000 x 640: a page can be tried without building anything.
#import <AppKit/AppKit.h>
#import <WebKit/WebKit.h>
int main(void) {
	@autoreleasepool {
		[NSApplication sharedApplication];
		[NSApp setActivationPolicy:NSApplicationActivationPolicyRegular];
		NSWindow *w = [[NSWindow alloc] initWithContentRect:NSMakeRect(60, 60, 1000, 640) styleMask:NSWindowStyleMaskTitled backing:NSBackingStoreBuffered defer:NO];
		[w setTitle:@"page"];
		WKWebView *v = [[WKWebView alloc] initWithFrame:[[w contentView] bounds]];
		[[w contentView] addSubview:v];
		NSURL *page = [[NSBundle mainBundle] URLForResource:@"page" withExtension:@"html"];
		[v loadFileURL:page allowingReadAccessToURL:[page URLByDeletingLastPathComponent]];
		[w makeKeyAndOrderFront:nil];
		[NSApp activateIgnoringOtherApps:YES];
		[NSApp run];
	}
	return 0;
}
