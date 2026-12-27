// Standalone AppKit regression: -dispatchRawAppleEvent:withRawReply:handlerRefCon: lets an exception of the handler through to its caller and asks nobody to
// report it (macOS 27.3, arm64, mac-host/probes/apple-event-raises-in-run-loop.m). That a delivered event is reported instead needs a second process.
#import <AppKit/AppKit.h>
#include <stdio.h>

static int reported;

@interface Application : NSApplication
@end
@implementation Application
- (void) reportException: (NSException *) exception {
    reported++;
}
- (void) take: (NSAppleEventDescriptor *) event reply: (NSAppleEventDescriptor *) reply {
    [NSException raise: NSInvalidArgumentException format: @"on purpose"];
}
@end

int main(void) {
    NSAutoreleasePool *pool = [[NSAutoreleasePool alloc] init];
    [Application sharedApplication];
    NSAppleEventManager *manager = [NSAppleEventManager sharedAppleEventManager];
    [manager setEventHandler: NSApp andSelector: @selector(take:reply:) forEventClass: 'tesT' andEventID: 'rais'];
    NSAppleEventDescriptor *event = [NSAppleEventDescriptor appleEventWithEventClass: 'tesT' eventID: 'rais' targetDescriptor: [NSAppleEventDescriptor nullDescriptor] returnID: kAutoGenerateReturnID transactionID: kAnyTransactionID];
    BOOL raised = NO;
    OSErr answer = noErr;
    @try {
        AppleEvent reply = {typeNull, NULL};
        answer = [manager dispatchRawAppleEvent: [event aeDesc] withRawReply: &reply handlerRefCon: 0];
    } @catch (id e) {
        raised = YES;
    }
    BOOL ok = raised && reported == 0 && [manager currentAppleEvent] == nil;
    printf(ok ? "OK\n" : "FAIL: raised %d, reported %d, answer %d\n", raised, reported, answer);
    [pool drain];
    return !ok;
}
