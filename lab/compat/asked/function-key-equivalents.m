// Does a menu item whose modifiers include the Function (Globe) key take the same key without it, and the other way round? Items and events in every combination, through -[NSMenu performKeyEquivalent:]; "made" events are built with +keyEventWithType:..., "real" ones from a CGEvent.
#import <Cocoa/Cocoa.h>
#include <stdio.h>
@interface Taker : NSObject { @public int n; }
@end
@implementation Taker
- (void)take:(id)s { n++; }
@end
int main(void) { @autoreleasepool {
    [NSApplication sharedApplication];
    const NSUInteger fn = 1 << 23, ctrl = 1 << 18, cmd = 1 << 20;
    struct { const char *name; unichar key; NSUInteger flags; int code; } keys[] = {
        { "e", 'e', 0, 14 }, { "fn e", 'e', fn, 14 }, { "ctrl e", 'e', ctrl, 14 }, { "ctrl fn e", 'e', ctrl | fn, 14 }, { "cmd e", 'e', cmd, 14 }, { "cmd fn e", 'e', cmd | fn, 14 },
        { "F5", NSF5FunctionKey, 0, 96 }, { "fn F5", NSF5FunctionKey, fn, 96 }, { "left", NSLeftArrowFunctionKey, 0, 123 }, { "fn left", NSLeftArrowFunctionKey, fn, 123 }, { "cmd left", NSLeftArrowFunctionKey, cmd, 123 }, { "cmd fn left", NSLeftArrowFunctionKey, cmd | fn, 123 } };
    int n = sizeof keys / sizeof *keys; Taker *t = [Taker new];
    for (int real = 0; real < 2; real++) for (int i = 0; i < n; i++) {
        printf("%s item %-12s takes:", real ? "real" : "made", keys[i].name);
        for (int e = 0; e < n; e++) {
            if (keys[e].key != keys[i].key) continue;
            NSMenu *m = [[NSMenu alloc] initWithTitle:@"m"]; NSString *k = [NSString stringWithCharacters:&keys[i].key length:1], *c = [NSString stringWithCharacters:&keys[e].key length:1];
            NSMenuItem *x = [m addItemWithTitle:@"x" action:@selector(take:) keyEquivalent:k]; x.target = t; x.keyEquivalentModifierMask = keys[i].flags; t->n = 0;
            NSEvent *ev;
            if (real) { CGEventRef g = CGEventCreateKeyboardEvent(NULL, keys[e].code, true); CGEventSetFlags(g, (CGEventFlags)keys[e].flags); ev = [NSEvent eventWithCGEvent:g]; }
            else ev = [NSEvent keyEventWithType:NSEventTypeKeyDown location:NSZeroPoint modifierFlags:keys[e].flags timestamp:0 windowNumber:0 context:nil characters:c charactersIgnoringModifiers:c isARepeat:NO keyCode:keys[e].code];
            BOOL took = [m performKeyEquivalent:ev];
            if (took || t->n) printf(" [%s]%s", keys[e].name, t->n ? "" : " (says so, does nothing)");
        }
        printf("\n");
    }
} return 0; }
