// build: -framework Foundation
// Class check for fix-foundation 01 to 03: not the cases that the patches were made from, but the rule behind them over many values. Every expectation is documented or follows from another answer of the same program.
#import <Foundation/Foundation.h>
#include <sys/stat.h>
#include <unistd.h>
static int bad; 
#define CHECK(ok, ...) do { if (!(ok)) { bad++; if (bad < 40) { printf("FAIL %s: ", __func__); printf(__VA_ARGS__); puts(""); } } } while (0)

// The size that is promised holds what is written, for each character of the basic plane, in each encoding that can be named.
static void sizes(void) {
    const NSStringEncoding *all = [NSString availableStringEncodings]; int encodings = 0, reported = 0;
    for (; *all; all++, encodings++) { int over = 0; unichar first = 0; NSUInteger most = 0;
        for (unsigned c = 0x20; c < 0xFFFE; c += (c < 0x600 ? 1 : 7)) { if (c >= 0xD800 && c < 0xE000) continue; unichar u = c; NSString *s = [[NSString alloc] initWithCharacters:&u length:1];
            NSUInteger used = 0, max = [s maximumLengthOfBytesUsingEncoding:*all]; char buffer[64];
            if ([s getBytes:buffer maxLength:sizeof buffer usedLength:&used encoding:*all options:0 range:NSMakeRange(0, 1) remainingRange:NULL] && used > max) { over++; if (!first) first = c; if (used > most) most = used; }
            [s release]; }
        if (over && reported++ < 12) CHECK(0, "encoding %#lx (%s): %d characters need more than was promised, first U+%04X, %lu bytes", (unsigned long)*all, [[NSString localizedNameOfStringEncoding:*all] UTF8String], over, first, (unsigned long)most); }
    printf("sizes: %d encodings\n", encodings);
}
// What can be converted without loss comes back the same. Lossy conversion gives bytes always, and for text that fits the same ones.
static void roundtrips(void) {
    NSArray *texts = @[@"plain", @"日本語テキスト", @"한국어", @"中文字", @"Grüße", @"Привет", @"ñandú “x” …"]; int pairs = 0;
    for (const NSStringEncoding *e = [NSString availableStringEncodings]; *e; e++) for (NSString *t in texts) { @autoreleasepool {
        if (![t canBeConvertedToEncoding:*e]) { CHECK([t dataUsingEncoding:*e allowLossyConversion:NO] == nil, "can't, but does: %#lx", (unsigned long)*e); CHECK([t dataUsingEncoding:*e allowLossyConversion:YES] != nil, "lossy gives nothing: %#lx %s", (unsigned long)*e, t.UTF8String); continue; }
        NSData *d = [t dataUsingEncoding:*e], *l = [t dataUsingEncoding:*e allowLossyConversion:YES]; NSString *back = d ? [[[NSString alloc] initWithData:d encoding:*e] autorelease] : nil; pairs++;
        CHECK(back && [back isEqualToString:t], "%#lx: %s came back as %s", (unsigned long)*e, t.UTF8String, back.UTF8String ?: "nil"); CHECK([l isEqual:d], "%#lx: lossy differs though nothing is lost: %s", (unsigned long)*e, t.UTF8String);
        unsigned cf = *e & 0xFFFF; if (*e == 21 || (*e != 4 && (cf == 0x100 && (*e >> 24) == 0x84)) || (cf & 0xFFF0) == 0x820 || (cf & 0xFFF0) == 0x840) continue; // UTF-7 and ISO-2022 switch by extra signs; what macOS promises for them nobody has asked
        CHECK([t lengthOfBytesUsingEncoding:*e] <= [t maximumLengthOfBytesUsingEncoding:*e], "%#lx: longer than the maximum", (unsigned long)*e); } }
    printf("roundtrips: %d\n", pairs);
}
static void ascii(void) {
    struct { NSString *a, *b; } t[] = {{@"é", @"e"}, {@"Ünïcödé", @"Unicode"}, {@"naïve café", @"naive cafe"}}; // Apple's own example of allowLossyConversion: 'Á' to ASCII becomes 'A'
    for (int i = 0; i < 3; i++) { NSString *r = [[[NSString alloc] initWithData:[t[i].a dataUsingEncoding:NSASCIIStringEncoding allowLossyConversion:YES] encoding:NSASCIIStringEncoding] autorelease]; CHECK([r isEqual:t[i].b], "%s became %s", t[i].a.UTF8String, r.UTF8String); }
    for (unsigned c = 0x80; c < 0x3000; c++) { NSString *s = [NSString stringWithFormat:@"a%Cb", (unichar)c]; NSData *d = [s dataUsingEncoding:NSASCIIStringEncoding allowLossyConversion:YES]; const unsigned char *b = d.bytes; CHECK(d.length >= 2 && b[0] == 'a' && b[d.length - 1] == 'b', "U+%04X: the neighbours are lost", c);
        for (NSUInteger i = 0; i < d.length; i++) if (b[i] > 127) { CHECK(0, "U+%04X: not ASCII", c); break; } }
}
static void ranges(void) { // a range beyond the end raises, one at the end doesn't, and the string is as before
    NSString *names[] = {@"NSRangeException", @"NSInvalidArgumentException"};
    for (int m = 0; m < 2; m++) for (NSUInteger n = 0; n < 4; n++) for (NSUInteger at = 0; at < 6; at++) for (NSUInteger len = 0; len < 6; len++) { @autoreleasepool {
        NSMutableString *s = [[@"abc" substringToIndex:n] mutableCopy]; NSString *said = nil, *got = nil; BOOL beyond = at + len > n;
        @try { if (m) { [s deleteCharactersInRange:NSMakeRange(at, len)]; } else got = [s substringWithRange:NSMakeRange(at, len)]; } @catch (NSException *e) { said = e.name; }
        CHECK(beyond == (said != nil), "%s {%lu,%lu} of %lu: %s", m ? "delete" : "substring", at, len, n, said.UTF8String ?: "nothing"); if (said) { CHECK([said isEqual:names[0]] || [said isEqual:names[1]], "name %s", said.UTF8String); CHECK(s.length == n, "changed all the same"); }
        [s release]; } }
}
static NSString *real(NSString *p) { char b[PATH_MAX]; return realpath(p.fileSystemRepresentation, b) ? [NSString stringWithUTF8String:b] : nil; }
static void paths(void) { // stringByResolvingSymlinksInPath names the same file as realpath(3), for every way through a small tree with links
    NSString *top = [NSTemporaryDirectory() stringByAppendingPathComponent:[NSString stringWithFormat:@"links-%d", getpid()]]; NSFileManager *fm = [NSFileManager defaultManager]; [fm createDirectoryAtPath:[top stringByAppendingString:@"/a/b"] withIntermediateDirectories:YES attributes:nil error:NULL];
    chdir(top.fileSystemRepresentation); [@"x" writeToFile:@"a/b/f" atomically:NO encoding:4 error:NULL]; symlink("a/b", "l"); symlink("../b", "a/m"); symlink("loop2", "loop1"); symlink("loop1", "loop2"); symlink([[top stringByAppendingString:@"/a"] fileSystemRepresentation], "abs"); symlink("a/b/", "slash");
    NSArray *parts = @[@"a", @"b", @"l", @"m", @"abs", @"slash", @"..", @".", @"f", @"none", @"loop1"]; int same = 0;
    for (NSString *x in parts) for (NSString *y in parts) for (NSString *z in parts) { @autoreleasepool {
        NSString *p = [NSString stringWithFormat:@"%@/%@/%@/%@", top, x, y, z], *want = real(p), *got = [p stringByResolvingSymlinksInPath];
        if (!want) { CHECK(got.length, "nothing for %s", p.UTF8String); continue; }
        struct stat s, t; CHECK([real(got) isEqual:want], "%s/%s/%s: %s, realpath %s", x.UTF8String, y.UTF8String, z.UTF8String, got.UTF8String, want.UTF8String); CHECK(![got hasPrefix:@"/private/tmp"] && !stat(got.fileSystemRepresentation, &s) && !stat(p.fileSystemRepresentation, &t) && s.st_ino == t.st_ino, "%s is another file or a link", got.UTF8String); same++; } }
    CHECK([@"~root/x" stringByStandardizingPath].length && ![[@"~root/x" stringByStandardizingPath] hasPrefix:[NSHomeDirectory() stringByAppendingString:@"root"]], "~root is made of the own home: %s", [@"~root/x" stringByStandardizingPath].UTF8String);
    [fm removeItemAtPath:top error:NULL]; printf("paths: %d\n", same);
}
static void files(void) { NSString *none = @"/nonexistent/x"; CHECK(![NSData dataWithContentsOfFile:none] && ![[[NSString alloc] initWithContentsOfFile:none] autorelease] && ![NSString stringWithContentsOfFile:none], "a missing file is no text"); }
int main(void) { @autoreleasepool { setvbuf(stdout, NULL, _IOLBF, 0); sizes(); roundtrips(); ascii(); ranges(); paths(); files(); printf(bad ? "%d FAILED\n" : "OK\n", bad); } return bad != 0; }
