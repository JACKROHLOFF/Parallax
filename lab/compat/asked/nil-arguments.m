// What do AppKit's methods do with nil where an object is expected, and does a very long text go through RTF? Every question runs in a process of its own: ./nil-arguments, needs no window.
#import <AppKit/AppKit.h>
#include <spawn.h>
#include <sys/wait.h>
extern char **environ;
static id none;
typedef id (^Q)(void);
#define ASK(NAME, ...) @NAME, ^id { __VA_ARGS__ }
static NSArray *questions(void) { return @[
 ASK("bezier appendBezierPath: nil", NSBezierPath *p = [NSBezierPath bezierPath]; [p moveToPoint:NSZeroPoint]; [p appendBezierPath:none]; return @(p.elementCount);),
 ASK("bezier appendBezierPathWithPoints 0", NSBezierPath *p = [NSBezierPath bezierPath]; [p appendBezierPathWithPoints:NULL count:0]; return @(p.elementCount);),
 ASK("paragraph setParagraphStyle: nil", NSMutableParagraphStyle *p = [NSMutableParagraphStyle new]; p.lineSpacing = 5; [p setParagraphStyle:none]; return @(p.lineSpacing);),
 ASK("text view setString: nil", NSTextView *t = [[NSTextView alloc] initWithFrame:NSMakeRect(0, 0, 100, 100)]; t.string = @"abc"; [t setString:none]; return t.string;),
 ASK("text field setStringValue: nil", NSTextField *t = [NSTextField new]; t.stringValue = @"abc"; [t setStringValue:none]; return t.stringValue;),
 ASK("text view insertText: nil", NSTextView *t = [[NSTextView alloc] initWithFrame:NSMakeRect(0, 0, 100, 100)]; t.string = @"abc"; [t insertText:none replacementRange:NSMakeRange(0, 1)]; return t.string;),
 ASK("text view replaceCharacters nil", NSTextView *t = [[NSTextView alloc] initWithFrame:NSMakeRect(0, 0, 100, 100)]; t.string = @"abc"; [t replaceCharactersInRange:NSMakeRange(0, 1) withString:none]; return t.string;),
 ASK("compression optionsByAddingOptions: nil", return [NSUserInterfaceCompressionOptions.hideTextOption optionsByAddingOptions:none].description;),
 ASK("compression optionsByRemovingOptions: nil", return @([[NSUserInterfaceCompressionOptions.hideTextOption optionsByRemovingOptions:none] isEqual:NSUserInterfaceCompressionOptions.hideTextOption]);),
 ASK("compression containsOptions: nil", return @([NSUserInterfaceCompressionOptions.hideTextOption containsOptions:none]);),
 ASK("compression intersectsOptions: nil", return @([NSUserInterfaceCompressionOptions.hideTextOption intersectsOptions:none]);),
 ASK("colour colorWithCIColor: nil", return [NSColor colorWithCIColor:none];),
 ASK("colour colorWithCGColor: NULL", return [NSColor colorWithCGColor:NULL];),
 ASK("colour colorWithPatternImage: nil", return [NSColor colorWithPatternImage:none];),
 ASK("colour colorNamed: nil", return [NSColor colorNamed:none];),
 ASK("image imageNamed: nil", return [NSImage imageNamed:none];),
 ASK("image addRepresentation: nil", NSImage *i = [[NSImage alloc] initWithSize:NSMakeSize(4, 4)]; [i addRepresentation:none]; return @(i.representations.count);),
 ASK("view addSubview: nil", NSView *v = [NSView new]; [v addSubview:none]; return @(v.subviews.count);),
 ASK("view setSubviews: nil", NSView *v = [NSView new]; [v addSubview:[NSView new]]; [v setSubviews:none]; return @(v.subviews.count);),
 ASK("view addTrackingArea: nil", NSView *v = [NSView new]; [v addTrackingArea:none]; return @(v.trackingAreas.count);),
 ASK("view addConstraint: nil", NSView *v = [NSView new]; [v addConstraint:none]; return @(v.constraints.count);),
 ASK("view addConstraints: nil", NSView *v = [NSView new]; [v addConstraints:none]; return @(v.constraints.count);),
 ASK("view addGestureRecognizer: nil", NSView *v = [NSView new]; [v addGestureRecognizer:none]; return @(v.gestureRecognizers.count);),
 ASK("stack addArrangedSubview: nil", NSStackView *v = [NSStackView new]; [v addArrangedSubview:none]; return @(v.arrangedSubviews.count);),
 ASK("split insertArrangedSubview nil", NSSplitView *v = [NSSplitView new]; [v insertArrangedSubview:none atIndex:0]; return @(v.arrangedSubviews.count);),
 ASK("menu addItem: nil", NSMenu *m = [NSMenu new]; [m addItem:none]; return @(m.numberOfItems);),
 ASK("menu removeItem: nil", NSMenu *m = [NSMenu new]; [m removeItem:none]; return @(m.numberOfItems);),
 ASK("menu item title nil", NSMenuItem *i = [NSMenuItem new]; [i setTitle:none]; return i.title;),
 ASK("menu item initWithTitle: nil", NSMenuItem *i = [[NSMenuItem alloc] initWithTitle:none action:NULL keyEquivalent:none]; return i.title;),
 ASK("menu addItemWithTitle: nil", NSMenu *m = [NSMenu new]; return [m addItemWithTitle:none action:NULL keyEquivalent:@""].title;),
 ASK("button setTitle: nil", NSButton *b = [NSButton new]; [b setTitle:none]; return b.title;),
 ASK("button setAttributedTitle: nil", NSButton *b = [NSButton new]; [b setAttributedTitle:none]; return b.title;),
 ASK("pop-up addItemWithTitle: nil", NSPopUpButton *b = [NSPopUpButton new]; [b addItemWithTitle:none]; return @(b.numberOfItems);),
 ASK("pop-up addItemsWithTitles: nil", NSPopUpButton *b = [NSPopUpButton new]; [b addItemsWithTitles:none]; return @(b.numberOfItems);),
 ASK("combo addItemWithObjectValue: nil", NSComboBox *b = [NSComboBox new]; [b addItemWithObjectValue:none]; return @(b.numberOfItems);),
 ASK("pasteboard writeObjects: nil", return @([[NSPasteboard pasteboardWithUniqueName] writeObjects:none]);),
 ASK("pasteboard setString: nil", NSPasteboard *p = [NSPasteboard pasteboardWithUniqueName]; [p clearContents]; return @([p setString:none forType:NSPasteboardTypeString]);),
 ASK("pasteboard declareTypes: nil", return @([[NSPasteboard pasteboardWithUniqueName] declareTypes:none owner:nil] > 0);),
 ASK("table addTableColumn: nil", NSTableView *t = [NSTableView new]; [t addTableColumn:none]; return @(t.numberOfColumns);),
 ASK("table removeTableColumn: nil", NSTableView *t = [NSTableView new]; [t removeTableColumn:none]; return @(t.numberOfColumns);),
 ASK("table selectRowIndexes: nil", NSTableView *t = [NSTableView new]; [t selectRowIndexes:none byExtendingSelection:NO]; return @(t.selectedRow);),
 ASK("table reloadDataForRowIndexes: nil", NSTableView *t = [NSTableView new]; [t reloadDataForRowIndexes:none columnIndexes:none]; return @1;),
 ASK("tab view addTabViewItem: nil", NSTabView *t = [NSTabView new]; [t addTabViewItem:none]; return @(t.numberOfTabViewItems);),
 ASK("toolbar delegate nil, insert nil", NSToolbar *t = [[NSToolbar alloc] initWithIdentifier:@"x"]; [t insertItemWithItemIdentifier:none atIndex:0]; return @(t.items.count);),
 ASK("font fontWithName: nil", return [NSFont fontWithName:none size:12];),
 ASK("font fontWithDescriptor: nil", return [NSFont fontWithDescriptor:none size:12];),
 ASK("workspace openURL: nil", return @([NSWorkspace.sharedWorkspace openURL:none]);),
 ASK("workspace iconForFile: nil", return @([NSWorkspace.sharedWorkspace iconForFile:none] != nil);),
 ASK("text storage replaceCharacters nil", NSTextStorage *t = [[NSTextStorage alloc] initWithString:@"abc"]; [t replaceCharactersInRange:NSMakeRange(0, 1) withString:none]; return t.string;),
 ASK("text storage setAttributedString: nil", NSTextStorage *t = [[NSTextStorage alloc] initWithString:@"abc"]; [t setAttributedString:none]; return t.string;),
 ASK("layout manager addTextContainer: nil", NSLayoutManager *t = [NSLayoutManager new]; [t addTextContainer:none]; return @(t.textContainers.count);),
 ASK("RTF of 3000000 characters", NSString *s = [@"" stringByPaddingToLength:3000000 withString:@"word\u00e9 " startingAtIndex:0]; NSData *d = [[[NSAttributedString alloc] initWithString:s] RTFFromRange:NSMakeRange(0, s.length) documentAttributes:@{}]; return @([[NSAttributedString alloc] initWithRTF:d documentAttributes:NULL].length);),
]; }
int main(int c, char **v) { @autoreleasepool {
    [NSApplication sharedApplication]; NSArray *all = questions(); setvbuf(stdout, NULL, _IOLBF, 0);
    if (c > 1) { int n = atoi(v[1]); id a; @try { a = ((Q)all[n * 2 + 1])(); a = a ? [[a description] stringByReplacingOccurrencesOfString:@"\n" withString:@" "] : @"nil"; } @catch (NSException *e) { a = [NSString stringWithFormat:@"raises %@: %@", e.name, e.reason]; } printf("%s\n", [a UTF8String]); _exit(0); }
    printf("%s\n", [@"macOS " stringByAppendingString:NSProcessInfo.processInfo.operatingSystemVersionString].UTF8String);
    for (unsigned i = 0; i < all.count / 2; i++) {
        char n[9]; snprintf(n, 9, "%u", i); int p[2]; pipe(p); posix_spawn_file_actions_t f; posix_spawn_file_actions_init(&f); posix_spawn_file_actions_adddup2(&f, p[1], 1); posix_spawn_file_actions_addopen(&f, 2, "/dev/null", 1, 0); posix_spawn_file_actions_addclose(&f, p[0]);
        char *a[] = {v[0], n, NULL}; pid_t k; int s = 0; posix_spawn(&k, v[0], &f, NULL, a, environ); close(p[1]); char b[2000]; long g = 0, r; while (g < 1999 && (r = read(p[0], b + g, 1999 - g)) > 0) g += r; b[g] = 0; close(p[0]); waitpid(k, &s, 0);
        if (g && b[g - 1] == '\n') b[g - 1] = 0; printf("%s: %s", [all[i * 2] UTF8String], b); if (WIFSIGNALED(s)) printf("ended by signal %d", WTERMSIG(s)); printf("\n"); }
} }
