// copy-between-programs.m: a person copies in one program and pastes in another: styled text, a picture, files, a cell with tabs. Two starts of the same program share one pasteboard of the test's own, so the person's clipboard stays as it is.
//   clang -o t copy-between-programs.m -framework Cocoa && ./t
#include "person.h"
#define BOARD @"com.example.fmf-board"
static NSString *say(NSPasteboard *p, const char *what) {
  if (!strcmp(what, "styled")) { NSTextView *t = [[NSTextView alloc] initWithFrame: NSMakeRect(0, 0, 100, 100)]; [t setRichText: YES]; [t readSelectionFromPasteboard: p]; NSFont *f = [[t string] length] > 4 ? [[t textStorage] attribute: NSFontAttributeName atIndex: 4 effectiveRange: NULL] : nil; return [NSString stringWithFormat: @"%@ %d", [t string], (int)([[NSFontManager sharedFontManager] traitsOfFont: f] & NSBoldFontMask) != 0]; }
  if (!strcmp(what, "plain")) return [p stringForType: NSPasteboardTypeString];
  if (!strcmp(what, "picture")) { NSImage *i = [[p readObjectsForClasses: @[[NSImage class]] options: nil] lastObject]; return NSStringFromSize([i size]); }
  if (!strcmp(what, "files")) { NSMutableArray *a = [NSMutableArray array]; for (NSURL *u in [p readObjectsForClasses: @[[NSURL class]] options: @{NSPasteboardURLReadingFileURLsOnlyKey: @YES}]) [a addObject: [u lastPathComponent]]; return [a componentsJoinedByString: @"|"]; }
  return @"?";
}
int main(int argc, char **argv) { @autoreleasepool {
  [NSApplication sharedApplication]; NSPasteboard *p = [NSPasteboard pasteboardWithName: BOARD]; if (argc > 1) { printf("%s", [say(p, argv[1]) UTF8String] ?: "nothing"); return 0; }
  NSString *(^other)(NSString *) = ^(NSString *what) { NSTask *t = [NSTask new]; NSPipe *o = [NSPipe pipe]; [t setLaunchPath: [[NSBundle mainBundle] executablePath] ?: @(argv[0])]; [t setArguments: @[what]]; [t setStandardOutput: o]; @try { [t launch]; } @catch (NSException *e) { return [e reason]; } return (NSString *)[[[NSString alloc] initWithData: [[o fileHandleForReading] readDataToEndOfFile] encoding: NSUTF8StringEncoding] autorelease]; };
  Desk *d = [Desk desk]; NSTextView *t = [d textWithUndo: YES]; [t setRichText: YES]; [t setString: @"one two é"]; [[t textStorage] addAttribute: NSFontAttributeName value: [NSFont fontWithName: @"Helvetica-Bold" size: 14] range: NSMakeRange(4, 3)]; [t selectAll: nil]; [p clearContents]; [t writeSelectionToPasteboard: p types: [t writablePasteboardTypes]];
  is("styled text here", say(p, "styled"), @"one two é 1"); is("styled text in another program", other(@"styled"), @"one two é 1"); is("as plain text", other(@"plain"), @"one two é");
  NSBitmapImageRep *r = [[NSBitmapImageRep alloc] initWithBitmapDataPlanes: NULL pixelsWide: 20 pixelsHigh: 10 bitsPerSample: 8 samplesPerPixel: 4 hasAlpha: YES isPlanar: NO colorSpaceName: NSDeviceRGBColorSpace bytesPerRow: 80 bitsPerPixel: 32]; memset([r bitmapData], 200, 800); NSImage *i = [[NSImage alloc] initWithSize: NSMakeSize(20, 10)]; [i addRepresentation: r]; [p clearContents]; [p writeObjects: @[i]]; is("a picture", other(@"picture"), @"{20, 10}");
  [p clearContents]; [p writeObjects: @[[NSURL fileURLWithPath: @"/tmp/a b.txt"], [NSURL fileURLWithPath: @"/tmp/é.txt"]]]; is("two files", other(@"files"), @"a b.txt|é.txt"); [p clearContents]; [p setString: @"new" forType: NSPasteboardTypeString]; is("the last copy counts", other(@"plain"), @"new"); is("and no old picture is left", other(@"picture"), @"{0, 0}"); [p releaseGlobally];
} return finish(); }
