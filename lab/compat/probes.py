"""One independent input per ID, emitted in batches to amortize compile and launch."""
import itertools

ZONES = ('UTC', 'America/New_York', 'Europe/Berlin', 'Europe/Prague',
         'Asia/Kathmandu', 'Australia/Lord_Howe', 'Pacific/Apia', 'Etc/DoesNotExist')
# Each record is a tuple of four integers. Inputs stay small and arithmetic is exact.
CASES = {
    'zones': list(itertools.product(range(len(ZONES)), (1678604400, 1699164000),
                                    range(-16, 16), [0])),
    'ranges': list(itertools.product(range(8), range(1, 9), range(8), (1, 4))),
    'data': list(itertools.product(range(8), range(1, 9), range(4), (1, 2))),
    'paths': list(itertools.product(range(-4, 4), range(-4, 4), range(1, 5), range(1, 5))),
    'pixels': list(itertools.product(range(-2, 2), range(-2, 2), range(1, 5), range(1, 5))),
}
# Emit exactly one ASCII record on the last line. suite/mactest_run.py keeps
# only that line for successful programs. Values never contain a semicolon.
BODY = {
    'zones': r"""
    NSString *names[] = {NAMES};
    NSTimeZone *zone = [NSTimeZone timeZoneWithName:names[a]];
    if (!zone) { printf("missing"); return; }
    NSDate *when = [NSDate dateWithTimeIntervalSince1970:b + 900 * c];
    NSCalendar *cal = [[[NSCalendar alloc] initWithCalendarIdentifier:NSCalendarIdentifierGregorian] autorelease];
    [cal setTimeZone:zone];
    NSDateComponents *p = [cal components:NSCalendarUnitDay | NSCalendarUnitHour | NSCalendarUnitMinute fromDate:when];
    if (!p) { printf("noComponents"); return; }
    printf("%ld,%ld,%ld,%ld", (long)[zone secondsFromGMTForDate:when],
           (long)[p day], (long)[p hour], (long)[p minute]);
""".replace('NAMES', ', '.join('@"' + z + '"' for z in ZONES)),
    'ranges': r"""
    NSRange x = NSMakeRange(a,b), y = NSMakeRange(c,d);
    NSRange u = NSUnionRange(x,y), i = NSIntersectionRange(x,y);
    // Ignore the unspecified location of an empty intersection.
    printf("%lu,%lu,%lu,%lu", (unsigned long)u.location, (unsigned long)u.length,
           (unsigned long)(i.length ? i.location : 0), (unsigned long)i.length);
""",
    'data': r"""
    unsigned char bytes[16];
    for (int k = 0; k < 16; ++k) bytes[k] = k;
    NSMutableData *m = [NSMutableData dataWithBytes:bytes length:sizeof(bytes)];
    [m replaceBytesInRange:NSMakeRange(a,b) withBytes:bytes+8+c length:d];
    NSData *copy = [[m mutableCopy] autorelease];
    if (!copy) { printf("nil"); return; }
    printf("%lu,", (unsigned long)[copy length]);
    if ([copy length] > 17) { printf("badLength"); return; }
    const unsigned char *p = [copy bytes];
    for (NSUInteger k = 0; k < [copy length]; ++k) printf("%02x", (unsigned)p[k]);
""",
    'paths': r"""
    CGRect r = CGRectMake(a,b,c,d);
    CGPathRef path = CGPathCreateWithRoundedRect(r, 0.5, 0.5, NULL);
    if (!path) { printf("nil"); return; }
    CGRect bounds = CGPathGetPathBoundingBox(path);
    printf("%.3f,%.3f,%.3f,%.3f,%d", bounds.origin.x, bounds.origin.y,
           bounds.size.width, bounds.size.height,
           !!CGPathContainsPoint(path, NULL, CGPointMake(0.25,0.25), false));
    CGPathRelease(path);
""",
    'pixels': r"""
    unsigned char buf[16] = {0};
    CGColorSpaceRef cs = CGColorSpaceCreateDeviceGray();
    if (!cs) { printf("noColorSpace"); return; }
    CGContextRef ctx = CGBitmapContextCreate(buf,4,4,8,4,cs,kCGImageAlphaNone);
    CGColorSpaceRelease(cs);
    if (!ctx) { printf("nil"); return; }
    CGContextSetShouldAntialias(ctx, false);
    CGContextSetGrayFillColor(ctx, 1, 1);
    CGContextFillRect(ctx, CGRectMake(a,b,c,d));
    CGContextFlush(ctx);
    for (int i = 0; i < 16; ++i) printf("%02x", (unsigned)buf[i]);
    CGContextRelease(ctx);
""",
}

HEADER = r"""#import <Foundation/Foundation.h>
#include <stdio.h>
#include <stdbool.h>
#if defined(__arm64__) || defined(__aarch64__)
#define ARCH "arm64"
#elif defined(__x86_64__)
#define ARCH "x86_64"
#else
#error unsupported architecture
#endif
"""
MAIN = r"""
};
int main(void) {
    printf("MACLAB1/%s/", ARCH);
    for (unsigned i = 0; i < sizeof(inputs)/sizeof(inputs[0]); ++i) {
        const int *v = inputs[i];
        @autoreleasepool {
            @try { probe(v[1],v[2],v[3],v[4]); }
            @catch (NSException *e) { printf("exception:%s", [[e name] UTF8String]); }
        }
        printf(";%d|", v[0]);
    }
    puts("END");
    return 0;
}
"""


def source(family, only=None):
    cases = CASES[family]
    if only is not None and not 0 <= only < len(cases):
        raise ValueError('unknown case')
    indices = range(len(cases)) if only is None else [only]
    inc = '#import <CoreGraphics/CoreGraphics.h>\n' if family in ('paths', 'pixels') else ''
    return (HEADER + inc + 'static void probe(int a,int b,int c,int d) {' + BODY[family] +
            '}\nstatic const int inputs[][5] = {\n' +
            ''.join('    {%d,%d,%d,%d,%d},\n' % (i, *cases[i]) for i in indices) + MAIN)


def decode(line, arch, family):
    prefix = 'MACLAB1/' + arch + '/'
    if not line.startswith(prefix) or not line.endswith('|END'):
        raise ValueError('wrong architecture or missing output marker')
    rows = line[len(prefix):-4].split('|')
    if len(rows) != len(CASES[family]):
        raise ValueError('missing or extra cases')
    values = []
    for i, row in enumerate(rows):
        value, sep, key = row.rpartition(';')
        if key != str(i) or not sep or not value or ';' in value:
            raise ValueError(f'invalid case {i}')
        values.append(value)
    return values


if __name__ == '__main__':
    import argparse
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('family', choices=CASES)
    p.add_argument('index', type=int, nargs='?')
    args = p.parse_args()
    print(source(args.family, args.index), end='')
