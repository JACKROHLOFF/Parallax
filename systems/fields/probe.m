// probe SEED CASES STEPS [FROM]: three text fields, a search field and a button in a window; what people type and programs set, and who is told what, in which state.
#import <AppKit/AppKit.h>
#import "probe.h"

static NSWindow *window; static NSMutableArray<NSControl *> *controls; static BOOL refuse;
static NSString *name(id x) { if (!x) return @"nil"; if (x == window) return @"window"; NSUInteger i = [controls indexOfObjectIdenticalTo:x]; return i == NSNotFound ? ([x isKindOfClass:NSTextView.class] && [x isFieldEditor] ? [@"editor-of-" stringByAppendingString:name([x delegate])] : NSStringFromClass([x class])) : @[@"A", @"B", @"C", @"search", @"button"][i]; }
static NSString *focus(void) { return name(window.firstResponder); }
static NSString *movement(NSNotification *n) { id m = n.userInfo[@"NSTextMovement"]; return m ? [NSString stringWithFormat:@"%@", m] : @"-"; }

@interface Delegate : NSObject <NSSearchFieldDelegate, NSTextFieldDelegate> @end
@implementation Delegate
// Applications decide by where the focus is at that moment, so it is part of what is told.
- (BOOL)control:(NSControl *)c textShouldBeginEditing:(NSText *)t { TELL(@"shouldBegin(%@;%@)", name(c), focus()); return YES; }
- (BOOL)control:(NSControl *)c textShouldEndEditing:(NSText *)t { TELL(@"shouldEnd(%@;%@;%@)", name(c), focus(), clean(t.string)); return !refuse; }
- (void)controlTextDidBeginEditing:(NSNotification *)n { TELL(@"didBegin(%@;%@)", name(n.object), focus()); }
- (void)controlTextDidChange:(NSNotification *)n { TELL(@"didChange(%@;%@;%@)", name(n.object), focus(), clean([n.object stringValue])); }
- (void)controlTextDidEndEditing:(NSNotification *)n { TELL(@"didEnd(%@;%@;%@;move%@)", name(n.object), focus(), clean([n.object stringValue]), movement(n)); }
- (BOOL)control:(NSControl *)c textView:(NSTextView *)t doCommandBySelector:(SEL)s { TELL(@"command(%@;%@)", name(c), NSStringFromSelector(s)); return NO; }
- (void)act:(id)sender { TELL(@"action(%@;%@;%@)", name(sender), focus(), clean([sender stringValue])); }
@end

