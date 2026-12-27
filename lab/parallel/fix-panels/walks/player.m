// player.m: plays a recorded walk through one of macOS's own panels on Darling's own AppKit. It reads the lines that ../../panels/native/replay.py writes (PANEL, AGE, CLIENT, FONT, SET, GUESS, LEARNED, COLOR, ALPHA, OPEN,
// WAY ...) and answers in the same words, so the same script counts. Unlike the stand-in's program it opens the panel as an application does, through its action, with a real text in a real window.
// Two things are the recorded Mac's and not Darling's, and are given: which guesses its dictionary had, and which words it had learned.
#import "../../panels/player.h"
#import <objc/runtime.h>

static NSMutableDictionary *guesses; static BOOL learned;
static id given(id self, SEL _cmd, NSRange range, NSString *string, NSString *language, NSInteger tag) {
    return [self automaticallyIdentifiesLanguages] ? [guesses objectForKey: @"auto"] : [guesses objectForKey: [language isEqual: @"en_US"] ? @"en" : language]; }
static id languages(id self, SEL _cmd) { return [@"en en_CA en_PH en_GB en_AU de es fr" componentsSeparatedByString: @" "]; }
static BOOL knows(id self, SEL _cmd, NSString *word) { return learned; }
static void teach(id self, SEL _cmd, NSString *word) { learned = YES; }
static BOOL hears(id self, SEL _cmd, NSURL *url) { [outside addObject: [@"opens " stringByAppendingString: [url absoluteString]]]; return YES; }
@implementation NSOpenPanel (Hears)
- (NSInteger) runModal { [outside addObject: [@"asks for a file: " stringByAppendingString: [self title]]]; return NSCancelButton; }
@end

