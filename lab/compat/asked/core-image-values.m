// What every built-in Core Image filter computes: its parameters with their defaults and limits, and the values of its picture for
// small pictures made here, with each number at a quarter, a half and three quarters of its range. compat/core_image.py compares two answers.
// Build: xcrun clang -w -O1 -framework AppKit -framework CoreImage core-image-values.m -o /tmp/core-image-values
// Run:   /tmp/core-image-values > core-image-values.macos     (a few minutes; a filter that crashes is skipped and named)
#import <AppKit/AppKit.h>
#import <CoreImage/CoreImage.h>
#include <math.h>
#include <spawn.h>
#include <sys/wait.h>

extern char **environ;
enum { SIZE = 64 };
static CIContext *raw, *managed;

// kind 0: slopes of colour, a sharp square, a point of light, a see-through corner. 1: stripes. 2: a gray slope, for masks. 3: a round hill of light.
static CIImage *picture(int kind) {
    static uint8_t bytes[4][SIZE * SIZE * 4];
    for (int y = 0; y < SIZE; y++)
        for (int x = 0; x < SIZE; x++) {
            uint8_t *p = bytes[kind] + (y * SIZE + x) * 4;
            int r = x * 4, g = y * 4, b = 255 - (x + y) * 2, a = 255;
            if (kind == 0) {
                if (x >= 20 && x < 32 && y >= 24 && y < 40) r = 230, g = 40, b = 60;
                if (x == 48 && y == 16) r = g = b = 255;
                if (x < 8 && y < 8) a = 128, r /= 2, g /= 2, b /= 2;
            } else if (kind == 1) {
                r = x / 8 % 2 ? 200 : 40, g = y / 8 % 2 ? 180 : 90, b = 120;
            } else if (kind == 2) {
                r = g = b = x * 4;
            } else {
                double d = hypot(x - 31.5, y - 31.5) / 32;
                r = g = b = d < 1 ? (int) (255 * (1 - d * d)) : 0;
            }
            p[0] = r, p[1] = g, p[2] = b, p[3] = a;
        }
    return [CIImage imageWithBitmapData: [NSData dataWithBytesNoCopy: bytes[kind] length: sizeof bytes[kind] freeWhenDone: NO] bytesPerRow: SIZE * 4
                                   size: CGSizeMake(SIZE, SIZE) format: kCIFormatRGBA8 colorSpace: nil];
}

static NSString *said(id value) {
    if (value == nil || value == [NSNull null]) return @"nil";
    if ([value isKindOfClass: [CIColor class]]) return [NSString stringWithFormat: @"rgba(%g %g %g %g)", [value red], [value green], [value blue], [value alpha]];
    if ([value isKindOfClass: [CIImage class]]) return @"image";
    if ([value isKindOfClass: [NSData class]]) return [NSString stringWithFormat: @"%lu bytes", (unsigned long) [value length]];
    if ([value isKindOfClass: [NSValue class]] && ![value isKindOfClass: [NSNumber class]]) return @"value";
    if ([value isKindOfClass: [NSNumber class]]) return [NSString stringWithFormat: @"%g", [value doubleValue]];
    if ([value isKindOfClass: [CIVector class]]) return [value stringRepresentation];
    if ([value isKindOfClass: [NSString class]])
        return [[value description] stringByReplacingOccurrencesOfString: @"\n" withString: @" "];
    return NSStringFromClass([value classForCoder]);
}

static NSString *sayRect(CGRect r) {
    if (CGRectIsNull(r)) return @"null";
    if (CGRectIsInfinite(r)) return @"infinite";
    return [NSString stringWithFormat: @"%g %g %g %g", r.origin.x, r.origin.y, r.size.width, r.size.height];
}