int main(int argc, char **argv) {
    [NSApplication sharedApplication]; [NSApp setActivationPolicy:NSApplicationActivationPolicyProhibited];
    PROBE_BEGIN
        Delegate *d = [Delegate new]; controls = [NSMutableArray array]; refuse = NO;
        window = [[NSWindow alloc] initWithContentRect:NSMakeRect(0, 0, 400, 300) styleMask:NSWindowStyleMaskTitled backing:NSBackingStoreBuffered defer:YES]; window.releasedWhenClosed = NO;
        for (int i = 0; i < 3; i++) { NSTextField *f = [[NSTextField alloc] initWithFrame:NSMakeRect(10, 250 - 40 * i, 200, 24)]; f.stringValue = @[@"one", @"", @"third text"][i]; f.delegate = d; [controls addObject:f]; }
        NSSearchField *q = [[NSSearchField alloc] initWithFrame:NSMakeRect(10, 120, 200, 24)]; q.delegate = d; q.sendsWholeSearchString = YES; [controls addObject:q];
        [controls addObject:[[NSButton alloc] initWithFrame:NSMakeRect(10, 80, 100, 24)]];
        for (NSControl *c in controls) { c.target = d; c.action = @selector(act:); [window.contentView addSubview:c]; }
        NSTextField *A = (id)controls[0], *B = (id)controls[1], *C = (id)controls[2]; BOOL onEnd = random_(2); if (random_(3)) for (int i = 0; i < 4; i++) [(NSTextFieldCell *)controls[i].cell setSendsActionOnEndEditing:onEnd];
        if (random_(2)) { A.nextKeyView = B; B.nextKeyView = C; C.nextKeyView = q; q.nextKeyView = A; }
        if (!random_(4)) B.editable = NO; if (!random_(6)) C.enabled = NO;
        START(@"onEnd%d loop%d B%d C%d", onEnd, A.nextKeyView == B, B.isEditable, C.isEnabled);
        STEPS {
            NSString *did = @""; refuse = NO; NSTextField *f = (id)controls[random_(4)]; NSTextView *e = [window.firstResponder isKindOfClass:NSTextView.class] ? (id)window.firstResponder : nil; NSString *s = @[@"a", @"two words", @"", @"Ü", @"12"][random_(5)];
            int what = random_(22);
            switch (what) {
                case 0: case 1: case 2: did = [NSString stringWithFormat:@"focus(%@)", name(f)]; ATTEMPT(TELL(@"=%d", [window makeFirstResponder:f])); break;
                case 3: did = @"focus(nil)"; ATTEMPT(TELL(@"=%d", [window makeFirstResponder:nil])); break;
                case 4: did = @"focus(button)"; ATTEMPT(TELL(@"=%d", [window makeFirstResponder:controls[4]])); break;
                case 5: case 6: case 7: case 8: did = [NSString stringWithFormat:@"type(%@)", clean(s)]; ATTEMPT([e insertText:s replacementRange:NSMakeRange(NSNotFound, 0)]); break;
                case 9: case 10: did = @"return"; ATTEMPT([e doCommandBySelector:@selector(insertNewline:)]); break;
                case 11: case 12: did = @"tab"; ATTEMPT([e doCommandBySelector:@selector(insertTab:)]); break;
                case 13: did = @"backtab"; ATTEMPT([e doCommandBySelector:@selector(insertBacktab:)]); break;
                case 14: did = @"escape"; ATTEMPT([e doCommandBySelector:@selector(cancelOperation:)]); break;
                case 15: did = [NSString stringWithFormat:@"setString(%@,%@)", name(f), clean(s)]; ATTEMPT(f.stringValue = s); break;
                case 16: did = [NSString stringWithFormat:@"selectText(%@)", name(f)]; ATTEMPT([f selectText:nil]); break;
                case 17: refuse = YES; did = [NSString stringWithFormat:@"refused focus(%@)", name(f)]; ATTEMPT(TELL(@"=%d", [window makeFirstResponder:f])); break;
                case 18: did = [NSString stringWithFormat:@"abort(%@)", name(f)]; ATTEMPT(TELL(@"=%d", [f abortEditing])); break;
                case 19: did = [NSString stringWithFormat:@"validate(%@)", name(f)]; ATTEMPT([f validateEditing]); break;
                case 20: did = [NSString stringWithFormat:@"endEditingFor(%@)", random_(2) ? name(f) : @"nil"]; ATTEMPT([window endEditingFor:[did hasSuffix:@"nil)"] ? nil : f]); break;
                default: did = @"delete"; ATTEMPT([e doCommandBySelector:@selector(deleteBackward:)]); break;
            }
            NSMutableArray *v = [NSMutableArray array], *w = [NSMutableArray array]; NSString *told = [probe_told copy]; e = [window.firstResponder isKindOfClass:NSTextView.class] ? (id)window.firstResponder : nil;
            for (int i = 0; i < 4; i++) { [v addObject:clean([controls[i] stringValue])]; if ([(NSTextField *)controls[i] currentEditor]) [w addObject:name(controls[i])]; }
            probe_told = [told mutableCopy];
            SAY(did, focus(), [v componentsJoinedByString:@","], e ? [NSString stringWithFormat:@"%@ @%@ editing %@", clean(e.string), range_(e.selectedRange), [w componentsJoinedByString:@","]] : [NSString stringWithFormat:@"- editing %@", [w componentsJoinedByString:@","]]);
            [NSRunLoop.currentRunLoop runMode:NSDefaultRunLoopMode beforeDate:NSDate.date];
        }
        for (NSControl *c in controls) { c.target = nil; } for (int i = 0; i < 4; i++) [(NSTextField *)controls[i] setDelegate:nil]; [window makeFirstResponder:nil];
    PROBE_END
}
