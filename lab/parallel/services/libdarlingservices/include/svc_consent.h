/*
This file is part of Darling.

Copyright (C) 2026 Darling Developers

Darling is free software: you can redistribute it and/or modify
it under the terms of the GNU General Public License as published by
the Free Software Foundation, either version 3 of the License, or
(at your option) any later version.

Darling is distributed in the hope that it will be useful,
but WITHOUT ANY WARRANTY; without even the implied warranty of
MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
GNU General Public License for more details.

You should have received a copy of the GNU General Public License
along with Darling.  If not, see <http://www.gnu.org/licenses/>.
*/

/*
 * Asking the person whether a program may use their calendars, reminders or contacts, for the frameworks that have them: the question that tccd puts
 * on macOS. Objective-C and only inline functions, so that each framework has its own copy and no class is there twice.
 *
 * Nothing is allowed before the person says so. The answer is kept for the program (its bundle identifier, else its path) in the preferences
 * org.darlinghq.permissions, where "defaults delete org.darlinghq.permissions" takes all of them back. A program without a window can't ask:
 * it is told no, but nothing is written down. DARLING_ALLOW="calendars reminders contacts" allows by hand, for tests and command-line tools.
 */
#ifndef DARLING_SVC_CONSENT_H_
#define DARLING_SVC_CONSENT_H_

#import <Foundation/Foundation.h>
#include <CoreFoundation/CoreFoundation.h>
#include <stdlib.h>
#include <string.h>

enum { SVC_CONSENT_NOT_ASKED = 0, SVC_CONSENT_NO = 2, SVC_CONSENT_YES = 3 }; /* as the frameworks' own authorization statuses have them */

/* What of AppKit the question needs; the framework doesn't link it */
@interface NSObject (SVCConsentAlert)
+ (id) sharedApplication;
- (void) activateIgnoringOtherApps: (BOOL) flag;
- (void) setMessageText: (NSString *) text;
- (void) setInformativeText: (NSString *) text;
- (id) addButtonWithTitle: (NSString *) title;
- (NSInteger) runModal;
@end

static inline NSString *svc_consent_key(NSString *what) {
    NSString *program = [[NSBundle mainBundle] bundleIdentifier];

    if (program == nil)
        program = [[NSBundle mainBundle] executablePath];
    return [NSString stringWithFormat: @"%@ %@", what, program != nil ? program : [[NSProcessInfo processInfo] processName]];
}

/* what: "calendars", "reminders" or "contacts" */
static inline int svc_consent_status(NSString *what) {
    const char *allowed = getenv("DARLING_ALLOW");
    NSNumber *kept;

    if (allowed != NULL && strstr(allowed, [what UTF8String]) != NULL)
        return SVC_CONSENT_YES;
    kept = [[[NSUserDefaults standardUserDefaults] persistentDomainForName: @"org.darlinghq.permissions"] objectForKey: svc_consent_key(what)];
    return [kept isKindOfClass: [NSNumber class]] ? ([kept boolValue] ? SVC_CONSENT_YES : SVC_CONSENT_NO) : SVC_CONSENT_NOT_ASKED;
}

/* The text that says why, or nil when no question can be put: the program gives no reason or has no window */
static inline NSString *svc_consent_reason(NSArray *reasons) {
    if (NSClassFromString(@"NSAlert") == Nil || [[NSBundle mainBundle] bundleIdentifier] == nil || [NSClassFromString(@"NSApplication") sharedApplication] == nil)
        return nil;
    for (NSString *key in reasons) {
        NSString *text = [[NSBundle mainBundle] objectForInfoDictionaryKey: key];

        if ([text isKindOfClass: [NSString class]] && [text length] != 0)
            return text;
    }
    return nil;
}

/* reasons: the keys of Info.plist whose text says why; a program without any of them gets no, as on macOS. done is called once, on a queue of nobody's. */
static inline void svc_consent_ask(NSString *what, NSString *question, NSArray *reasons, void (^done)(BOOL yes)) {
    int status = svc_consent_status(what);
    NSString *reason = svc_consent_reason(reasons);
    Class alertClass = NSClassFromString(@"NSAlert");
    id application = [NSClassFromString(@"NSApplication") sharedApplication];

    if (status != SVC_CONSENT_NOT_ASKED || reason == nil) {
        done = [[done copy] autorelease];
        dispatch_async(dispatch_get_global_queue(0, 0), ^{
            done(status == SVC_CONSENT_YES);
        });
        return;
    }
    /* From the run loop and not the main queue: the main queue stands still while one of its blocks runs a modal panel. */
    CFRunLoopPerformBlock(CFRunLoopGetMain(), kCFRunLoopCommonModes, ^{
        int now = svc_consent_status(what); /* another request may have asked in the meantime */
        BOOL yes = now == SVC_CONSENT_YES;

        if (now == SVC_CONSENT_NOT_ASKED) {
            id alert = [[[alertClass alloc] init] autorelease];
            NSString *name = [[NSBundle mainBundle] objectForInfoDictionaryKey: @"CFBundleDisplayName"];
            NSMutableDictionary *kept;

            if (name == nil)
                name = [[NSProcessInfo processInfo] processName];
            [alert setMessageText: [NSString stringWithFormat: question, name]];
            [alert setInformativeText: reason];
            [alert addButtonWithTitle: @"Don\u2019t Allow"];
            [alert addButtonWithTitle: @"Allow"];
            [application activateIgnoringOtherApps: YES];
            yes = [alert runModal] == 1001; /* the second button */
            kept = [NSMutableDictionary dictionaryWithDictionary: [[NSUserDefaults standardUserDefaults] persistentDomainForName: @"org.darlinghq.permissions"]];
            [kept setObject: [NSNumber numberWithBool: yes] forKey: svc_consent_key(what)];
            [[NSUserDefaults standardUserDefaults] setPersistentDomain: kept forName: @"org.darlinghq.permissions"];
        }
        dispatch_async(dispatch_get_global_queue(0, 0), ^{
            done(yes);
        });
    });
    CFRunLoopWakeUp(CFRunLoopGetMain());
}

/* The Linux home as this process sees it: Darling puts a link to it into the home of the prefix. */
static inline NSString *svc_consent_linux_home(void) {
    NSString *home = NSHomeDirectoryForUser(NSUserName());
    NSString *linked = [home stringByAppendingPathComponent: @"LinuxHome"];

    return [[NSFileManager defaultManager] fileExistsAtPath: linked] ? linked : home != nil ? home : NSHomeDirectory();
}

#endif
