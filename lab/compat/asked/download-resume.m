// How downloads stop and go on: what the delegate hears, in which order, the resume data's keys and what the server is asked for. Sessions of three kinds (default, ephemeral, background) in a program without a bundle;
// the server is in the program: /file has a tag and takes ranges, /dated only a date, /plain neither. Source of the case: the package "downloads" (nsurlsession-download-resume.m).
// Build: xcrun clang -w -framework Foundation download-resume.m
#import <Foundation/Foundation.h>
#include <arpa/inet.h>
#include <pthread.h>
#include <stdio.h>
#include <sys/socket.h>
#include <sys/stat.h>
#include <unistd.h>
enum { SIZE = 4 << 20 };
static int port; static volatile int slow = 1; static const char *volatile tag = "\"one\"";
static NSMutableArray *asked;
static void *serve(void *arg) {
    int s = (int)(long)arg; char head[8192]; int n = 0, r;
    while (n < sizeof head - 1 && (r = read(s, head + n, sizeof head - 1 - n)) > 0) { n += r; head[n] = 0; if (strstr(head, "\r\n\r\n")) break; }
    head[n] = 0; if (!n) { close(s); return NULL; }
    @autoreleasepool {
        NSMutableArray *lines = [NSMutableArray array];
        for (NSString *l in [@(head) componentsSeparatedByString: @"\r\n"]) if ([l hasPrefix: @"GET"] || [l.lowercaseString hasPrefix: @"range"] || [l.lowercaseString hasPrefix: @"if-"]) [lines addObject: l];
        @synchronized(asked) { [asked addObject: [lines componentsJoinedByString: @" | "]]; }
        long start = 0; int plain = strstr(head, "GET /plain") != NULL, dated = strstr(head, "GET /dated") != NULL;
        char *range = strcasestr(head, "\r\nRange: bytes="), *same = strcasestr(head, "\r\nIf-Range: ");
        const char *mark = dated ? "Wed, 01 Jul 2026 10:00:00 GMT" : (char *)tag;
        if (range && !plain && (!same || !strncmp(same + 12, mark, strlen(mark)))) start = atol(range + 15);
        NSString *known = plain ? @"" : dated ? [NSString stringWithFormat: @"Last-Modified: %s\r\nAccept-Ranges: bytes\r\n", mark] : [NSString stringWithFormat: @"ETag: %s\r\nAccept-Ranges: bytes\r\n", mark];
        NSString *out = start ? [NSString stringWithFormat: @"HTTP/1.1 206 Partial Content\r\nContent-Length: %ld\r\nContent-Range: bytes %ld-%d/%d\r\n%@Connection: close\r\n\r\n", SIZE - start, start, SIZE - 1, SIZE, known]
                              : [NSString stringWithFormat: @"HTTP/1.1 200 OK\r\nContent-Length: %d\r\n%@Connection: close\r\n\r\n", SIZE, known];
        write(s, out.UTF8String, strlen(out.UTF8String));
        char block[16384]; memset(block, 'x', sizeof block);
        for (long i = start; i < SIZE;) { long k = MIN(SIZE - i, (long)sizeof block); if (send(s, block, k, 0) <= 0) break; i += k; if (slow) usleep(4000); }
    }
    close(s); return NULL;
}
static void *listening(void *arg) { for (;;) { int s = accept((int)(long)arg, NULL, NULL), one = 1; setsockopt(s, SOL_SOCKET, SO_NOSIGPIPE, &one, sizeof one); pthread_t t; pthread_create(&t, NULL, serve, (void *)(long)s); pthread_detach(t); } }
@interface Watcher : NSObject <NSURLSessionDownloadDelegate> { @public NSMutableArray *heard; int64_t written, first; BOOL done; NSError *error; } @end
@implementation Watcher
- (id)init { heard = [NSMutableArray new]; first = -1; return self; }
- (void)URLSession:(NSURLSession *)s downloadTask:(NSURLSessionDownloadTask *)t didWriteData:(int64_t)w totalBytesWritten:(int64_t)a totalBytesExpectedToWrite:(int64_t)e {
    if (first < 0) { first = a - w; [heard addObject: [NSString stringWithFormat: @"first part begins at %s, whole %lld", a - w ? "where it stopped" : "0", e]]; } written = a; }
