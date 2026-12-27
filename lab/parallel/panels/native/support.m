// support.m: what the panels ask of Darling and GNUstep lacks, and the program that plays a scenario on them. Lines on standard input:
//   PANEL spelling|substitutions|colours|about    AGE old|now    CLIENT whole|field|none    COLOR white W | rgb R G B    SET key value    GUESS language word,word...    LEARNED    ALPHA 0|1
//   OPEN    (shows the panel and says what is in it)    WAY <way>    SHOT file.png
#ifndef PK_TEST
#import "../player.h"
#else
#import <AppKit/AppKit.h>
#include <stdio.h>
#endif
#import <objc/runtime.h>
#import "NSSpellingPanel.h"
#define NS_SYSTEM_PALETTES
#import "NSSystemPanelParts.h"
#import "NSSystemPanelParts.inc"
#import "NSSystemInfoPanel.h"

static unsigned builtWith = 26;
BOOL PKLinked(unsigned version) { return builtWith >= version; }

// ---- associated objects ----
static NSMapTable *associated;
id objc_getAssociatedObject(id object, const void *key) { return associated == nil ? nil : [associated objectForKey: [NSString stringWithFormat: @"%p %p", object, key]]; }
void objc_setAssociatedObject(id object, const void *key, id value, int policy) {
    if (associated == nil) associated = [[NSMapTable strongToStrongObjectsMapTable] retain];
    NSString *name = [NSString stringWithFormat: @"%p %p", object, key];
    if (value) [associated setObject: value forKey: name]; else [associated removeObjectForKey: name];
}

@implementation NSObject (PKShim)
- (void) setAccessibilityLabel: (NSString *) label { objc_setAssociatedObject(self, "label", label, 1); }
- (NSString *) accessibilityLabel { return objc_getAssociatedObject(self, "label"); }
@end
@implementation NSControl (PKShim) // here a control without a cell keeps no action, on macOS and Darling it does
+ (Class) cellClass { return [NSActionCell class]; }
@end
@implementation NSColorSpace (PKShim)
+ (NSColorSpace *) sRGBColorSpace { return [NSColorSpace genericRGBColorSpace]; }
@end

// ---- the checker, with a dictionary that the scenario brings ----
static NSMutableDictionary *guesses; static NSMutableSet *learned; static NSArray *userQuotes; static NSMutableArray *told;
@implementation NSSpellChecker
+ (NSSpellChecker *) sharedSpellChecker { static NSSpellChecker *one; if (!one) one = [self new]; return one; }
- (NSArray *) availableLanguages { return [@"ar cs da de el en en_AU en_CA en_GB en_PH es fr" componentsSeparatedByString: @" "]; }
static NSString *speaks = @"en"; static BOOL bySelf = YES;
- (NSString *) language { return speaks; }
- (BOOL) setLanguage: (NSString *) language { speaks = [language copy]; return YES; }
- (void) setAutomaticallyIdentifiesLanguages: (BOOL) flag { bySelf = flag; [told addObject: flag ? @"automatic" : @"chosen"]; }
- (NSArray *) guessesForWordRange: (NSRange) range inString: (NSString *) string language: (NSString *) language inSpellDocumentWithTag: (NSInteger) tag { return [guesses objectForKey: bySelf ? @"auto" : language]; }
- (BOOL) hasLearnedWord: (NSString *) word { return [learned containsObject: @"*"] || [learned containsObject: word]; }
- (void) learnWord: (NSString *) word { [learned addObject: word]; }
- (NSArray *) userQuotesArrayForLanguage: (NSString *) language { return userQuotes; }
- (void) _setUserQuotesArray: (NSArray *) quotes { [userQuotes release]; userQuotes = [quotes retain]; }
@end

// ---- the text of the application ----
@interface PKText : NSTextView { @public BOOL field, quotes, dashes, replacement, links, grammar; } @end
@implementation PKText
- (BOOL) isFieldEditor { return field; }
- (BOOL) isAutomaticQuoteSubstitutionEnabled { return quotes; }
- (BOOL) isAutomaticDashSubstitutionEnabled { return dashes; }
- (BOOL) isAutomaticTextReplacementEnabled { return replacement; }
- (BOOL) isAutomaticLinkDetectionEnabled { return links; }
- (BOOL) isGrammarCheckingEnabled { return grammar; }
- (void) toggleAutomaticQuoteSubstitution: s { quotes = !quotes; }
- (void) toggleAutomaticDashSubstitution: s { dashes = !dashes; }
- (void) toggleAutomaticTextReplacement: s { replacement = !replacement; }
- (void) toggleAutomaticLinkDetection: s { links = !links; }
- (void) toggleGrammarChecking: s { grammar = !grammar; }
- (void) checkSpelling: s { [told addObject: @"checkSpelling:"]; }
- (void) changeSpelling: s { [told addObject: [@"changeSpelling: " stringByAppendingString: [[s selectedCell] stringValue]]]; }
- (void) ignoreSpelling: s { [told addObject: @"ignoreSpelling:"]; }
- (void) checkTextInDocument: s { [told addObject: @"checkTextInDocument:"]; }
- (void) checkTextInSelection: s { [told addObject: @"checkTextInSelection:"]; }
- (void) changeColor: s { [told addObject: @"changeColor:"]; }
@end
static PKText *client;
id PKClient(void) { return client; } // there is no window manager here, and so no main window

