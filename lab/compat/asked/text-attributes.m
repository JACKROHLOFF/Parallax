// clang -framework AppKit -framework CoreText text-attributes.m -o text-attributes && ./text-attributes > text-attributes.macos
// What each text attribute does to the size of a text, to the place of its ink, and to the amount of it, in AppKit's and in Core Text's engine. Helvetica, 20 and 60 points.
#import <AppKit/AppKit.h>
#import <CoreText/CoreText.h>
#include <stdio.h>

static void picture(const char *how, void (^draw)(CGContextRef)) {
    static unsigned char pixels[400 * 200];
    memset(pixels, 0, sizeof(pixels));
    CGContextRef context = CGBitmapContextCreate(pixels, 400, 200, 8, 400, NULL, (CGBitmapInfo) kCGImageAlphaOnly);
    draw(context);
    CGContextRelease(context);
    int left = 400, right = -1, top = -1, bottom = 200;
    long sum = 0;
    for (int y = 0; y < 200; y++)
        for (int x = 0; x < 400; x++)
            if (pixels[(199 - y) * 400 + x] > 100) {
                sum += pixels[(199 - y) * 400 + x];
                left = MIN(left, x), right = MAX(right, x), top = MAX(top, y), bottom = MIN(bottom, y);
            }
    printf("; %s ink %ld, x %d to %d, y %d to %d", how, sum / 255, left, right, bottom, top);
}

static void say(const char *name, NSString *string, CGFloat size, NSDictionary *more, NSRange range) {
    NSMutableAttributedString *text = [[NSMutableAttributedString alloc] initWithString: string attributes: @{NSFontAttributeName: [NSFont fontWithName: @"Helvetica" size: size]}];
    [text addAttributes: more range: range];
    NSSize s = [text size];
    NSRect bounds = [text boundingRectWithSize: NSMakeSize(1000, 1000) options: NSStringDrawingUsesLineFragmentOrigin context: nil];
    CTLineRef line = CTLineCreateWithAttributedString((__bridge CFAttributedStringRef) text);
    CGFloat ascent, descent, leading, width = CTLineGetTypographicBounds(line, &ascent, &descent, &leading);
    printf("%s: size %.2f x %.2f, bounds %.2f x %.2f, line %.2f, %.2f up, %.2f down, %.2f between", name, s.width, s.height, bounds.size.width, bounds.size.height, width, ascent, descent, leading);
    picture("AppKit", ^(CGContextRef context) {
        [NSGraphicsContext setCurrentContext: [NSGraphicsContext graphicsContextWithCGContext: context flipped: NO]];
        [text drawAtPoint: NSMakePoint(50, 50)];
    });
    picture("Core Text", ^(CGContextRef context) {
        CGContextSetTextPosition(context, 50, 50);
        CTLineDraw(line, context);
    });
    printf("\n");
    CFRelease(line);
}

int main(void) {
    @autoreleasepool {
        [NSApplication sharedApplication];
        NSString *h = @"HHHH";
        NSRange all = NSMakeRange(0, 4), middle = NSMakeRange(1, 2);
        say("plain", h, 20, @{}, all);
        for (NSNumber *n in @[@-2, @0.5, @5])
            say([[NSString stringWithFormat: @"kern %@", n] UTF8String], h, 20, @{NSKernAttributeName: n}, all);
        say("kern 5 in the middle", h, 20, @{NSKernAttributeName: @5}, middle);
        for (NSNumber *n in @[@-1, @3])
            say([[NSString stringWithFormat: @"tracking %@", n] UTF8String], h, 20, @{(id) kCTTrackingAttributeName: n}, all);
        for (NSNumber *n in @[@-12, @-3, @3, @12]) {
            say([[NSString stringWithFormat: @"baseline offset %@", n] UTF8String], h, 20, @{NSBaselineOffsetAttributeName: n}, all);
            say([[NSString stringWithFormat: @"baseline offset %@ in the middle", n] UTF8String], h, 20, @{NSBaselineOffsetAttributeName: n}, middle);
        }
        for (NSNumber *n in @[@-1, @1, @2])
            say([[NSString stringWithFormat: @"superscript %@", n] UTF8String], h, 20, @{NSSuperscriptAttributeName: n}, middle);
        for (NSNumber *n in @[@-0.4, @0.4])
            say([[NSString stringWithFormat: @"expansion %@", n] UTF8String], h, 20, @{NSExpansionAttributeName: n}, all);
        for (NSNumber *n in @[@-0.3, @0.3])
            say([[NSString stringWithFormat: @"obliqueness %@", n] UTF8String], h, 60, @{NSObliquenessAttributeName: n}, all);
        say("plain, 60", h, 60, @{}, all);
        for (NSNumber *n in @[@-5, @2, @5])
            say([[NSString stringWithFormat: @"stroke width %@", n] UTF8String], h, 60, @{NSStrokeWidthAttributeName: n}, all);
        say("no ligature", @"fi fl", 60, @{NSLigatureAttributeName: @0}, NSMakeRange(0, 5));
        say("ligature", @"fi fl", 60, @{NSLigatureAttributeName: @1}, NSMakeRange(0, 5));
        NSMutableParagraphStyle *style = [NSMutableParagraphStyle new];
        [style setLineHeightMultiple: 1.5];
        say("line height 1.5", h, 20, @{NSParagraphStyleAttributeName: style}, all);

        NSAttributedString *text = [[NSAttributedString alloc] initWithString: @"One line that is too long" attributes: @{NSFontAttributeName: [NSFont fontWithName: @"Helvetica" size: 20]}];
        for (NSNumber *part in @[@1.0, @0.95, @0.9, @0.8, @0.7, @0.6, @0.5, @0.3]) {
            NSStringDrawingContext *context = [NSStringDrawingContext new];
            [context setMinimumScaleFactor: 0.4];
            NSRect r = [text boundingRectWithSize: NSMakeSize([text size].width * [part doubleValue], [text size].height)
                                          options: NSStringDrawingUsesLineFragmentOrigin | NSStringDrawingTruncatesLastVisibleLine context: context];
            printf("%g of the room, minimum scale 0.4: scale %.4f, bounds %.2f x %.2f\n", [part doubleValue], [context actualScaleFactor], r.size.width, r.size.height);
        }
    }
    return 0;
}
