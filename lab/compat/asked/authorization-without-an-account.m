// What ASAuthorizationController tells its delegate on a Mac on which nobody is signed in to anything. clang -framework Cocoa -framework AuthenticationServices
#import <Cocoa/Cocoa.h>
#import <AuthenticationServices/AuthenticationServices.h>
@interface Told : NSObject <ASAuthorizationControllerDelegate, ASAuthorizationControllerPresentationContextProviding> @property NSString *name; @property BOOL done; @property (retain) NSWindow *window; @end
@implementation Told
- (void)authorizationController:(ASAuthorizationController *)c didCompleteWithError:(NSError *)e { printf("%s: error %s %ld | %s | %s\n", self.name.UTF8String, e.domain.UTF8String, (long)e.code, e.localizedDescription.UTF8String, e.userInfo.description.UTF8String); self.done = YES; }
- (void)authorizationController:(ASAuthorizationController *)c didCompleteWithAuthorization:(ASAuthorization *)a { printf("%s: authorized\n", self.name.UTF8String); self.done = YES; }
- (ASPresentationAnchor)presentationAnchorForAuthorizationController:(ASAuthorizationController *)c { printf("%s: asked for the window\n", self.name.UTF8String); return self.window; }
@end
int main(void) { @autoreleasepool {
    setvbuf(stdout, NULL, _IOLBF, 0); [NSApplication sharedApplication]; [NSApp setActivationPolicy:NSApplicationActivationPolicyRegular];
    NSWindow *w = [[NSWindow alloc] initWithContentRect:NSMakeRect(100, 100, 300, 200) styleMask:NSWindowStyleMaskTitled backing:NSBackingStoreBuffered defer:NO]; [w makeKeyAndOrderFront:nil];
    ASAuthorizationAppleIDRequest *apple = [[[ASAuthorizationAppleIDProvider alloc] init] createRequest];
    NSDictionary *asked = @{@"1 apple" : apple, @"2 password" : [[[ASAuthorizationPasswordProvider alloc] init] createRequest], @"3 passkey" : [[[ASAuthorizationPlatformPublicKeyCredentialProvider alloc] initWithRelyingPartyIdentifier:@"example.com"] createCredentialAssertionRequestWithChallenge:[@"challenge" dataUsingEncoding:4]]};
    for (NSString *n in [asked.allKeys sortedArrayUsingSelector:@selector(compare:)]) {
        Told *t = [Told new]; t.name = n; t.window = w; ASAuthorizationController *c = [[ASAuthorizationController alloc] initWithAuthorizationRequests:@[ asked[n] ]]; c.delegate = t; c.presentationContextProvider = t; [c performRequests];
        for (int i = 0; i < 60 && !t.done; i++) [NSApp nextEventMatchingMask:NSEventMaskAny untilDate:[NSDate dateWithTimeIntervalSinceNow:0.1] inMode:NSDefaultRunLoopMode dequeue:YES];
        if (!t.done) printf("%s: nothing within 6 seconds\n", n.UTF8String);
    }
    [[[ASAuthorizationAppleIDProvider alloc] init] getCredentialStateForUserID:@"000000.nobody" completion:^(ASAuthorizationAppleIDProviderCredentialState s, NSError *e) { printf("state %ld %s %ld\n", (long)s, e.domain.UTF8String, (long)e.code); }];
    [[NSRunLoop currentRunLoop] runUntilDate:[NSDate dateWithTimeIntervalSinceNow:3]];
} return 0; }
