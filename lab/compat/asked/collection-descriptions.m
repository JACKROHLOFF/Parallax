// How arrays, dictionaries and sets write their elements: which characters need quotes, how others are escaped.
#import <Foundation/Foundation.h>

int main(void) {
    @autoreleasepool {
        NSArray *words = @[ @"word", @"two words", @"a_b", @"a-b", @"a.b", @"a/b", @"a:b", @"$a", @"", @"42", @"3.75", @"say \"no\"", @"back\\slash", @"line\nend\ttab\rback",
                            @"\u00e4\u6e2c", @"\U0001F600", @"\x01\x7f", @"it's", @"{a}", @"a,b", @"a;b", @"a=b", @"@x", @"a+b", @"100%" ];
        for (NSString *word in words) printf("%s | %s\n", [[@[ word ] description] UTF8String], [[NSSet setWithObject:word] description].UTF8String);
        NSArray *things = @[ @1, @-1, @0.5, @YES, [NSNull null], [NSDate dateWithTimeIntervalSinceReferenceDate:0], [NSURL URLWithString:@"http://example.com/"], [NSData data],
                             [NSData dataWithBytes:"abcdefghijklmnopqrstuvwxyz0123456789" length:36], [NSData dataWithBytes:"abcdefghijklmnopqrstuvwx" length:24], [NSData dataWithBytes:"abcdefghijklmnopqrstuvwxy" length:25],
                             [NSSet setWithObject:@"a b"], [NSOrderedSet orderedSetWithObject:@"a b"], @[ @"a b", @[] ], @{ @"k_1" : @{ @"x y" : @"z" } }, [NSValue valueWithRange:NSMakeRange(1, 2)],
                             [NSIndexSet indexSetWithIndex:3], NSUUID.class ];
        for (id thing in things) printf("%s\n%s\n%s\n", [[@[ thing ] description] UTF8String], [[@{ @"key" : thing } description] UTF8String], [[NSSet setWithObject:thing] description].UTF8String);
        printf("%s\n", [[@{ @1 : @"a", @"b c" : @2 } description] UTF8String]);
    }
    return 0;
}
