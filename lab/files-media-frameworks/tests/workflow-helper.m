// workflow-helper.m: what an app does with a helper program and its settings: start itself again as a helper, talk through pipes, see its settings and its messages, ask a server on this computer for JSON.
//   clang -o t workflow-helper.m -framework Foundation && ./t
#include "check.h"
#include <arpa/inet.h>
#include <pthread.h>
#include <sys/socket.h>
#define SUITE @"com.example.fmf-helper"
static void *serve(void *arg) { // answers one request with JSON, gzip aside, and closes
  int l = *(int *)arg, s = accept(l, NULL, NULL); char b[4096]; ssize_t n = read(s, b, sizeof b - 1); if (n > 0) b[n] = 0;
  const char *body = n > 0 && strstr(b, "X-Fmf: yes") && strstr(b, "\"ask\"") ? "{\"answer\":[1,2.5,\"\\u00e9\",null,true]}" : "{\"answer\":\"no\"}"; char out[512];
  int m = snprintf(out, sizeof out, "HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nContent-Length: %zu\r\nConnection: close\r\n\r\n%s", strlen(body), body); write(s, out, m); close(s); return NULL;
}
static int helper(void) {
  @autoreleasepool {
    NSUserDefaults *d = [[NSUserDefaults alloc] initWithSuiteName: SUITE]; NSData *in = [[NSFileHandle fileHandleWithStandardInput] readDataToEndOfFile];
    printf("%s|%s|%s\n", [[[[NSString alloc] initWithData: in encoding: NSUTF8StringEncoding] uppercaseString] UTF8String], [[d stringForKey: @"colour"] UTF8String] ?: "none", getenv("FMF") ?: "none"); fflush(stdout);
    [d setObject: @"from the helper" forKey: @"back"]; [d synchronize];
    [[NSDistributedNotificationCenter defaultCenter] postNotificationName: SUITE object: nil userInfo: @{@"n": @"7"} deliverImmediately: YES]; fprintf(stderr, "helper done\n");
  }
  return 3;
}
int main(int argc, char **argv) {
  if (argc > 1 && !strcmp(argv[1], "helper")) return helper();
  @autoreleasepool {
    NSUserDefaults *d = [[NSUserDefaults alloc] initWithSuiteName: SUITE]; [d removePersistentDomainForName: SUITE]; [d setObject: @"blue" forKey: @"colour"]; [d synchronize];
    __block NSString *told = nil; [[NSDistributedNotificationCenter defaultCenter] addObserverForName: SUITE object: nil queue: nil usingBlock: ^(NSNotification *n) { told = [[[n userInfo] objectForKey: @"n"] retain]; }];
    NSTask *t = [NSTask new]; NSPipe *in = [NSPipe pipe], *out = [NSPipe pipe], *err = [NSPipe pipe]; __block BOOL ended = NO;
    NSMutableDictionary *e = [[[[NSProcessInfo processInfo] environment] mutableCopy] autorelease]; [e setObject: @"passed on" forKey: @"FMF"];
    [t setLaunchPath: [[NSBundle mainBundle] executablePath] ?: [NSString stringWithUTF8String: argv[0]]]; [t setArguments: @[@"helper"]]; [t setEnvironment: e]; [t setStandardInput: in]; [t setStandardOutput: out]; [t setStandardError: err]; [t setTerminationHandler: ^(NSTask *x) { ended = YES; }];
    @try { [t launch]; } @catch (NSException *x) { expect(0, "the helper starts", "%s", [[x reason] UTF8String]); return finish(); }
    [[in fileHandleForWriting] writeData: [@"héllo" dataUsingEncoding: NSUTF8StringEncoding]]; [[in fileHandleForWriting] closeFile];
    NSString *said = [[[NSString alloc] initWithData: [[out fileHandleForReading] readDataToEndOfFile] encoding: NSUTF8StringEncoding] autorelease];
    expect([said isEqual: @"HÉLLO|blue|passed on\n"], "the helper reads its input, the settings and the environment", "got %s", [said UTF8String]);
    expect([[[[NSString alloc] initWithData: [[err fileHandleForReading] readDataToEndOfFile] encoding: NSUTF8StringEncoding] autorelease] hasPrefix: @"helper done"], "its complaints come apart", "not there");
    expect(waitFor(10, ^BOOL { return ended; }), "the app hears of its end", "nothing in 10 s"); if (ended) expect([t terminationStatus] == 3, "with its answer", "got %d, expected 3", [t terminationStatus]);
    expect(waitFor(5, ^BOOL { return told != nil; }) && [told isEqual: @"7"], "its message to every program arrives", "got %s", told ? [told UTF8String] : "nothing in 5 s");
    expect(waitFor(5, ^BOOL { [d synchronize]; return [[d stringForKey: @"back"] isEqual: @"from the helper"]; }), "the app sees the setting that the helper changed", "got %s", [[d stringForKey: @"back"] UTF8String] ?: "none"); [d removePersistentDomainForName: SUITE];

    int l = socket(AF_INET, SOCK_STREAM, 0); struct sockaddr_in a = {0}; a.sin_family = AF_INET; a.sin_addr.s_addr = htonl(INADDR_LOOPBACK); socklen_t size = sizeof a; bind(l, (void *)&a, size); listen(l, 1); getsockname(l, (void *)&a, &size); pthread_t thread; pthread_create(&thread, NULL, serve, &l);
    NSMutableURLRequest *r = [NSMutableURLRequest requestWithURL: [NSURL URLWithString: [NSString stringWithFormat: @"http://127.0.0.1:%d/ask?q=%%C3%%A9", ntohs(a.sin_port)]]]; [r setHTTPMethod: @"POST"]; [r setValue: @"yes" forHTTPHeaderField: @"X-Fmf"]; [r setHTTPBody: [NSJSONSerialization dataWithJSONObject: @{@"ask": @1} options: 0 error: NULL]];
    __block BOOL over = NO; __block id answer = nil; __block NSString *wrong = nil;
    [[[NSURLSession sharedSession] dataTaskWithRequest: r completionHandler: ^(NSData *data, NSURLResponse *response, NSError *error) { answer = [[NSJSONSerialization JSONObjectWithData: data ?: [NSData data] options: 0 error: NULL] retain]; wrong = [[error description] retain]; over = YES; }] resume];
    expect(waitFor(10, ^BOOL { return over; }), "a server on this computer answers", "nothing in 10 s");
    expect([answer isEqual: @{@"answer": @[@1, @2.5, @"é", [NSNull null], @YES]}], "with the JSON it sent", "got %s", [[NSString stringWithFormat: @"%@ %@", answer, wrong] UTF8String]);
  }
  return finish();
}
