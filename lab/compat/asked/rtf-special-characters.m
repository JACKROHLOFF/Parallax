// What does RTF make of characters that have a meaning in it, writing and reading? Windowless: ./rtf-special-characters
#import <AppKit/AppKit.h>
static NSString *shown(NSString *s) { NSMutableString *o = [NSMutableString string]; for (NSUInteger i = 0; i < s.length; i++) { unichar c = [s characterAtIndex:i]; if (c >= 32 && c < 127) [o appendFormat:@"%C", c]; else [o appendFormat:@"<%04x>", c]; } return o; }
int main(void) { @autoreleasepool {
    NSDictionary *font = @{NSFontAttributeName: [NSFont fontWithName:@"Helvetica" size:12]};
    for (NSString *t in @[@"a{b}c", @"a\\b", @"a~b", @"a_b", @"a-b", @"a|b", @"a:b", @"a*b", @"a\u00a0b", @"a\u00adb", @"a\u2011b", @"a\tb", @"a\nb", @"a\rb", @"a\r\nb", @"a\u2028b", @"a\u2029b", @"a\fb", @"a\u00e9b", @"a\u20acb", @"a\u2019b", @"a\u2013b", @"a\u2022b", @"a\u4e2db", @"a\U0001f600b", @"a\001b", @"a\177b", @"\u00e91", @"\u4e2d1", @"\\'e9", @"a;b"]) {
        NSData *d = [[[NSAttributedString alloc] initWithString:t attributes:font] RTFFromRange:NSMakeRange(0, t.length) documentAttributes:@{}];
        NSString *r = [[NSString alloc] initWithData:d encoding:NSISOLatin1StringEncoding]; NSRange cf = [r rangeOfString:@"\\cf0 "]; NSString *body = cf.length ? [r substringFromIndex:NSMaxRange(cf)] : r;
        printf("writes %s as %s, reads it as %s\n", shown(t).UTF8String, shown(body).UTF8String, shown([[NSAttributedString alloc] initWithRTF:d documentAttributes:NULL].string).UTF8String);
    }
    for (NSString *t in @[@"a\\{b\\}c", @"a\\\\b", @"a\\~b", @"a\\_b", @"a\\-b", @"a\\|b", @"a\\:b", @"a\\*b", @"a\\tab b", @"a\\par b", @"a\\par\nb", @"a\\\nb", @"a\\\rb", @"a\\\r\nb", @"a\\line b", @"a\\page b", @"a\\softline b", @"a\\sect b", @"a\\bullet b", @"a\\emdash b", @"a\\endash b", @"a\\lquote b", @"a\\rquote b", @"a\\ldblquote b", @"a\\rdblquote b", @"a\\emspace b", @"a\\enspace b", @"a\\qmspace b", @"a\\cell b", @"a\\row b", @"a\\'e9b", @"a\\u233 ?b", @"a\\u233?b", @"a\\uc0\\u233 b", @"a\\uc2\\u233 ??b", @"a\\u-3913 ?b", @"a\\u8364\\'80b", @"a\\zwj b", @"a\\zwnj b", @"a\\ltrmark b", @"a\\rtlmark b", @"a\\zwbo b", @"a\nb", @"a\r\nb", @"a\tb", @"a\\+b", @"a\\;b", @"a\\/b", @"a\\ b", @"{a}{b}", @"a{\\*\\nonsense x}b", @"a{\\nonsense x}b", @"a\\nonsense b", @"a\\nonsense3 b", @"a\\nonsense3b", @"a{\\v hidden}b"]) {
        NSString *r = [NSString stringWithFormat:@"{\\rtf1\\ansi\\ansicpg1252{\\fonttbl\\f0\\fswiss Helvetica;}\\f0\\fs24 %@}", t];
        printf("reads %s as %s\n", shown(t).UTF8String, shown([[NSAttributedString alloc] initWithRTF:[r dataUsingEncoding:NSISOLatin1StringEncoding] documentAttributes:NULL].string).UTF8String);
    }
} }
