// How long the file of a finished download stays: after the completion handler or the delegate's method has returned; when it is moved away in there; where it lies and what it is called.
// Build: xcrun clang -w -framework Foundation download-file-lifetime.m
#import <Foundation/Foundation.h>
#include <arpa/inet.h>
#include <pthread.h>
#include <stdio.h>
#include <sys/socket.h>
#include <unistd.h>
static void *listening(void *arg) {
    for (;;) {
        int s = accept((int)(long)arg, NULL, NULL); char head[4096]; read(s, head, sizeof head);
        const char *out = "HTTP/1.1 200 OK\r\nContent-Length: 5\r\nContent-Disposition: attachment; filename=\"name.txt\"\r\nConnection: close\r\n\r\nhello"; write(s, out, strlen(out)); close(s);
    }
}
static NSString *place(NSURL *u) {
    NSString *p = u.path, *t = NSTemporaryDirectory().stringByStandardizingPath, *home = NSHomeDirectory();
    p = [p stringByReplacingOccurrencesOfString: @"/private/var/" withString: @"/var/"]; t = [t stringByReplacingOccurrencesOfString: @"/private/var/" withString: @"/var/"];
    p = [p stringByReplacingOccurrencesOfString: t withString: @"TEMPORARY"]; p = [p stringByReplacingOccurrencesOfString: home withString: @"HOME"];
    return [[NSRegularExpression regularExpressionWithPattern: @"[A-Za-z0-9]{6}(?=\\.tmp)|[0-9A-F]{8}-[0-9A-F-]{27}" options: 0 error: NULL] stringByReplacingMatchesInString: p options: 0 range: NSMakeRange(0, p.length) withTemplate: @"XXXXXX"];
}
static void watch(const char *what, NSURL *u) {
    NSDate *begin = [NSDate date]; double gone = -1;
    while (-begin.timeIntervalSinceNow < 6) { if (![[NSFileManager defaultManager] fileExistsAtPath: u.path]) { gone = -begin.timeIntervalSinceNow; break; } [[NSRunLoop currentRunLoop] runUntilDate: [NSDate dateWithTimeIntervalSinceNow: 0.005]]; }
    printf("%s | %s | %s\n", what, place(u).UTF8String, gone < 0 ? "still there after 6 s" : gone < 0.05 ? "gone at once" : [NSString stringWithFormat: @"gone after %.1f s", gone].UTF8String);
}
@interface Watcher : NSObject <NSURLSessionDownloadDelegate> { @public NSURL *was; BOOL done; } @end
@implementation Watcher
- (void)URLSession:(NSURLSession *)s downloadTask:(NSURLSessionDownloadTask *)t didFinishDownloadingToURL:(NSURL *)u { was = [u retain]; }
- (void)URLSession:(NSURLSession *)s task:(NSURLSessionTask *)t didCompleteWithError:(NSError *)e { done = YES; }
@end
int main(void) {
    @autoreleasepool {
        printf("macOS %s\n", NSProcessInfo.processInfo.operatingSystemVersionString.UTF8String);
        int l = socket(AF_INET, SOCK_STREAM, 0); struct sockaddr_in a = {.sin_family = AF_INET, .sin_addr.s_addr = htonl(INADDR_LOOPBACK)}; socklen_t len = sizeof a;
        bind(l, (struct sockaddr *)&a, sizeof a); listen(l, 8); getsockname(l, (struct sockaddr *)&a, &len);
        pthread_t t; pthread_create(&t, NULL, listening, (void *)(long)l);
        NSURL *url = [NSURL URLWithString: [NSString stringWithFormat: @"http://127.0.0.1:%d/file", ntohs(a.sin_port)]];
        for (NSString *kind in @[@"shared", @"default", @"ephemeral", @"background"]) {
            NSURLSessionConfiguration *c = [kind isEqual: @"ephemeral"] ? NSURLSessionConfiguration.ephemeralSessionConfiguration : [kind isEqual: @"background"] ? [NSURLSessionConfiguration backgroundSessionConfigurationWithIdentifier: @"org.example.lifetime"] : NSURLSessionConfiguration.defaultSessionConfiguration;
            if (![kind isEqual: @"background"]) {
                NSURLSession *s = [kind isEqual: @"shared"] ? NSURLSession.sharedSession : [NSURLSession sessionWithConfiguration: c];
                __block NSURL *u = nil; __block BOOL done = NO, there = NO;
                [[s downloadTaskWithURL: url completionHandler: ^(NSURL *f, NSURLResponse *r, NSError *e) { u = [f retain]; there = [[NSFileManager defaultManager] fileExistsAtPath: f.path]; done = YES; }] resume];
                while (!done) [[NSRunLoop currentRunLoop] runUntilDate: [NSDate dateWithTimeIntervalSinceNow: 0.005]];
                watch([NSString stringWithFormat: @"%@ session, completion handler (there inside of it: %d)", kind, there].UTF8String, u);
            }
            if ([kind isEqual: @"shared"]) continue;
            Watcher *w = [Watcher new]; NSURLSession *s = [NSURLSession sessionWithConfiguration: c delegate: w delegateQueue: NSOperationQueue.mainQueue];
            [[s downloadTaskWithURL: url] resume]; NSDate *end = [NSDate dateWithTimeIntervalSinceNow: 10];
            while (!w->done && end.timeIntervalSinceNow > 0) [[NSRunLoop currentRunLoop] runUntilDate: [NSDate dateWithTimeIntervalSinceNow: 0.005]];
            if (w->was) watch([NSString stringWithFormat: @"%@ session, delegate", kind].UTF8String, w->was); else printf("%s session, delegate | nothing came\n", kind.UTF8String);
        }
    }
    return 0;
}
