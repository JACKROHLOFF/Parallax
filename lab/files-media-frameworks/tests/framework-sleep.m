// framework-sleep.m: an app can keep the computer awake. IOPMLib.h: IOPMAssertionCreateWithName returns kIOReturnSuccess and a number, and IOPMCopyAssertionsByProcess lists it until it is released. Held for less than a second.
// clang -framework IOKit -framework Foundation framework-sleep.m
#import <IOKit/pwr_mgt/IOPMLib.h>
#include "check.h"
static NSUInteger held(void) { CFDictionaryRef all = NULL; if (IOPMCopyAssertionsByProcess(&all)) return 0; return [[(NSDictionary *) all objectForKey: [NSNumber numberWithInt: getpid()]] count]; }
int main(void) { @autoreleasepool {
  NSUInteger before = held(); IOPMAssertionID number = 0;
  IOReturn e = IOPMAssertionCreateWithName(kIOPMAssertionTypePreventUserIdleDisplaySleep, kIOPMAssertionLevelOn, CFSTR("framework-sleep test"), &number); expect(!e && number, "the display is kept awake", "status %#x, number %u, expected 0 and one", e, number);
  expect(held() == before + 1, "and it is listed", "%lu, expected %lu", (unsigned long) held(), (unsigned long) before + 1);
  if (number) { e = IOPMAssertionRelease(number); expect(!e, "let go", "status %#x", e); expect(held() == before, "not listed any more", "%lu, expected %lu", (unsigned long) held(), (unsigned long) before); }
  id token = [[NSProcessInfo processInfo] beginActivityWithOptions: NSActivityUserInitiated | NSActivityIdleDisplaySleepDisabled reason: @"framework-sleep test"]; expect(held() > before, "an NSProcessInfo activity keeps it awake too", "%lu held, expected more than %lu", (unsigned long) held(), (unsigned long) before); [[NSProcessInfo processInfo] endActivity: token];
  return finish();
} }
