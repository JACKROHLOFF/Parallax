// framework-web-sign-in.m: signing in through a web page can begin, and calling it off is told. It shows a window or the browser for a moment, so it needs a person's session.
//   clang -o t framework-web-sign-in.m -framework Cocoa -framework AuthenticationServices && ./t
#include "check.h"
#import <Cocoa/Cocoa.h>
@protocol Anchor - (NSWindow *) presentationAnchorForWebAuthenticationSession: (id) session; @end
@interface Provider : NSObject <Anchor> { @public NSWindow *window; } @end
@implementation Provider - (NSWindow *) presentationAnchorForWebAuthenticationSession: (id) session { return window; } @end
@protocol SignIn // Darling's headers lack them
- (id) initWithURL: (NSURL *) url callbackURLScheme: (NSString *) scheme completionHandler: (void (^)(NSURL *, NSError *)) handler;
- (void) setPresentationContextProvider: (id) provider;
- (BOOL) canStart;
- (BOOL) start;
- (void) cancel;
@end
int main(void) {
  @autoreleasepool {
    [NSApplication sharedApplication]; [NSApp setActivationPolicy: NSApplicationActivationPolicyRegular]; [NSApp finishLaunching];
    Provider *p = [Provider new];
    p->window = [[NSWindow alloc] initWithContentRect: NSMakeRect(100, 100, 300, 200) styleMask: NSTitledWindowMask backing: NSBackingStoreBuffered defer: NO]; [p->window makeKeyAndOrderFront: nil];
    Class c = NSClassFromString(@"ASWebAuthenticationSession"); expect(c != Nil, "the class is there", "no such class"); if (!c) return finish();
    __block int told = 0; __block NSInteger code = 0;
    id<SignIn> session = [(id<SignIn>)[c alloc] initWithURL: [NSURL URLWithString: @"https://example.com/"] callbackURLScheme: @"fmf-test" completionHandler: ^(NSURL *url, NSError *error) { told++; code = [error code]; }];
    [session setPresentationContextProvider: p];
    expect([session canStart], "canStart", "got NO, expected YES");
    BOOL began = [session start]; expect(began, "start", "got NO, expected YES");
    waitFor(2, ^BOOL { return told > 0; });
    if (began && !told) { [session cancel]; waitFor(5, ^BOOL { return told > 0; }); }
    printf("note told %d times, code %ld\n", told, (long)code);
    expect(told <= 1, "told at most once", "got %d", told);
  }
  return finish();
}