@implementation NSColor (PKShim) // newer than GNUstep
+ (NSColor *) linkColor { return [NSColor colorWithCalibratedRed: 0 green: 0.41 blue: 0.85 alpha: 1]; }
+ (NSColor *) selectedContentBackgroundColor { return [NSColor colorWithCalibratedRed: 0 green: 0.39 blue: 0.88 alpha: 1]; }
+ (NSColor *) unemphasizedSelectedContentBackgroundColor { return [NSColor colorWithCalibratedWhite: 0.86 alpha: 1]; }
+ (NSColor *) unemphasizedSelectedTextColor { return [NSColor blackColor]; }
@end
@interface PKSettings : NSObject { NSMutableDictionary *all; } @end
@implementation PKSettings
- (id) init { self = [super init]; all = [NSMutableDictionary new]; return self; }
- (id) objectForKey: (NSString *) k { return [all objectForKey: k]; }
- (id) stringForKey: (NSString *) k { return [all objectForKey: k]; }
- (NSInteger) integerForKey: (NSString *) k { return [[all objectForKey: k] integerValue]; }
- (BOOL) boolForKey: (NSString *) k { return [[all objectForKey: k] boolValue]; }
- (void) setObject: (id) o forKey: (NSString *) k { [all setObject: o forKey: k]; }
- (void) setInteger: (NSInteger) i forKey: (NSString *) k { [all setObject: [NSNumber numberWithInteger: i] forKey: k]; }
- (void) removeObjectForKey: (NSString *) k { [all removeObjectForKey: k]; }
- (BOOL) synchronize { return YES; }
@end
@implementation NSUserDefaults (PKShim)
+ (NSUserDefaults *) PKOwnSettings { static id one; if (!one) one = [PKSettings new]; return one; }
@end
#ifndef PK_TEST // a guest test listens by itself
@implementation NSWorkspace (PKShim)
- (BOOL) openURL: (NSURL *) url { [outside addObject: [@"opens " stringByAppendingString: [url absoluteString]]]; return YES; }
@end
@implementation NSOpenPanel (PKShim)
- (NSInteger) runModal { [outside addObject: [@"asks for a file: " stringByAppendingString: [self title]]]; return NSCancelButton; }
@end

#endif

// Sheets that wait for nobody: what macOS does with a sheet while the program runs on
static id sheetDelegate; static SEL sheetEnd; static void *sheetContext;
@implementation NSApplication (PKShim)
- (void) beginSheet: (NSWindow *) sheet modalForWindow: (NSWindow *) w modalDelegate: delegate didEndSelector: (SEL) end contextInfo: (void *) context { sheetDelegate = delegate; sheetEnd = end; sheetContext = context; [sheet orderFront: nil]; }
- (void) endSheet: (NSWindow *) sheet returnCode: (NSInteger) code { id d = sheetDelegate; sheetDelegate = nil; if (d) ((void (*)(id, SEL, id, NSInteger, void *)) [d methodForSelector: sheetEnd])(d, sheetEnd, sheet, code, sheetContext); }
@end
@implementation NSWindow (PKSheets)
- (NSWindow *) attachedSheet { return sheetDelegate && [self toolbar] ? self : nil; }
@end
@implementation NSAlert (PKShim) // as a sheet that waits for nobody, with what macOS shows in it
- (void) pkClose: sender { NSWindow *w = [sender window]; id d = sheetDelegate; sheetDelegate = nil; [w orderOut: nil]; ((void (*)(id, SEL, id, NSInteger, void *)) [d methodForSelector: sheetEnd])(d, sheetEnd, self, [sender tag], NULL); }
- (void) beginSheetModalForWindow: (NSWindow *) w modalDelegate: delegate didEndSelector: (SEL) end contextInfo: (void *) context {
    NSPanel *panel = [[NSPanel alloc] initWithContentRect: NSMakeRect(0, 0, 260, 156) styleMask: NSTitledWindowMask backing: NSBackingStoreBuffered defer: YES]; NSArray *buttons = [self buttons]; [panel setTitle: @""];
    for (NSString *text in [NSArray arrayWithObjects: [self messageText], [self informativeText], nil]) { NSTextField *f = [[NSTextField alloc] initWithFrame: NSMakeRect(0, 0, 100, 20)]; [f setEditable: NO]; [f setStringValue: text]; [[panel contentView] addSubview: f]; }
    for (NSInteger i = [buttons count] - 1; i >= 0; i--) { NSButton *b = [[NSButton alloc] initWithFrame: NSMakeRect(0, 0, 100, 20)]; [b setTitle: [[buttons objectAtIndex: i] title]]; [b setTag: 1000 + i]; [b setTarget: [self retain]]; [b setAction: @selector(pkClose:)]; [[panel contentView] addSubview: b]; }
    sheetDelegate = delegate; sheetEnd = end; [panel orderFront: nil];
}
@end
@implementation NSTableCellView
- (void) setTextField: (NSTextField *) field { _field = field; }
@end
@implementation NSView (PKShim)
- (void) showDefinitionForAttributedString: (NSAttributedString *) s atPoint: (NSPoint) p { [told addObject: [@"defines " stringByAppendingString: [s string]]]; }
@end

