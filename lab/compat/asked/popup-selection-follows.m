// What a pop-up button has selected when items come and go in its menu, and when an item's own action runs. clang -framework Cocoa
#import <Cocoa/Cocoa.h>
static NSPopUpButton *b;
@interface T : NSObject @end
@implementation T - (void)hit:(id)s { printf("  hit: selected %ld\n", (long)b.indexOfSelectedItem); } - (void)item:(id)s { printf("  item: selected %ld\n", (long)b.indexOfSelectedItem); } @end
static void now(const char *n) { printf("%s: selected %ld '%s' states", n, (long)b.indexOfSelectedItem, b.title.UTF8String); for (NSMenuItem *i in b.itemArray) printf(" %s=%ld", i.title.UTF8String, (long)i.state); printf("\n"); }
static void three(int pulls) { b = [[NSPopUpButton alloc] initWithFrame:NSMakeRect(0, 0, 100, 25) pullsDown:pulls]; [b addItemsWithTitles:@[ @"a", @"b", @"c" ]]; }
int main(void) { @autoreleasepool {
    setvbuf(stdout, NULL, _IOLBF, 0); [NSApplication sharedApplication]; T *t = [T new];
    for (int p = 0; p < 2; p++) {
        printf("pulls down %d\n", p);
        b = [[NSPopUpButton alloc] initWithFrame:NSMakeRect(0, 0, 100, 25) pullsDown:p]; now("empty"); [b.menu addItemWithTitle:@"x" action:NULL keyEquivalent:@""]; now("first by its menu"); [b.menu addItemWithTitle:@"y" action:NULL keyEquivalent:@""]; now("second by its menu"); [b.menu insertItemWithTitle:@"z" action:NULL keyEquivalent:@"" atIndex:0]; now("before it by its menu");
        three(p); [b selectItemAtIndex:1]; now("b chosen"); [b insertItemWithTitle:@"n" atIndex:0]; now("n before"); [b insertItemWithTitle:@"m" atIndex:2]; now("m at its place"); [b insertItemWithTitle:@"l" atIndex:5]; now("l behind"); [b removeItemAtIndex:0]; now("first gone"); [b.menu removeItemAtIndex:0]; now("m or a gone by the menu");
        three(p); [b selectItemAtIndex:1]; [b removeItemAtIndex:1]; now("the chosen one gone"); three(p); [b selectItemAtIndex:2]; [b removeItemAtIndex:2]; now("the chosen last one gone"); three(p); [b removeItemAtIndex:0]; now("the chosen first one gone"); three(p); [b selectItemAtIndex:1]; [b.menu removeItemAtIndex:1]; now("the chosen one gone by the menu"); three(p); [b selectItemAtIndex:2]; [b.menu removeItemAtIndex:2]; now("the chosen last one gone by the menu"); [b.menu removeAllItems]; now("all gone by the menu"); [b addItemWithTitle:@"new"]; now("one new");
        three(p); [b selectItemAtIndex:1]; NSMenuItem *i = [[b itemAtIndex:1] retain]; [b.menu removeItem:i]; [b.menu addItem:i]; now("taken out and put behind");
        three(p); b.target = t; b.action = @selector(hit:); NSMenuItem *o = [b itemAtIndex:2]; o.action = @selector(item:); o.target = t; [b.menu performActionForItemAtIndex:2]; now("own action"); [b.menu performActionForItemAtIndex:1]; now("b performed"); [b.menu performActionForItemAtIndex:1]; now("b once more");
        [b setPreferredEdge:NSRectEdgeMaxX]; printf("edge %ld\n", (long)b.preferredEdge); three(p); NSMenu *m = [[NSMenu alloc] initWithTitle:@""]; [m addItemWithTitle:@"p" action:NULL keyEquivalent:@""]; [m addItemWithTitle:@"q" action:NULL keyEquivalent:@""]; m.itemArray[1].state = 1; [b selectItemAtIndex:1]; [b setMenu:m]; now("another menu");
    }
} return 0; }
