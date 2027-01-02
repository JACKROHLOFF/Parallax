// text SEED CASES STEPS: the text system of AppKit under random sequences of what programs and people do. Each step prints what the program was told, in order, and the whole state after it.
#import <AppKit/AppKit.h>
static uint64_t z; static uint32_t rnd(uint32_t n) { z += 0x9E3779B97F4A7C15ull; uint64_t x = z; x = (x ^ (x >> 30)) * 0xBF58476D1CE4E5B9ull; x = (x ^ (x >> 27)) * 0x94D049BB133111EBull; return (uint32_t)((x ^ (x >> 31)) >> 33) % n; }
static NSMutableString *told; static BOOL veto;
#define TELL(...) [told appendFormat:__VA_ARGS__]
static NSString *R(NSRange r) { return r.location == NSNotFound ? @"none" : [NSString stringWithFormat:@"%lu+%lu", (unsigned long)r.location, (unsigned long)r.length]; }
static NSString *E(NSString *s) { return [[[s ?: @"nil" stringByReplacingOccurrencesOfString:@"\n" withString:@"¶"] stringByReplacingOccurrencesOfString:@"\t" withString:@"→"] stringByReplacingOccurrencesOfString:@" " withString:@"·"]; }
@interface D : NSObject <NSTextViewDelegate, NSTextStorageDelegate> @end
@implementation D
- (BOOL)textView:(NSTextView *)t shouldChangeTextInRange:(NSRange)r replacementString:(NSString *)s { TELL(@" should(%@,%@)", R(r), E(s)); return !veto; }
- (NSRange)textView:(NSTextView *)t willChangeSelectionFromCharacterRange:(NSRange)a toCharacterRange:(NSRange)b { TELL(@" will(%@>%@)", R(a), R(b)); return b; }
- (void)textViewDidChangeSelection:(NSNotification *)n { TELL(@" sel(%@)", R([n.userInfo[@"NSOldSelectedCharacterRange"] rangeValue])); }
- (void)textDidBeginEditing:(NSNotification *)n { TELL(@" begin"); }
- (void)textDidChange:(NSNotification *)n { TELL(@" change"); }
- (void)textDidEndEditing:(NSNotification *)n { TELL(@" end"); }
// Asked before the storage fixes the attributes: the range that macOS reports after that is not the same every time.
- (void)textStorage:(NSTextStorage *)s willProcessEditing:(NSTextStorageEditActions)m range:(NSRange)r changeInLength:(NSInteger)d { TELL(@" store(%lu,%@,%ld)", (unsigned long)m, R(r), (long)d); }
@end
static NSString *A1(NSDictionary *a) { NSMutableString *o = [NSMutableString string]; NSFont *f = a[NSFontAttributeName]; if (f) { NSFontTraitMask m = [NSFontManager.sharedFontManager traitsOfFont:f]; [o appendFormat:@"f%g%s%s", f.pointSize, m & NSBoldFontMask ? "b" : "", m & NSItalicFontMask ? "i" : ""]; } if (a[NSParagraphStyleAttributeName]) ({ NSTextAlignment q = [a[NSParagraphStyleAttributeName] alignment]; [o appendFormat:@"p%s", q == NSTextAlignmentLeft ? "L" : q == NSTextAlignmentRight ? "R" : q == NSTextAlignmentCenter ? "C" : q == NSTextAlignmentJustified ? "J" : "N"]; }); if (a[NSForegroundColorAttributeName]) [o appendString:@"c"]; if (a[NSUnderlineStyleAttributeName]) [o appendFormat:@"u%@", a[NSUnderlineStyleAttributeName]];
    for (NSString *k in [a.allKeys sortedArrayUsingSelector:@selector(compare:)]) if (![@[NSFontAttributeName, NSParagraphStyleAttributeName, NSForegroundColorAttributeName, NSUnderlineStyleAttributeName] containsObject:k]) [o appendFormat:@"<%@>", k]; return o.length ? o : @"-"; }