int main(void) { @autoreleasepool {
    char line[8192]; NSWindow *panel = nil, *window; NSColor *color = nil; NSString *which = nil; int alpha = -1; id client = nil; NSTextView *text; NSTextField *field; NSMutableDictionary *options = [NSMutableDictionary new];
    setvbuf(stdout, NULL, _IOLBF, 0); outside = [NSMutableArray new]; guesses = [NSMutableDictionary new];
    [NSApplication sharedApplication];
    class_replaceMethod(object_getClass([NSWorkspace sharedWorkspace]), @selector(openURL:), (IMP) hears, "c@:@");
    class_replaceMethod([NSSpellChecker class], @selector(guessesForWordRange:inString:language:inSpellDocumentWithTag:), (IMP) given, "@@:{_NSRange=QQ}@@q");
    class_replaceMethod([NSSpellChecker class], @selector(availableLanguages), (IMP) languages, "@@:");
    class_replaceMethod([NSSpellChecker class], @selector(hasLearnedWord:), (IMP) knows, "c@:@");
    class_replaceMethod([NSSpellChecker class], @selector(learnWord:), (IMP) teach, "v@:@");
    window = [[NSWindow alloc] initWithContentRect: NSMakeRect(100, 100, 400, 200) styleMask: NSTitledWindowMask backing: NSBackingStoreBuffered defer: NO];
    text = [[NSTextView alloc] initWithFrame: NSMakeRect(0, 40, 400, 160)]; field = [[NSTextField alloc] initWithFrame: NSMakeRect(0, 0, 200, 24)]; [[window contentView] addSubview: text]; [[window contentView] addSubview: field];
    while (fgets(line, sizeof line, stdin)) { @autoreleasepool { @try {
        NSString *all = [[NSString stringWithUTF8String: line] stringByTrimmingCharactersInSet: [NSCharacterSet newlineCharacterSet]]; NSRange space = [all rangeOfString: @" "];
        NSString *verb = space.location == NSNotFound ? all : [all substringToIndex: space.location], *rest = space.location == NSNotFound ? @"" : [all substringFromIndex: space.location + 1]; NSArray *w = [rest componentsSeparatedByString: @" "];
        if ([verb isEqual: @"PANEL"]) which = [rest retain];
        else if ([verb isEqual: @"FONT"]) { // the text that has it; without this line the application had none that has a font
            [text setString: @"quartz"]; [text setFont: [NSFont fontWithName: [w objectAtIndex: 0] size: [[w objectAtIndex: 1] doubleValue]]]; [window makeKeyAndOrderFront: nil]; [window makeMainWindow]; [window makeFirstResponder: text]; }
        else if ([verb isEqual: @"AT"]) at = [rest intValue];
        else if ([verb isEqual: @"ALPHA"]) alpha = [rest intValue];
        else if ([verb isEqual: @"CLIENT"]) {
            if ([rest isEqual: @"none"] || [which isEqual: @"fonts"]) continue;
            [window makeKeyAndOrderFront: nil]; [window makeMainWindow]; [window makeFirstResponder: [rest isEqual: @"field"] ? (id) field : text];
            client = [window firstResponder];
            for (NSString *k in [NSArray arrayWithObjects: @"automaticQuoteSubstitutionEnabled", @"automaticDashSubstitutionEnabled", @"automaticTextReplacementEnabled", @"automaticLinkDetectionEnabled", @"grammarCheckingEnabled", nil]) [client setValue: [NSNumber numberWithBool: NO] forKey: k];
        } else if ([verb isEqual: @"SET"]) {
            NSString *k = [[NSDictionary dictionaryWithObjectsAndKeys: @"automaticQuoteSubstitutionEnabled", @"quotes", @"automaticDashSubstitutionEnabled", @"dashes", @"automaticTextReplacementEnabled", @"replacement", @"automaticLinkDetectionEnabled", @"links", @"grammarCheckingEnabled", @"grammar", nil] objectForKey: [w objectAtIndex: 0]];
            [client setValue: [NSNumber numberWithBool: [[w objectAtIndex: 1] intValue]] forKey: k];
        }
        else if ([verb isEqual: @"GUESS"]) [guesses setObject: [[w objectAtIndex: 1] componentsSeparatedByString: @","] forKey: [w objectAtIndex: 0]];
        else if ([verb isEqual: @"LEARNED"]) learned = YES;
        else if ([verb isEqual: @"COLOR"]) {
            color = [([[w objectAtIndex: 0] isEqual: @"white"] ? [NSColor colorWithCalibratedWhite: [[w objectAtIndex: 1] doubleValue] alpha: 1] : [NSColor colorWithSRGBRed: [[w objectAtIndex: 1] doubleValue] green: [[w objectAtIndex: 2] doubleValue] blue: [[w objectAtIndex: 3] doubleValue] alpha: 1]) retain];
            if (panel && [which isEqual: @"colours"]) { [panel makeFirstResponder: nil]; [(NSColorPanel *) panel setColor: [NSColor greenColor]]; [(NSColorPanel *) panel setColor: color]; settle(); } }
        else if ([verb isEqual: @"OPTION"]) [options setObject: [[w subarrayWithRange: NSMakeRange(1, [w count] - 1)] componentsJoinedByString: @" "] forKey: [w objectAtIndex: 0]];
        else if ([verb isEqual: @"CREDITS"]) [options setObject: [[[NSAttributedString alloc] initWithString: rest] autorelease] forKey: @"Credits"];
        else if ([verb isEqual: @"OPEN"]) {
            NSArray *before = visibleWindows(); const char *actions[][2] = {{"spelling", "showGuessPanel:"}, {"substitutions", "orderFrontSubstitutionsPanel:"}, {"fonts", "orderFrontFontPanel:"}, {"colours", "orderFrontColorPanel:"}};
            if ([which isEqual: @"colours"]) { if (alpha >= 0) [[NSColorPanel sharedColorPanel] setShowsAlpha: alpha]; if (color) [[NSColorPanel sharedColorPanel] setColor: color]; }
            if ([which isEqual: @"about"]) [NSApp orderFrontStandardAboutPanelWithOptions: options];
            for (int i = 0; i < 4; i++) if ([which isEqual: [NSString stringWithUTF8String: actions[i][0]]]) [NSApp sendAction: sel_registerName(actions[i][1]) to: nil from: nil];
            settle(); for (NSWindow *one in visibleWindows()) if (![before containsObject: one]) panel = one;
            if (panel == nil) { printf("RAISES no panel comes\n"); return 1; }
            NSMutableArray *names = [NSMutableArray array]; for (NSDictionary *t in thingsOf(panel)) [names addObject: shown(t)];
            printf("OPEN %d %d %s\n", (int) [[panel contentView] frame].size.width, (int) [[panel contentView] frame].size.height, [[names componentsJoinedByString: @"\t"] UTF8String]);
        } else if ([verb isEqual: @"WAY"]) go(stdout, rest);
        } @catch (NSException *e) { printf("RAISES %s\n", [[e description] UTF8String]); } fflush(stdout); } }
} return 0; }
