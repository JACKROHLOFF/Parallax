// files-search.m: a Spotlight search begins, and tells its end, also when nothing is found. Apple's page on NSMetadataQuery: startQuery, NSMetadataQueryDidFinishGatheringNotification; MDQuery.h: MDQueryExecute.
// Whether files are found depends on the index, so only that the search runs is judged. clang -framework Foundation -framework CoreServices files-search.m
#import <CoreServices/CoreServices.h>
#include "check.h"
int main(void) { @autoreleasepool {
  NSMetadataQuery *q = [NSMetadataQuery new]; __block int over = 0; [q setPredicate: [NSPredicate predicateWithFormat: @"kMDItemFSName == 'no file has this name 7f3a'"]]; [q setSearchScopes: [NSArray arrayWithObject: NSHomeDirectory()]];
  expect([q predicate] != nil, "the question is kept", "nil"); expect([[q searchScopes] count] == 1, "and where to look", "%lu", (unsigned long) [[q searchScopes] count]);
  [[NSNotificationCenter defaultCenter] addObserverForName: NSMetadataQueryDidFinishGatheringNotification object: q queue: nil usingBlock: ^(NSNotification *n) { over++; }];
  BOOL began = [q startQuery]; expect(began, "a search begins", "NO"); expect(waitFor(12, ^{ return (BOOL) (over > 0); }), "its end is told", "not in 12 s"); expect([q resultCount] == 0, "nothing found", "%lu", (unsigned long) [q resultCount]); [q stopQuery];
  MDQueryRef m = MDQueryCreate(NULL, CFSTR("kMDItemFSName == 'no file has this name 7f3a'"), NULL, NULL); expect(m != NULL, "an MDQuery is made", "NULL"); if (m) { Boolean ran = MDQueryExecute(m, kMDQuerySynchronous); expect(ran, "and runs", "false"); }
  return finish();
} }