static NSString *A(NSTextView *t) { NSMutableString *o = [NSMutableString string]; NSUInteger i = 0, n = t.textStorage.length; NSString *last = nil; while (i < n) { NSRange r; NSDictionary *a = [t.textStorage attributesAtIndex:i effectiveRange:&r]; NSString *x = A1(a); if (![x isEqual:last]) [o appendFormat:@" %lu%@", (unsigned long)i, x]; last = x; i = NSMaxRange(r); } return [NSString stringWithFormat:@"attr%@ typing %@", o, A1(t.typingAttributes)]; }
@interface Conv : NSObject { @public int q; } @end
@implementation Conv - (NSFont *)convertFont:(NSFont *)f { f = f ?: [NSFont systemFontOfSize:12]; return q == 2 ? [NSFont fontWithName:f.fontName size:f.pointSize + 1] ?: f : [NSFontManager.sharedFontManager convertFont:f toHaveTrait:q ? NSItalicFontMask : NSBoldFontMask]; } @end
static NSString *const W[] = {@"a", @"one", @" ", @"two words", @"\n", @"x\ny", @"Über", @"", @"tab\there", @"end. Next"};
int main(int c, char **v) { @autoreleasepool {
    [NSUserDefaults.standardUserDefaults setVolatileDomain:@{@"NSAutomaticSpellingCorrectionEnabled": @NO, @"NSAutomaticQuoteSubstitutionEnabled": @NO, @"NSAutomaticDashSubstitutionEnabled": @NO, @"NSAutomaticPeriodSubstitutionEnabled": @NO, @"NSAutomaticCapitalizationEnabled": @NO, @"NSAutomaticTextCompletionEnabled": @NO} forName:NSArgumentDomain];
    [NSApplication sharedApplication]; [NSApp setActivationPolicy:NSApplicationActivationPolicyProhibited]; uint64_t seed = strtoull(v[1], 0, 10); int cases = atoi(v[2]), steps = atoi(v[3]), from = c > 4 ? atoi(v[4]) : 0; setvbuf(stdout, NULL, _IOLBF, 1 << 16);
    NSArray *sels = @[@"deleteBackward:", @"deleteForward:", @"moveLeft:", @"moveRight:", @"moveWordLeft:", @"moveWordRight:", @"moveToBeginningOfDocument:", @"moveToEndOfDocument:", @"moveToBeginningOfLine:", @"moveToEndOfLine:", @"moveLeftAndModifySelection:", @"moveRightAndModifySelection:", @"moveWordRightAndModifySelection:", @"moveWordLeftAndModifySelection:", @"moveToEndOfDocumentAndModifySelection:", @"moveToBeginningOfParagraph:", @"moveToEndOfParagraph:", @"selectAll:", @"selectWord:", @"selectParagraph:", @"deleteWordBackward:", @"deleteWordForward:", @"deleteToEndOfLine:", @"deleteToBeginningOfLine:", @"insertNewline:", @"insertTab:", @"transpose:", @"capitalizeWord:", @"uppercaseWord:", @"lowercaseWord:", @"yank:", @"setMark:", @"selectToMark:", @"deleteToMark:"];
    for (int k = from; k < cases; k++) @autoreleasepool {
        { NSTextView *k0 = [[NSTextView alloc] initWithFrame:NSMakeRect(0, 0, 400, 300)]; k0.string = @"killed"; k0.selectedRange = NSMakeRange(0, 0); [k0 moveLeft:nil]; [k0 deleteToEndOfLine:nil]; [k0 moveLeft:nil]; NSPasteboard *pb = NSPasteboard.generalPasteboard; [pb clearContents]; [pb setString:@"clip" forType:NSPasteboardTypeString]; }
        z = seed * 1000003ull + k; D *d = [D new]; NSWindow *w = [[NSWindow alloc] initWithContentRect:NSMakeRect(0, 0, 400, 300) styleMask:NSWindowStyleMaskTitled backing:NSBackingStoreBuffered defer:YES]; w.releasedWhenClosed = NO;
        NSTextView *t = [[NSTextView alloc] initWithFrame:NSMakeRect(0, 0, 400, 300)]; t.allowsUndo = YES; t.richText = rnd(2); t.continuousSpellCheckingEnabled = NO; if (rnd(2)) t.string = W[rnd(10)]; told = [NSMutableString string]; t.delegate = d; t.textStorage.delegate = d; [w.contentView addSubview:t]; BOOL focus = rnd(4) > 0; if (focus) [w makeFirstResponder:t];
        printf("%d start focus%d rich%d |%s | %s @%s\n", k, focus, t.isRichText, told.UTF8String, E(t.string).UTF8String, R(t.selectedRange).UTF8String);
        for (int i = 0; i < steps; i++) @autoreleasepool {
            told = [NSMutableString string]; veto = NO; NSUInteger L = t.string.length; NSRange r = NSMakeRange(rnd((uint32_t)L + 1), 0); r.length = rnd(3) ? 0 : rnd((uint32_t)(L - r.location) + 1); NSString *s = W[rnd(10)], *op = @"";
            @try { switch (rnd(28)) {
                case 0: case 1: case 2: op = [NSString stringWithFormat:@"insertText(%@)", E(s)]; [t insertText:s replacementRange:NSMakeRange(NSNotFound, 0)]; break;
                case 3: op = [NSString stringWithFormat:@"insertText(%@,%@)", E(s), R(r)]; [t insertText:s replacementRange:r]; break;
                case 4: op = [NSString stringWithFormat:@"setString(%@)", E(s)]; t.string = s; break;
                case 5: op = [NSString stringWithFormat:@"storage.replace(%@,%@)", R(r), E(s)]; [t.textStorage replaceCharactersInRange:r withString:s]; break;
                case 6: op = [NSString stringWithFormat:@"storage.append(%@)", E(s)]; [t.textStorage appendAttributedString:[[NSAttributedString alloc] initWithString:s]]; break;
                case 7: op = [NSString stringWithFormat:@"storage.set(%@)", E(s)]; [t.textStorage setAttributedString:[[NSAttributedString alloc] initWithString:s]]; break;
                case 8: op = [NSString stringWithFormat:@"replaceCharacters(%@,%@)", R(r), E(s)]; [t replaceCharactersInRange:r withString:s]; break;
                case 9: case 10: op = [NSString stringWithFormat:@"setSelected(%@)", R(r)]; t.selectedRange = r; break;
                case 11: op = [NSString stringWithFormat:@"edit(%@,%@)", R(r), E(s)]; if ([t shouldChangeTextInRange:r replacementString:s]) { [t.textStorage replaceCharactersInRange:r withString:s]; [t didChangeText]; } break;
                case 12: case 13: op = @"undo"; if (t.undoManager.canUndo) [t.undoManager undo]; else op = @"undo(-)"; break;
                case 14: op = @"redo"; if (t.undoManager.canRedo) [t.undoManager redo]; else op = @"redo(-)"; break;
                case 15: op = @"breakUndo"; [t breakUndoCoalescing]; break;
                case 16: veto = YES; op = [NSString stringWithFormat:@"vetoed insertText(%@)", E(s)]; [t insertText:s replacementRange:NSMakeRange(NSNotFound, 0)]; break;
                case 17: op = [NSString stringWithFormat:@"batch(%@,%@)", R(r), E(s)]; [t.textStorage beginEditing]; [t.textStorage replaceCharactersInRange:r withString:s]; [t.textStorage insertAttributedString:[[NSAttributedString alloc] initWithString:@"!"] atIndex:0]; [t.textStorage endEditing]; break;
                case 18: { NSArray *q = @[@"underline:", @"alignCenter:", @"alignLeft:", @"alignRight:", @"alignJustified:"]; op = q[rnd(5)]; [t tryToPerform:NSSelectorFromString(op) with:nil]; break; }
                case 19: { int q = rnd(2) * 2; op = @[@"bold", @"italic", @"bigger"][q]; NSFontManager *fm = NSFontManager.sharedFontManager; NSMenuItem *m = [NSMenuItem new]; m.tag = q == 0 ? NSBoldFontMask : q == 1 ? NSItalicFontMask : NSSizeUpFontAction; fm.target = t; if (q < 2) [fm addFontTrait:m]; else [fm modifyFont:m]; break; }
                case 21: case 22: { int q = rnd(4); op = @[@"cut", @"copy", @"paste", @"pasteAsPlainText"][q]; if (q == 0) [t cut:nil]; else if (q == 1) [t copy:nil]; else if (q == 2) [t paste:nil]; else [t pasteAsPlainText:nil]; break; }
                case 20: op = [NSString stringWithFormat:@"storage.bold(%@)", R(r)]; [t.textStorage applyFontTraits:NSBoldFontMask range:r]; break;
                default: { NSString *q = sels[rnd((uint32_t)sels.count)]; op = q; [t doCommandBySelector:NSSelectorFromString(q)]; } } } @catch (NSException *e) { TELL(@" raises %@", e.name); }
            [NSRunLoop.currentRunLoop runMode:NSDefaultRunLoopMode beforeDate:NSDate.date]; NSUndoManager *u = t.undoManager;
            printf("%d.%d %s |%s | %s @%s | undo%d%d %s/%s | %s\n", k, i, op.UTF8String, told.UTF8String, E(t.string).UTF8String, R(t.selectedRange).UTF8String, u.canUndo, u.canRedo, E(u.undoActionName).UTF8String, E(u.redoActionName).UTF8String, A(t).UTF8String);
        }
        t.delegate = nil; t.textStorage.delegate = nil; [w makeFirstResponder:nil];
    }
    fflush(stdout); _exit(0);
} }
