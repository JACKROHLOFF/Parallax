// [[NSMutableCharacterSet alloc] init] is an empty set that can be filled. It was one that can't be changed: what was added to it was lost without a word.
#import <Foundation/Foundation.h>
#include <stdio.h>

static int failures;
static void expect(BOOL ok, const char *what) { if (!ok) { fprintf(stderr, "FAIL: %s\n", what); failures++; } }

int main(void) { @autoreleasepool {
    NSMutableCharacterSet *set = [[[NSMutableCharacterSet alloc] init] autorelease], *other = [[NSMutableCharacterSet new] autorelease];

    expect(![set characterIsMember: 'a'], "it begins empty");
    [set addCharactersInString: @"ab"];
    [set addCharactersInRange: NSMakeRange('x', 2)];
    expect([set characterIsMember: 'a'] && [set characterIsMember: 'b'] && [set characterIsMember: 'y'] && ![set characterIsMember: 'c'], "letters and ranges go in");
    [set removeCharactersInString: @"a"];
    expect(![set characterIsMember: 'a'], "and out");
    [other formUnionWithCharacterSet: [NSCharacterSet decimalDigitCharacterSet]];
    expect([other characterIsMember: '7'] && ![other characterIsMember: 'x'], "+new too");
    expect([@"12ab" rangeOfCharacterFromSet: [other invertedSet]].location == 2, "and its opposite");
    expect(![[[[NSCharacterSet alloc] init] autorelease] characterIsMember: 'a'], "the plain one stays empty");
    printf(failures ? "FAIL\n" : "PASS\n");
    return failures != 0;
} }