static void values(CIContext *context, NSString *what, CIImage *image) {
    if (image == nil) {
        printf("%s | nil\n", what.UTF8String);
        return;
    }
    CGRect e = image.extent, part = CGRectIntegral(CGRectIntersection(e, CGRectMake(-32, -32, 128, 128)));
    if (CGRectIsInfinite(e)) part = CGRectMake(0, 0, SIZE, SIZE);
    printf("%s | %s |", what.UTF8String, sayRect(e).UTF8String);
    int w = (int) part.size.width, h = (int) part.size.height;
    if (CGRectIsEmpty(part) || w > 200 || h > 200) {
        printf(" none\n");
        return;
    }
    float *pixels = calloc((size_t) w * h * 4, sizeof(float));
    [context render: image toBitmap: pixels rowBytes: w * 16 bounds: part format: kCIFormatRGBAf colorSpace: context == raw ? nil : [[NSColorSpace sRGBColorSpace] CGColorSpace]];
    int across = MIN(w, 16), down = MIN(h, 16);
    printf(" %d %d %d %d |", (int) part.origin.x, (int) part.origin.y, across, down);
    for (int j = 0; j < down; j++)
        for (int i = 0; i < across; i++) {
            float *p = pixels + ((j * h / down) * w + i * w / across) * 4;
            for (int k = 0; k < 4; k++)
                printf(isfinite(p[k]) && fabsf(p[k]) < 1e6 ? " %ld" : " n", lround(p[k] * 1000));
        }
    printf("\n");
    free(pixels);
}

// The same choice everywhere, by the parameter's name, so that everything lies within a picture of 64 x 64.
static id chosen(NSString *key) {
    static NSDictionary *all;
    if (all == nil)
        all = [[@{@"inputImage": @0, @"inputBackgroundImage": @1, @"inputTargetImage": @1, @"inputMaskImage": @2, @"inputMask": @2, @"inputDisplacementImage": @3, @"inputTexture": @3,
                 @"inputShadingImage": @3, @"inputBacksideImage": @1, @"inputGradientImage": @1, @"inputPaletteImage": @1, @"inputGuideImage": @2, @"inputSmallImage": @1, @"inputDisparityImage": @2,
                 @"inputImage2": @1, @"inputGainMap": @2,
                 @"inputCenter": @"[32 32]", @"inputPoint": @"[32 32]", @"inputPoint0": @"[10 12]", @"inputPoint1": @"[54 44]", @"inputExtent": @"[0 0 64 64]", @"inputRectangle": @"[8 8 40 32]",
                 @"inputTopLeft": @"[10 58]", @"inputTopRight": @"[52 50]", @"inputBottomRight": @"[58 6]", @"inputBottomLeft": @"[4 12]", @"inputInsetPoint0": @"[20 20]", @"inputInsetPoint1": @"[44 44]",
                 @"inputLightPosition": @"[48 60 40]", @"inputLightPointsAt": @"[28 24 0]", @"inputFocusRect": @"[20 20 20 20]",
                 @"inputRadius": @12, @"inputWidth": @12, @"inputHeight": @12, @"inputLength": @30, @"inputSize": @[@30], @"inputRadius0": @5, @"inputRadius1": @28, @"inputCropAmount": @0.5,
                 @"inputTargetSize": @[@30], @"inputText": @"Ag", @"inputMessage": @"hello", @"inputFontSize": @20, @"inputCount": @16} copy] retain];
    id value = [all objectForKey: key];
    if ([value isKindOfClass: [NSNumber class]] && [key hasSuffix: @"mage"] | [key hasPrefix: @"inputMask"] | [key isEqual: @"inputTexture"] | [key isEqual: @"inputImage2"] | [key isEqual: @"inputGainMap"])
        return picture([value intValue]);
    if ([value isKindOfClass: [NSString class]] && [value hasPrefix: @"["])
        return [CIVector vectorWithString: value];
    return value;
}

