// files-untitled-autosave.m: a document that was never saved is kept in a file of its own, so that a crash doesn't lose it.
//   clang -o t files-untitled-autosave.m -framework Cocoa && ./t
#include "check.h"
#import <Cocoa/Cocoa.h>
static int written; static NSUInteger how = 99;
@interface Note : NSDocument @end
@implementation Note
+ (BOOL) autosavesInPlace { return YES; }
+ (NSArray *) readableTypes { return @[@"public.plain-text"]; }
+ (NSArray *) writableTypes { return @[@"public.plain-text"]; }
+ (BOOL) isNativeType: (NSString *) type { return YES; }
- (NSArray *) writableTypesForSaveOperation: (NSSaveOperationType) operation { return @[@"public.plain-text"]; }
- (NSString *) fileNameExtensionForType: (NSString *) type saveOperation: (NSSaveOperationType) operation { return @"txt"; }
- (NSData *) dataOfType: (NSString *) type error: (NSError **) error { written++; return [@"unsaved work" dataUsingEncoding: NSUTF8StringEncoding]; }
- (BOOL) writeSafelyToURL: (NSURL *) url ofType: (NSString *) type forSaveOperation: (NSSaveOperationType) operation error: (NSError **) error { how = operation; return [super writeSafelyToURL: url ofType: type forSaveOperation: operation error: error]; }
@end
int main(void) {
  @autoreleasepool {
    [NSApplication sharedApplication]; [NSApp finishLaunching];
    [[NSDocumentController sharedDocumentController] setAutosavingDelay: 0.3];
    Note *note = [Note new]; [note setFileType: @"public.plain-text"]; [[NSDocumentController sharedDocumentController] addDocument: note];
    [note updateChangeCount: NSChangeDone];
    waitFor(5, ^BOOL { return [note autosavedContentsFileURL] != nil; });
    NSURL *kept = [note autosavedContentsFileURL]; NSString *text = kept ? [NSString stringWithContentsOfURL: kept encoding: NSUTF8StringEncoding error: NULL] : nil;
    expect(written > 0, "the document is asked for its text", "never asked");
    expect(kept != nil, "there is a file that keeps it", "autosavedContentsFileURL is nil");
    expect([text isEqual: @"unsaved work"], "the file holds the text", "got %s", text ? [text UTF8String] : "nothing");
    expect([note fileURL] == nil || how == NSAutosaveElsewhereOperation || how == NSAutosaveAsOperation, "it was not saved as the person's own file by surprise", "operation %lu", (unsigned long)how);
    printf("note operation %lu\n", (unsigned long)how);
    if (kept) [[NSFileManager defaultManager] removeItemAtURL: kept error: NULL];
  }
  return finish();
}
