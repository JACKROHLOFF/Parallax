// workflow-document.m: what an editor does with a file: save it under coordination, replace it safely, hear of a change from outside, find it again after it moved, keep tags, put it in the Trash and take it back.
//   clang -o t workflow-document.m -framework Foundation -framework CoreServices && ./t
#include "check.h"
#import <CoreServices/CoreServices.h>
#include <sys/xattr.h>
@interface Presenter : NSObject <NSFilePresenter> { @public NSURL *url; NSOperationQueue *queue; int changed, moved, gaveUp; NSURL *movedTo; } @end
@implementation Presenter
- (NSURL *) presentedItemURL { return url; }
- (NSOperationQueue *) presentedItemOperationQueue { return queue; }
- (void) presentedItemDidChange { changed++; }
- (void) presentedItemDidMoveToURL: (NSURL *) to { moved++; movedTo = [to retain]; }
- (void) relinquishPresentedItemToWriter: (void (^)(void (^)(void))) writer { gaveUp++; writer(nil); }
@end
static int events; static char eventPath[1024];
static void heard(ConstFSEventStreamRef s, void *info, size_t n, void *paths, const FSEventStreamEventFlags *flags, const FSEventStreamEventId *ids) {
  for (size_t i = 0; i < n; i++) { events++; snprintf(eventPath, sizeof eventPath, "%s", ((char **)paths)[i]); }
}
static NSString *text(NSURL *u) { return [NSString stringWithContentsOfURL: u encoding: NSUTF8StringEncoding error: NULL]; }
int main(void) {
  @autoreleasepool {
    NSFileManager *files = [NSFileManager defaultManager]; NSError *error = nil;
    NSString *folder = [scratch() stringByResolvingSymlinksInPath]; NSURL *base = [NSURL fileURLWithPath: folder isDirectory: YES], *doc = [base URLByAppendingPathComponent: @"Letter é.txt"];

    FSEventStreamRef stream = FSEventStreamCreate(NULL, heard, NULL, (CFArrayRef)@[folder], kFSEventStreamEventIdSinceNow, 0.1, kFSEventStreamCreateFlagFileEvents | kFSEventStreamCreateFlagNoDefer);
    FSEventStreamScheduleWithRunLoop(stream, CFRunLoopGetCurrent(), kCFRunLoopDefaultMode); expect(FSEventStreamStart(stream), "a folder can be watched", "FSEventStreamStart answered NO");
    waitFor(0.5, ^BOOL { return NO; });

    expect([@"first" writeToURL: doc atomically: YES encoding: NSUTF8StringEncoding error: &error], "save", "%s", [[error description] UTF8String]);
    expect(waitFor(5, ^BOOL { return events > 0; }), "the watcher hears of the save", "nothing in 5 s");

    Presenter *p = [Presenter new]; p->url = [doc retain]; p->queue = [NSOperationQueue new]; [NSFileCoordinator addFilePresenter: p];
    NSFileCoordinator *c = [[NSFileCoordinator alloc] initWithFilePresenter: nil]; __block int inside = 0;
    [c coordinateWritingItemAtURL: doc options: 0 error: &error byAccessor: ^(NSURL *u) { inside++; [@"second" writeToURL: u atomically: YES encoding: NSUTF8StringEncoding error: NULL]; }];
    expect(inside == 1, "a coordinated save runs once", "got %d", inside);
    expect([text(doc) isEqual: @"second"], "and has saved", "got %s", [text(doc) UTF8String]);
    expect(waitFor(5, ^BOOL { return p->changed > 0; }), "the open document hears of it", "nothing in 5 s");
    expect(p->gaveUp > 0, "and was asked first", "never");

    const char tag[] = "fmf"; expect(setxattr([[doc path] fileSystemRepresentation], "com.example.fmf", tag, 3, 0, 0) == 0, "a mark on the file", "setxattr: %s", strerror(errno));
    NSURL *fresh = [files URLForDirectory: NSItemReplacementDirectory inDomain: NSUserDomainMask appropriateForURL: doc create: YES error: &error]; expect(fresh != nil, "a folder for the new version", "%s", [[error description] UTF8String]);
    if (fresh) {
      NSURL *next = [fresh URLByAppendingPathComponent: @"new"], *result = nil; [@"third" writeToURL: next atomically: NO encoding: NSUTF8StringEncoding error: NULL];
      expect([files replaceItemAtURL: doc withItemAtURL: next backupItemName: nil options: 0 resultingItemURL: &result error: &error], "a safe replacement", "%s", [[error description] UTF8String]);
      char held[8] = ""; ssize_t n = getxattr([[doc path] fileSystemRepresentation], "com.example.fmf", held, 8, 0, 0);
      expect([text(doc) isEqual: @"third"], "has the new text", "got %s", [text(doc) UTF8String]); expect(n == 3 && !memcmp(held, tag, 3), "and keeps the mark", "got %zd bytes", n);
    }

    NSData *bookmark = [doc bookmarkDataWithOptions: 0 includingResourceValuesForKeys: nil relativeToURL: nil error: &error]; expect(bookmark != nil, "a bookmark", "%s", [[error description] UTF8String]);
    NSURL *elsewhere = [base URLByAppendingPathComponent: @"Renamed.txt"];
    [c coordinateWritingItemAtURL: doc options: NSFileCoordinatorWritingForMoving writingItemAtURL: elsewhere options: NSFileCoordinatorWritingForReplacing error: &error byAccessor: ^(NSURL *from, NSURL *to) {
      if ([files moveItemAtURL: from toURL: to error: NULL]) [c itemAtURL: from didMoveToURL: to];
    }];
    expect(waitFor(5, ^BOOL { return p->moved > 0; }), "the open document hears that it moved", "nothing in 5 s");
    expect(!p->movedTo || [[[p->movedTo path] lastPathComponent] isEqual: @"Renamed.txt"], "and where to", "%s", [[p->movedTo path] UTF8String]);
    if (bookmark) {
      BOOL stale = NO; NSURL *found = [NSURL URLByResolvingBookmarkData: bookmark options: NSURLBookmarkResolutionWithoutUI relativeToURL: nil bookmarkDataIsStale: &stale error: &error];
      expect([[[found path] lastPathComponent] isEqual: @"Renamed.txt"], "the bookmark finds it under its new name", "got %s", found ? [[found path] UTF8String] : [[error description] UTF8String]);
    }
    [NSFileCoordinator removeFilePresenter: p];

    NSURL *trashed = nil; expect([files trashItemAtURL: elsewhere resultingItemURL: &trashed error: &error], "into the Trash", "%s", [[error description] UTF8String]);
    expect(trashed && [files fileExistsAtPath: [trashed path]] && ![files fileExistsAtPath: [elsewhere path]], "it lies there and not here", "%s", [[trashed path] UTF8String]);
    if (trashed) expect([files moveItemAtURL: trashed toURL: doc error: &error], "and back", "%s", [[error description] UTF8String]);

    FSEventStreamStop(stream); FSEventStreamInvalidate(stream); FSEventStreamRelease(stream); [files removeItemAtPath: folder error: NULL];
  }
  return finish();
}