#ifndef PK_TEST
static void shot(NSWindow *w, NSString *file) {
    NSView *v = [w contentView]; [w display]; [v lockFocus]; NSBitmapImageRep *rep = [[[NSBitmapImageRep alloc] initWithFocusedViewRect: [v bounds]] autorelease]; [v unlockFocus];
    [[rep representationUsingType: NSPNGFileType properties: [NSDictionary dictionary]] writeToFile: file atomically: YES];
}

static id anyColor(id self, SEL name) { return [NSColor colorWithCalibratedRed: 0.3 green: 0.5 blue: 0.7 alpha: 1]; }

int main(int argc, const char **argv) { @autoreleasepool {
    for (int i = 0; NSDeveloperColors[i] != NULL; i++) if (![NSColor respondsToSelector: sel_registerName(NSDeveloperColors[i])]) class_addMethod(object_getClass([NSColor class]), sel_registerName(NSDeveloperColors[i]), (IMP) anyColor, "@@:");
    char line[4096]; NSWindow *panel = nil; NSColor *color = nil; NSFont *font = nil; NSString *which = nil; int alpha = -1; NSMutableDictionary *options = [NSMutableDictionary dictionary];
    outside = [NSMutableArray new]; told = [NSMutableArray new]; guesses = [NSMutableDictionary new]; learned = [NSMutableSet new];
    userQuotes = [[NSArray alloc] initWithObjects: DARLING_USTR("\342\200\234"), DARLING_USTR("\342\200\235"), DARLING_USTR("\342\200\230"), DARLING_USTR("\342\200\231"), nil];
    [NSApplication sharedApplication];
    while (fgets(line, sizeof line, stdin)) { @autoreleasepool { @try {
        NSString *all = [[NSString stringWithUTF8String: line] stringByTrimmingCharactersInSet: [NSCharacterSet newlineCharacterSet]]; NSRange space = [all rangeOfString: @" "];
        NSString *verb = space.location == NSNotFound ? all : [all substringToIndex: space.location], *rest = space.location == NSNotFound ? @"" : [all substringFromIndex: space.location + 1]; NSArray *w = [rest componentsSeparatedByString: @" "];
        if ([verb isEqual: @"PANEL"]) which = [rest retain];
        else if ([verb isEqual: @"AGE"]) builtWith = [rest isEqual: @"now"] ? 26 : 15;
        else if ([verb isEqual: @"FONT"]) font = [[NSFont fontWithName: [w objectAtIndex: 0] size: [[w objectAtIndex: 1] doubleValue]] retain];
        else if ([verb isEqual: @"AT"]) at = [rest intValue];
        else if ([verb isEqual: @"ALPHA"]) alpha = [rest intValue];
        else if ([verb isEqual: @"CLIENT"]) { [client release]; client = [rest isEqual: @"none"] ? nil : [[PKText alloc] initWithFrame: NSMakeRect(0, 0, 100, 100)]; if (client) client->field = [rest isEqual: @"field"]; }
        else if ([verb isEqual: @"SET"]) { BOOL on = [[w objectAtIndex: 1] intValue]; NSString *k = [w objectAtIndex: 0]; if (client) { if ([k isEqual: @"quotes"]) client->quotes = on; if ([k isEqual: @"dashes"]) client->dashes = on; if ([k isEqual: @"replacement"]) client->replacement = on; if ([k isEqual: @"links"]) client->links = on; if ([k isEqual: @"grammar"]) client->grammar = on; } }
        else if ([verb isEqual: @"GUESS"]) [guesses setObject: [[w objectAtIndex: 1] componentsSeparatedByString: @","] forKey: [w objectAtIndex: 0]];
        else if ([verb isEqual: @"LEARNED"]) [learned addObject: @"*"];
        else if ([verb isEqual: @"COLOR"]) { color = [([[w objectAtIndex: 0] isEqual: @"white"] ? [NSColor colorWithCalibratedWhite: [[w objectAtIndex: 1] doubleValue] alpha: 1] : [NSColor colorWithCalibratedRed: [[w objectAtIndex: 1] doubleValue] green: [[w objectAtIndex: 2] doubleValue] blue: [[w objectAtIndex: 3] doubleValue] alpha: 1]) retain]; if (panel && [which isEqual: @"colours"]) { [panel makeFirstResponder: nil]; [(NSColorPanel *) panel setColor: [NSColor greenColor]]; [(NSColorPanel *) panel setColor: color]; settle(); } }
        else if ([verb isEqual: @"OPTION"]) [options setObject: [[w subarrayWithRange: NSMakeRange(1, [w count] - 1)] componentsJoinedByString: @" "] forKey: [w objectAtIndex: 0]]; // Credits is an attributed string
        else if ([verb isEqual: @"CREDITS"]) [options setObject: [[[NSAttributedString alloc] initWithString: rest] autorelease] forKey: @"Credits"];
        else if ([verb isEqual: @"OPEN"]) {
            if ([which isEqual: @"spelling"]) panel = [[NSSpellingPanel alloc] init];
            else if ([which isEqual: @"substitutions"]) panel = [[[NSSubstitutionsPanelController alloc] init] panel];
            else if ([which isEqual: @"fonts"]) { panel = [[NSFontPanel alloc] init]; if (font) [(NSFontPanel *) panel setPanelFont: font isMultiple: NO]; }
            else if ([which isEqual: @"colours"]) { panel = [NSColorPanel sharedColorPanel]; if (alpha >= 0) [(NSColorPanel *) panel setShowsAlpha: alpha]; if (color) [(NSColorPanel *) panel setColor: color]; }
            else { [[NSSystemInfoPanel standardAboutPanel] showInfoPanel: nil withOptions: options]; panel = [[NSSystemInfoPanel standardAboutPanel] panel]; }
            [panel orderFront: nil]; settle();
            NSMutableArray *names = [NSMutableArray array]; for (NSDictionary *t in thingsOf(panel)) [names addObject: shown(t)];
            printf("OPEN %d %d %s\n", (int) [[panel contentView] frame].size.width, (int) [[panel contentView] frame].size.height, [[names componentsJoinedByString: @"\t"] UTF8String]);
        } else if ([verb isEqual: @"WAY"]) { [told removeAllObjects]; go(stdout, rest); for (NSString *s in told) say(stdout, [@"TOLD " stringByAppendingString: s]); if ([which isEqual: @"colours"]) printf("SIZE %d %d\n", (int) [[panel contentView] frame].size.width, (int) [[panel contentView] frame].size.height); }
        else if ([verb isEqual: @"SHOT"]) shot(panel, rest);
        } @catch (NSException *e) { printf("RAISES %s\n", [[e description] UTF8String]); } fflush(stdout); } }
} return 0; }
#else
// For a guest test (tests/): what brings the panels, and no program of its own
static void prepare(void) { if (told != nil) return; @autoreleasepool {
    told = [NSMutableArray new]; learned = [[NSMutableSet alloc] initWithObjects: @"*", nil]; guesses = [NSMutableDictionary new];
    NSArray *words = [@"Quartz quarts quarto quartos quart quarter" componentsSeparatedByString: @" "];
    [guesses setObject: words forKey: @"auto"]; [guesses setObject: [words subarrayWithRange: NSMakeRange(0, 5)] forKey: @"en"]; [guesses setObject: [words subarrayWithRange: NSMakeRange(0, 4)] forKey: @"en_CA"]; [guesses setObject: [words subarrayWithRange: NSMakeRange(0, 4)] forKey: @"en_PH"];
} }
@implementation NSApplication (PKPanels)
- (void) showGuessPanel: s { prepare(); static id one; if (!one) one = [[NSSpellingPanel alloc] init]; [one orderFront: s]; }
- (void) orderFrontStandardAboutPanelWithOptions: (NSDictionary *) options { [[NSSystemInfoPanel standardAboutPanel] showInfoPanel: nil withOptions: options]; }
- (void) orderFrontColorPanel: s { prepare(); [[NSColorPanel sharedColorPanel] orderFront: s]; }
- (void) orderFrontFontPanel: s { prepare(); static id one; if (!one) one = [[NSFontPanel alloc] init]; [one setPanelFont: [NSFont fontWithName: @"Carlito-Regular" size: [[[NSFontManager sharedFontManager] selectedFont] pointSize]] isMultiple: NO]; [one orderFront: s]; }
@end
#endif