static CIFilter *filled(NSString *name) {
    CIFilter *filter = [CIFilter filterWithName: name];
    [filter setDefaults];
    NSDictionary *attributes = filter.attributes;
    for (NSString *key in filter.inputKeys) {
        id value = chosen(key);
        NSString *wants = [[attributes objectForKey: key] objectForKey: kCIAttributeClass];
        if ([value isKindOfClass: [NSArray class]])
            value = [wants isEqual: @"CIVector"] ? [CIVector vectorWithX: 30 Y: 24] : [value objectAtIndex: 0];
        else if ([wants isEqual: @"NSAttributedString"])
            value = [[[NSAttributedString alloc] initWithString: @"Ag" attributes: @{NSFontAttributeName: [NSFont fontWithName: @"Helvetica" size: 20]}] autorelease];
        else if ([key isEqual: @"inputMessage"] && [wants isEqual: @"NSData"])
            value = [@"hello" dataUsingEncoding: NSASCIIStringEncoding];
        else if ([key isEqual: @"inputTransform"]) {
            NSAffineTransform *t = [NSAffineTransform transform];
            NSAffineTransformStruct s = {0.8, 0.3, -0.3, 0.8, 10, 2};
            [t setTransformStruct: s];
            value = t;
        } else if ([value isKindOfClass: [NSNumber class]] && wants && ![wants isEqual: @"NSNumber"])
            value = nil;
        if (value) [filter setValue: value forKey: key];
    }
    if ([name hasPrefix: @"CIColorCube"]) {
        float cube[32];
        for (int i = 0; i < 8; i++)
            cube[i * 4] = i & 1, cube[i * 4 + 1] = i >> 2 & 1, cube[i * 4 + 2] = i >> 1 & 1, cube[i * 4 + 3] = 1;
        for (NSString *key in filter.inputKeys)
            if ([key hasSuffix: @"Data"]) [filter setValue: [NSData dataWithBytes: cube length: sizeof cube] forKey: key];
    }
    return filter;
}

static void ask(NSString *name) {
    CIFilter *filter = filled(name);
    NSDictionary *attributes = filter.attributes;
    printf("filter %s | %s | %s\n", name.UTF8String, said([attributes objectForKey: kCIAttributeFilterDisplayName]).UTF8String,
           [[[attributes objectForKey: kCIAttributeFilterCategories] sortedArrayUsingSelector: @selector(compare:)] componentsJoinedByString: @" "].UTF8String);
    for (NSString *key in [filter.inputKeys sortedArrayUsingSelector: @selector(compare:)]) {
        NSDictionary *a = [attributes objectForKey: key];
        printf("key %s %s |", name.UTF8String, key.UTF8String);
        for (NSString *k in @[kCIAttributeClass, kCIAttributeType, kCIAttributeDefault, kCIAttributeIdentity, kCIAttributeMin, kCIAttributeMax, kCIAttributeSliderMin, kCIAttributeSliderMax])
            printf(" %s |", said([a objectForKey: k]).UTF8String);
        printf("\n");
    }
    values(raw, name, filter.outputImage);
    values(managed, [name stringByAppendingString: @" managed"], filter.outputImage);
    for (NSString *key in [filter.inputKeys sortedArrayUsingSelector: @selector(compare:)]) {
        NSDictionary *a = [attributes objectForKey: key];
        NSNumber *low = [a objectForKey: kCIAttributeSliderMin], *high = [a objectForKey: kCIAttributeSliderMax];
        if (![[a objectForKey: kCIAttributeClass] isEqual: @"NSNumber"] || ![low isKindOfClass: [NSNumber class]] || ![high isKindOfClass: [NSNumber class]])
            continue;
        double from = low.doubleValue, to = high.doubleValue;
        if (to > 40 && from >= 0 && ([key hasSuffix: @"adius"] || [key hasSuffix: @"idth"] || [key hasSuffix: @"eight"] || [key hasSuffix: @"ength"]))
            to = 40;
        if ([key isEqual: @"inputScaleFactor"]) to = MIN(to, 4);
        for (int i = 1; i <= 3; i++) {
            @autoreleasepool {
                CIFilter *one = filled(name);
                NSString *text = [NSString stringWithFormat: @"%.4g", from + (to - from) * i / 4];
                [one setValue: [NSNumber numberWithDouble: text.doubleValue] forKey: key];
                values(raw, [NSString stringWithFormat: @"%@ %@=%@", name, key, text], one.outputImage);
            }
        }
    }
}

