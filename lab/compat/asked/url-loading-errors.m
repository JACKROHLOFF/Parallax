// Which error a task ends with for addresses that can't be loaded: data: addresses with faults, unknown schemes, files that aren't there; and what good data: addresses give.
// Build: xcrun clang -w -framework Foundation url-loading-errors.m
#import <Foundation/Foundation.h>
#include <stdio.h>
int main(void) {
    @autoreleasepool {
        printf("macOS %s\n", NSProcessInfo.processInfo.operatingSystemVersionString.UTF8String);
        for (NSString *text in @[@"data:,hello", @"data:text/plain,hello%20there", @"data:text/plain;charset=utf-8,h%C3%A9", @"data:;base64,aGVsbG8=", @"data:text/plain;base64,aGVsbG8", @"data:text/plain;base64,aGVs bG8=", @"data:text/plain;base64,aGVs%0AbG8=",
                                 @"data:text/plain;base64,a", @"data:text/plain;base64,!!!!", @"data:text/plain;base64,aGVsbG8=====", @"data:text/plain;base64,", @"data:text/plain;base64", @"data:text/plain", @"data:", @"data:,", @"data:text/plain;BASE64,aGVsbG8=", @"data:text/plain; base64,aGVsbG8=",
                                 @"data:image/png;name=x;base64,aGVsbG8=", @"data:nonsense,hello", @"data:text/plain,hello#part", @"data://host/text/plain,hello", @"DATA:,hello",
                                 @"nothing://host/x", @"file:///no/such/file", @"file:///usr", @"file:///etc/shells", @"about:blank", @"http://", @"http:///x", @"mailto:a@b.c", @"ftp://127.0.0.1:1/x", @"http://127.0.0.1:1/", @"https://127.0.0.1:1/", @"relative/path", @""]) {
            __block BOOL done = NO;
            NSURL *url = [NSURL URLWithString: text];
            if (!url) { printf("%s | no URL\n", text.UTF8String); continue; }
            @try {
                [[NSURLSession.sharedSession dataTaskWithURL: url completionHandler: ^(NSData *d, NSURLResponse *r, NSError *e) {
                    printf("%s | ", text.UTF8String);
                    if (e) printf("error %s %ld \"%s\"", e.domain.UTF8String, (long)e.code, e.localizedDescription.UTF8String);
                    if (r) printf("%s type %s, text encoding %s, length %lld, %lu bytes \"%s\"", NSStringFromClass([r class]).UTF8String, r.MIMEType.UTF8String ?: "nil", r.textEncodingName.UTF8String ?: "nil", r.expectedContentLength, (unsigned long)d.length,
                                  d.length < 40 ? [[[NSString alloc] initWithData: d encoding: NSUTF8StringEncoding] stringByReplacingOccurrencesOfString: @"\n" withString: @" "].UTF8String : "");
                    printf("\n"); done = YES;
                }] resume];
            } @catch (NSException *x) { printf("%s | raises %s: %s\n", text.UTF8String, x.name.UTF8String, x.reason.UTF8String); done = YES; }
            NSDate *end = [NSDate dateWithTimeIntervalSinceNow: 5];
            while (!done && end.timeIntervalSinceNow > 0) [[NSRunLoop currentRunLoop] runUntilDate: [NSDate dateWithTimeIntervalSinceNow: 0.02]];
            if (!done) printf("%s | no answer within 5 s\n", text.UTF8String);
        }
    }
    return 0;
}
