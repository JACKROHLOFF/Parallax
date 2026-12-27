// CFLAGS: -framework AppKit -framework WebKit
#import <AppKit/AppKit.h>
#import <WebKit/WebKit.h>
@interface D : NSObject <WKNavigationDelegate> @end
@implementation D
- (void)webView:(WKWebView *)v didFinishNavigation:(WKNavigation *)n { [v evaluateJavaScript:@"document.title+6*7" completionHandler:^(id r, NSError *e){ printf("%s %s\n", [r isEqual:@"T42"]?"ok":"FAIL", [[r description] UTF8String]); exit(0);}]; }
- (void)webViewWebContentProcessDidTerminate:(WKWebView *)v { printf("FAIL content process ended\n"); fflush(stdout); }
@end
int main(void) { @autoreleasepool { [NSApplication sharedApplication];
 NSWindow *w=[[NSWindow alloc] initWithContentRect:NSMakeRect(0,0,300,200) styleMask:1 backing:NSBackingStoreBuffered defer:NO];
 WKWebView *v=[[WKWebView alloc] initWithFrame:NSMakeRect(0,0,300,200)]; v.navigationDelegate=[D new]; [w setContentView:v]; [w orderFront:nil];
 [v loadHTMLString:@"<title>T</title><p>Hi" baseURL:nil];
 [NSTimer scheduledTimerWithTimeInterval:25 repeats:NO block:^(NSTimer*t){ printf("FAIL time\n"); exit(1);}];
 [NSApp run]; } }