static void sizeOf(const char *what, CGImageRef image) {
    if (image) printf("fact %s | %zu x %zu\n", what, CGImageGetWidth(image), CGImageGetHeight(image));
    else printf("fact %s | nil\n", what);
}

// What the documentation leaves open about pictures and contexts.
static void facts(void) {
    CIImage *image = picture(0);
    sizeOf("createCGImage of the whole", [managed createCGImage: image fromRect: image.extent]);
    sizeOf("createCGImage that reaches beyond the extent", [managed createCGImage: image fromRect: CGRectMake(-10, -10, 100, 100)]);
    sizeOf("createCGImage beside the extent", [managed createCGImage: image fromRect: CGRectMake(200, 200, 10, 10)]);
    sizeOf("createCGImage of an empty rectangle", [managed createCGImage: image fromRect: CGRectMake(5, 5, 0, 10)]);
    sizeOf("createCGImage of broken numbers", [managed createCGImage: image fromRect: CGRectMake(0.5, 0.5, 10.2, 10.2)]);
    CIImage *moved = [image imageByApplyingTransform: CGAffineTransformMakeTranslation(10, 20)];
    moved = [moved imageByCroppingToRect: CGRectMake(12, 24, 30, 16)];
    for (int i = 1; i <= 8; i++)
        values(raw, [NSString stringWithFormat: @"fact orientation %d", i], [moved imageByApplyingOrientation: i]);
    CIImage *endless = [CIImage imageWithColor: [CIColor colorWithRed: 1 green: 0.5 blue: 0.25 alpha: 0.5]];
    NSCIImageRep *rep = [NSCIImageRep imageRepWithCIImage: endless];
    printf("fact NSCIImageRep of an endless picture | %g x %g, %ld x %ld\n", rep.size.width, rep.size.height, (long) rep.pixelsWide, (long) rep.pixelsHigh);
    values(managed, @"fact a colour, managed", endless);
    values(raw, @"fact a colour, raw", endless);
    for (NSNumber *odd in @[@(NAN), @(INFINITY), @-5, @1e9]) {
        CIFilter *blur = [CIFilter filterWithName: @"CIGaussianBlur"];
        [blur setDefaults];
        [blur setValue: image forKey: @"inputImage"];
        [blur setValue: odd forKey: @"inputRadius"];
        printf("fact blur with radius %s | %s\n", odd.description.UTF8String, sayRect(blur.outputImage.extent).UTF8String);
    }
    for (NSNumber *version in @[@0, @1, @40, @41])
        printf("fact CIQRCodeDescriptor with version %d | %s\n", version.intValue,
               [[[CIQRCodeDescriptor alloc] initWithPayload: [NSData dataWithBytes: "abcdefghijklmnopqrstuvwxyz" length: 26] symbolVersion: version.intValue maskPattern: 0 errorCorrectionLevel: CIQRCodeErrorCorrectionLevelM] autorelease] ? "made" : "nil");
    // The keys of an archive tell what is stored.
    for (id object in @[[CIColor colorWithRed: 0.1 green: 0.2 blue: 0.3 alpha: 0.4], [CIVector vectorWithX: 1 Y: 2 Z: 3 W: 4]]) {
        NSData *data = [NSKeyedArchiver archivedDataWithRootObject: object requiringSecureCoding: NO error: NULL];
        NSDictionary *list = [NSPropertyListSerialization propertyListWithData: data options: 0 format: NULL error: NULL];
        id first = [[list objectForKey: @"$objects"] count] > 1 ? [[list objectForKey: @"$objects"] objectAtIndex: 1] : nil;
        printf("fact archive of %s |", [NSStringFromClass([object class]) UTF8String]);
        if ([first isKindOfClass: [NSDictionary class]])
            for (NSString *key in [[first allKeys] sortedArrayUsingSelector: @selector(compare:)])
                if (![key hasPrefix: @"$"]) {
                    // Strings and objects are numbers of other entries: "<CFKeyedArchiverUID ...>{value = 2}".
                    id value = [first objectForKey: key];
                    NSRange at = [[value description] rangeOfString: @"value = "];
                    if (![value isKindOfClass: [NSNumber class]] && ![value isKindOfClass: [NSString class]] && at.length)
                        value = [[list objectForKey: @"$objects"] objectAtIndex: [[[value description] substringFromIndex: NSMaxRange(at)] intValue]];
                    printf(" %s=%s", key.UTF8String, said(value).UTF8String);
                }
        printf("\n");
    }
    // Codes, module by module.
    for (NSString *name in @[@"CIQRCodeGenerator", @"CIAztecCodeGenerator", @"CIPDF417BarcodeGenerator", @"CICode128BarcodeGenerator"]) {
        CIFilter *filter = [CIFilter filterWithName: name];
        [filter setDefaults];
        [filter setValue: [@"hello" dataUsingEncoding: NSASCIIStringEncoding] forKey: @"inputMessage"];
        CIImage *code = filter.outputImage;
        int w = (int) code.extent.size.width, h = (int) code.extent.size.height;
        printf("fact %s | %s |", name.UTF8String, sayRect(code.extent).UTF8String);
        if (w > 0 && h > 0 && w < 600 && h < 600) {
            uint8_t *bytes = calloc((size_t) w * h, 4);
            [raw render: code toBitmap: bytes rowBytes: w * 4 bounds: code.extent format: kCIFormatRGBA8 colorSpace: nil];
            for (int y = 0; y < h; y++) {
                printf(" ");
                for (int x = 0; x < w; x++) printf("%d", bytes[(y * w + x) * 4] < 128);
            }
            free(bytes);
        }
        printf("\n");
    }
}

