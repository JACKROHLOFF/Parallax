// Does a Spotlight search start and say when it is done? It may find nothing: what counts is that the app isn't left waiting.
// clang -fobjc-arc -framework Foundation metadata-query-finishes.m -o t && ./t
// Exit 0: started, finished, and results is a list. 1: not.
#import <Foundation/Foundation.h>

int main(void) {
    @autoreleasepool {
        __block int done = 0;
        NSMetadataQuery *q = [NSMetadataQuery new];
        q.predicate = [NSPredicate predicateWithFormat:@"kMDItemContentType == 'com.apple.application-bundle'"];
        [NSNotificationCenter.defaultCenter addObserverForName:NSMetadataQueryDidFinishGatheringNotification object:q queue:nil usingBlock:^(NSNotification *n) { done++; }];
        BOOL began = [q startQuery];
        NSDate *end = [NSDate dateWithTimeIntervalSinceNow:20];
        while (!done && end.timeIntervalSinceNow > 0) [NSRunLoop.currentRunLoop runUntilDate:[NSDate dateWithTimeIntervalSinceNow:0.05]];
        printf("%s startQuery: %d\n%s finished: %d\n%s results: %s\n", began ? "ok" : "FAIL", began, done ? "ok" : "FAIL", done, q.results ? "ok" : "FAIL", q.results ? "a list" : "nil");
        return !(began && done && q.results);
    }
}
