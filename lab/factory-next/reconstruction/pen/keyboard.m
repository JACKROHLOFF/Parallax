// keyboard.m: a US keyboard for the screen in memory (parallel/bare/headless.m), which has none. Apps ask which character a key gives (menu shortcuts, hot-key fields); without a layout they get nothing where Darling with a desktop gives them one.
// Made by Darling's own builder of layouts (DarlingUnicodeKeyLayout.h), as its X11 and Wayland screens do.
#import <Foundation/Foundation.h>
#import <CoreGraphics/CGSConnection.h>
#import <CoreGraphics/CGSKeyboardLayout.h>
#import "DarlingUnicodeKeyLayout.h"
static const struct { unsigned char key; uint32_t plain, shift; } keys[] = {
    {0, 'a', 'A'}, {1, 's', 'S'}, {2, 'd', 'D'}, {3, 'f', 'F'}, {4, 'h', 'H'}, {5, 'g', 'G'}, {6, 'z', 'Z'}, {7, 'x', 'X'}, {8, 'c', 'C'}, {9, 'v', 'V'}, {11, 'b', 'B'}, {12, 'q', 'Q'}, {13, 'w', 'W'}, {14, 'e', 'E'}, {15, 'r', 'R'}, {16, 'y', 'Y'}, {17, 't', 'T'},
    {18, '1', '!'}, {19, '2', '@'}, {20, '3', '#'}, {21, '4', '$'}, {22, '6', '^'}, {23, '5', '%'}, {24, '=', '+'}, {25, '9', '('}, {26, '7', '&'}, {27, '-', '_'}, {28, '8', '*'}, {29, '0', ')'}, {30, ']', '}'}, {31, 'o', 'O'}, {32, 'u', 'U'}, {33, '[', '{'}, {34, 'i', 'I'}, {35, 'p', 'P'},
    {37, 'l', 'L'}, {38, 'j', 'J'}, {39, '\'', '"'}, {40, 'k', 'K'}, {41, ';', ':'}, {42, '\\', '|'}, {43, ',', '<'}, {44, '/', '?'}, {45, 'n', 'N'}, {46, 'm', 'M'}, {47, '.', '>'}, {49, ' ', ' '}, {50, '`', '~'}, {10, 0xa7, 0xb1},
    {36, 0xff0d, 0xff0d}, {48, 0xff09, 0xfe20}, {51, 0xff08, 0xff08}, {53, 0xff1b, 0xff1b}, {76, 0xff8d, 0xff8d}, {117, 0xffff, 0xffff}, {123, 0xff51, 0xff51}, {124, 0xff53, 0xff53}, {125, 0xff54, 0xff54}, {126, 0xff52, 0xff52}, {115, 0xff50, 0xff50}, {119, 0xff57, 0xff57}, {116, 0xff55, 0xff55}, {121, 0xff56, 0xff56}, {114, 0xff6a, 0xff6a},
    {122, 0xffbe, 0xffbe}, {120, 0xffbf, 0xffbf}, {99, 0xffc0, 0xffc0}, {118, 0xffc1, 0xffc1}, {96, 0xffc2, 0xffc2}, {97, 0xffc3, 0xffc3}, {98, 0xffc4, 0xffc4}, {100, 0xffc5, 0xffc5}, {101, 0xffc6, 0xffc6}, {109, 0xffc7, 0xffc7}, {103, 0xffc8, 0xffc8}, {111, 0xffc9, 0xffc9},
    {65, '.', '.'}, {67, '*', '*'}, {69, '+', '+'}, {75, '/', '/'}, {78, '-', '-'}, {81, '=', '='}, {82, '0', '0'}, {83, '1', '1'}, {84, '2', '2'}, {85, '3', '3'}, {86, '4', '4'}, {87, '5', '5'}, {88, '6', '6'}, {89, '7', '7'}, {91, '8', '8'}, {92, '9', '9'}};
static uint32_t keysym(void *c, int key, unsigned layer) {
    for (size_t i = 0; i < sizeof keys / sizeof *keys; i++) if (keys[i].key == key) { BOOL shift = layer & DarlingKeyLayerShift, letter = keys[i].plain >= 'a' && keys[i].plain <= 'z'; if (letter && layer & DarlingKeyLayerCaps) shift = !shift; return shift ? keys[i].shift : keys[i].plain; }
    return 0;
}
static uint32_t codepoint(void *c, uint32_t s) { return s < 0x100 ? s : 0; }
static uint32_t compose(void *c, uint32_t a, uint32_t b) { return 0; }
@interface BareConnection : CGSConnection @end
@implementation BareConnection (Keyboard)
- (CGSKeyboardLayout *)createKeyboardLayout {
    static CGSKeyboardLayout *made; if (made) return [made retain];
    DarlingKeyLayoutSource s = {NULL, keysym, codepoint, compose}; uint32_t n = 0; UCKeyboardLayout *l = DarlingCreateUnicodeKeyLayout(&s, &n); if (!l) return nil;
    CGSKeyboardLayout *k = [CGSKeyboardLayout new]; [k setLayout:l length:n]; free(l); k.name = @"us"; k.fullName = @"English (US)"; made = [k retain]; return k;
}
@end