- (void)URLSession:(NSURLSession *)s downloadTask:(NSURLSessionDownloadTask *)t didResumeAtOffset:(int64_t)o expectedTotalBytes:(int64_t)e { [heard addObject: [NSString stringWithFormat: @"resumed at %s, whole %lld", o ? "an offset" : "0", e]]; }
- (void)URLSession:(NSURLSession *)s downloadTask:(NSURLSessionDownloadTask *)t didFinishDownloadingToURL:(NSURL *)u { struct stat q; [heard addObject: [NSString stringWithFormat: @"finished: file of %lld", stat(u.path.fileSystemRepresentation, &q) ? -1 : (long long)q.st_size]]; }
- (void)URLSession:(NSURLSession *)s task:(NSURLSessionTask *)t didCompleteWithError:(NSError *)e { error = [e retain]; done = YES; [heard addObject: e ? [NSString stringWithFormat: @"completed: %@ %ld, keys %@", e.domain, (long)e.code, [[e.userInfo.allKeys sortedArrayUsingSelector: @selector(compare:)] componentsJoinedByString: @" "]] : @"completed"]; }
- (void)URLSession:(NSURLSession *)s didBecomeInvalidWithError:(NSError *)e { [heard addObject: @"session invalid"]; }
@end
static BOOL until(double seconds, BOOL (^holds)(void)) { NSDate *end = [NSDate dateWithTimeIntervalSinceNow: seconds]; while (!holds() && end.timeIntervalSinceNow > 0) [[NSRunLoop currentRunLoop] runUntilDate: [NSDate dateWithTimeIntervalSinceNow: 0.01]]; return holds(); }
static NSString *requests(void) { @synchronized(asked) { NSString *s = asked.count ? [asked componentsJoinedByString: @"  //  "] : @"nothing"; [asked removeAllObjects]; return s; } }
static void one(NSString *kind, NSString *file, BOOL changed, BOOL sameSession) {
    printf("== %s session, /%s%s, %s\n", kind.UTF8String, file.UTF8String, changed ? ", changed meanwhile" : "", sameSession ? "the same session goes on" : "a second session goes on");
    NSURLSessionConfiguration *(^make)(void) = ^{ return [kind isEqual: @"background"] ? [NSURLSessionConfiguration backgroundSessionConfigurationWithIdentifier: [NSString stringWithFormat: @"org.example.%@", NSUUID.UUID.UUIDString]] : [kind isEqual: @"ephemeral"] ? NSURLSessionConfiguration.ephemeralSessionConfiguration : NSURLSessionConfiguration.defaultSessionConfiguration; };
    tag = "\"one\""; slow = 1; requests();
    Watcher *w = [Watcher new]; NSURLSession *session = [NSURLSession sessionWithConfiguration: make() delegate: w delegateQueue: NSOperationQueue.mainQueue];
    NSURLSessionDownloadTask *task = [session downloadTaskWithURL: [NSURL URLWithString: [NSString stringWithFormat: @"http://127.0.0.1:%d/%@", port, file]]];
    [task resume];
    if (!until(8, ^{ return (BOOL)(w->written > 300000); })) printf("   no data within 8 s, state %ld, heard: %s\n", (long)task.state, [w->heard componentsJoinedByString: @"; "].UTF8String);
    __block NSData *data = nil; __block BOOL answered = NO; __block NSUInteger before = 0;
    [task cancelByProducingResumeData: ^(NSData *d) { data = [d retain]; answered = YES; before = w->heard.count; }];
    BOOL both = until(5, ^{ return (BOOL)(answered && w->done); });
    printf("   stopped: handler called %d, delegate told %d%s\n   asked: %s\n   heard: %s\n", answered, w->done, both ? before < w->heard.count ? ", the handler first" : ", the delegate first" : "", requests().UTF8String, [w->heard componentsJoinedByString: @"; "].UTF8String);
    if (!data) { printf("   no resume data; the error has %s\n", w->error.userInfo[NSURLSessionDownloadTaskResumeData] ? "some" : "none"); [session invalidateAndCancel]; return; }
    id list = [NSPropertyListSerialization propertyListWithData: data options: 0 format: NULL error: NULL];
    id top = [list isKindOfClass: [NSDictionary class]] ? [list objectForKey: @"$objects"] ? [[list objectForKey: @"$objects"] count] > 1 ? [[[list objectForKey: @"$objects"] objectAtIndex: 1] objectForKey: @"NS.keys"] ? @"an archive" : @"an archive of something else" : nil : [[list allKeys] sortedArrayUsingSelector: @selector(compare:)] : @"no property list";
    if ([list objectForKey: @"$objects"]) { NSDictionary *d = [NSKeyedUnarchiver unarchivedObjectOfClasses: [NSSet setWithObjects: [NSDictionary class], [NSString class], [NSNumber class], [NSData class], [NSURL class], [NSURLRequest class], nil] fromData: data error: NULL]; top = d ? [[d allKeys] sortedArrayUsingSelector: @selector(compare:)] : top; }
    printf("   resume data: %s; the same in the error: %d\n", [[top isKindOfClass: [NSArray class]] ? [top componentsJoinedByString: @" "] : top UTF8String], [w->error.userInfo[NSURLSessionDownloadTaskResumeData] isEqual: data]);
    if (changed) tag = "\"two\""; slow = 0;
    Watcher *again = sameSession ? w : [Watcher new]; if (sameSession) { [w->heard removeAllObjects]; w->done = NO; w->first = -1; }
    NSURLSession *second = sameSession ? session : [NSURLSession sessionWithConfiguration: make() delegate: again delegateQueue: NSOperationQueue.mainQueue];
    NSURLSessionDownloadTask *rest = [second downloadTaskWithResumeData: data];
    printf("   the new task: request %s, received %lld of %lld\n", rest.originalRequest.URL.path.UTF8String ?: "nil", rest.countOfBytesReceived, rest.countOfBytesExpectedToReceive);
    [rest resume]; until(8, ^{ return again->done; });
    printf("   asked: %s\n   heard: %s\n   counts: received %lld of %lld\n", requests().UTF8String, [again->heard componentsJoinedByString: @"; "].UTF8String, rest.countOfBytesReceived, rest.countOfBytesExpectedToReceive);
    [session invalidateAndCancel]; [second invalidateAndCancel];
}
int main(int argc, char **argv) {
    @autoreleasepool {
        setvbuf(stdout, NULL, _IOLBF, 0); asked = [NSMutableArray new];
        printf("macOS %s\n", NSProcessInfo.processInfo.operatingSystemVersionString.UTF8String);
        int l = socket(AF_INET, SOCK_STREAM, 0); struct sockaddr_in a = {.sin_family = AF_INET, .sin_addr.s_addr = htonl(INADDR_LOOPBACK)}; socklen_t len = sizeof a;
        bind(l, (struct sockaddr *)&a, sizeof a); listen(l, 8); getsockname(l, (struct sockaddr *)&a, &len); port = ntohs(a.sin_port);
        pthread_t t; pthread_create(&t, NULL, listening, (void *)(long)l);
        for (NSString *kind in @[@"default", @"ephemeral", @"background"]) for (NSString *file in @[@"file", @"dated", @"plain"]) one(kind, file, NO, NO);
        one(@"default", @"file", YES, NO); one(@"default", @"file", NO, YES); one(@"background", @"file", NO, YES);
    }
    return 0;
}