int main(int argc, char **argv) {
    @autoreleasepool {
        setvbuf(stdout, NULL, _IOLBF, 0);
        NSArray *names = [[CIFilter filterNamesInCategory: nil] sortedArrayUsingSelector: @selector(compare:)];
        if (argc == 1) {
            NSProcessInfo *info = [NSProcessInfo processInfo];
            printf("macOS %s, %lu filters\n", info.operatingSystemVersionString.UTF8String, (unsigned long) names.count);
            // Each in a program of its own: what one of them does to a program doesn't end the others.
            for (long i = -1; i < (long) names.count; i++) {
                char number[24];
                snprintf(number, sizeof number, "%ld", i);
                char *arguments[] = {argv[0], number, NULL};
                pid_t child;
                int status = 0;
                if (posix_spawn(&child, argv[0], NULL, NULL, arguments, environ) != 0) return 1;
                waitpid(child, &status, 0);
                if (status) printf("ended | %s | %s %d\n", i < 0 ? "facts" : [[names objectAtIndex: i] UTF8String], WIFSIGNALED(status) ? "signal" : "exit", WIFSIGNALED(status) ? WTERMSIG(status) : WEXITSTATUS(status));
            }
            return 0;
        }
        alarm(60);
        raw = [[CIContext contextWithOptions: @{kCIContextWorkingColorSpace: [NSNull null], kCIContextOutputColorSpace: [NSNull null], kCIContextUseSoftwareRenderer: @YES}] retain];
        managed = [[CIContext contextWithOptions: @{kCIContextUseSoftwareRenderer: @YES}] retain];
        @try {
            long i = atol(argv[1]);
            if (i < 0) facts();
            else ask([names objectAtIndex: i]);
        } @catch (NSException *e) {
            printf("raised | %s | %s\n", argv[1], e.name.UTF8String);
        }
    }
    return 0;
}
