// What Vision says exactly: for text its place, confidence and candidates in several sizes and pictures; for codes everything an observation has; which error comes back for what isn't a picture, an empty region, an unknown request,
// a language that isn't there; whether the orientation in a file counts. All pictures are made here.
// Build: xcrun clang -w -framework AppKit -framework CoreImage -framework Vision -framework ImageIO vision-details.m
#import <AppKit/AppKit.h>
#import <CoreImage/CoreImage.h>
#import <ImageIO/ImageIO.h>
#import <Vision/Vision.h>
#include <spawn.h>
#include <stdio.h>
#include <sys/wait.h>
static CGImageRef draw(int w, int h, BOOL dark, void (^body)(CGContextRef)) {
    CGColorSpaceRef space = CGColorSpaceCreateDeviceRGB(); CGContextRef c = CGBitmapContextCreate(NULL, w, h, 8, 0, space, kCGImageAlphaPremultipliedLast);
    CGContextSetGrayFillColor(c, dark ? 0.12 : 1, 1); CGContextFillRect(c, CGRectMake(0, 0, w, h));
    [NSGraphicsContext saveGraphicsState]; [NSGraphicsContext setCurrentContext: [NSGraphicsContext graphicsContextWithCGContext: c flipped: NO]]; body(c); [NSGraphicsContext restoreGraphicsState];
    return CGBitmapContextCreateImage(c);
}
static NSString *rect(CGRect r, double w, double h) { return [NSString stringWithFormat: @"%.2f %.2f %.2f %.2f", r.origin.x * w, r.origin.y * h, r.size.width * w, r.size.height * h]; }
static NSString *hex(NSData *d) { NSMutableString *s = [NSMutableString string]; for (NSUInteger i = 0; i < d.length; i++) [s appendFormat: @"%02x", ((const unsigned char *)d.bytes)[i]]; return s; }
static NSString *why(NSError *e) { return e ? [NSString stringWithFormat: @"%@ %ld \"%@\"%@", e.domain, (long)e.code, e.localizedDescription, e.userInfo[NSUnderlyingErrorKey] ? [@" under it: " stringByAppendingString: why(e.userInfo[NSUnderlyingErrorKey])] : @""] : @"no error"; }
static void readText(NSString *what, VNImageRequestHandler *handler, double w, double h, void (^with)(VNRecognizeTextRequest *)) {
    __block int called = 0; __block NSError *told = nil;
    VNRecognizeTextRequest *r = [[VNRecognizeTextRequest alloc] initWithCompletionHandler: ^(VNRequest *q, NSError *e) { called++; told = [e retain]; }];
    if (with) with(r);
    NSError *e = nil; BOOL ok = [handler performRequests: @[r] error: &e];
    printf("text %s | performed %d, %s | handler called %d with %s | %s\n", what.UTF8String, ok, why(e).UTF8String, called, why(told).UTF8String, r.results ? [NSString stringWithFormat: @"%lu lines", (unsigned long)r.results.count].UTF8String : "results nil");
    for (VNRecognizedTextObservation *o in r.results) {
        VNRecognizedText *t = [o topCandidates: 1].firstObject;
        printf("    \"%s\" confidence %g, observation %g, box %s, corners %.2f %.2f / %.2f %.2f / %.2f %.2f / %.2f %.2f, candidates %lu\n", t.string.UTF8String, t.confidence, o.confidence, rect(o.boundingBox, w, h).UTF8String,
               o.topLeft.x * w, o.topLeft.y * h, o.topRight.x * w, o.topRight.y * h, o.bottomRight.x * w, o.bottomRight.y * h, o.bottomLeft.x * w, o.bottomLeft.y * h, (unsigned long)[o topCandidates: 10].count);
    }
}
// Asked in a program of its own, because macOS may end it.
static void alone(const char *self, char *what) {
    fflush(stdout); pid_t child; char *args[] = {(char *)self, what, NULL}; extern char **environ; int how = 0;
    posix_spawn(&child, self, NULL, NULL, args, environ); waitpid(child, &how, 0);
    printf("  %s: %s %d\n", what, WIFSIGNALED(how) ? "the program was ended by signal" : "the program went on and returned", WIFSIGNALED(how) ? WTERMSIG(how) : WEXITSTATUS(how));
}
static int region(const char *what) {
    CGRect r = !strncmp(what, "zero", 4) ? CGRectZero : !strncmp(what, "point", 5) ? CGRectMake(0.5, 0.5, 0, 0) : !strncmp(what, "line", 4) ? CGRectMake(0, 0.5, 1, 0) : CGRectMake(0.5, 0.5, 0.001, 0.001);
    CGImageRef page = draw(640, 240, NO, ^(CGContextRef c) { [@"The quick brown fox" drawAtPoint: NSMakePoint(40, 160) withAttributes: @{NSFontAttributeName: [NSFont fontWithName: @"Helvetica" size: 18]}]; });
    __block int called = 0; __block NSError *told = nil; void (^handler)(VNRequest *, NSError *) = ^(VNRequest *q, NSError *e) { called++; told = [e retain]; };
    VNImageBasedRequest *q = strstr(what, "text") ? [[VNRecognizeTextRequest alloc] initWithCompletionHandler: handler] : strstr(what, "codes") ? [[VNDetectBarcodesRequest alloc] initWithCompletionHandler: handler]
        : strstr(what, "faces") ? [[VNDetectFaceRectanglesRequest alloc] initWithCompletionHandler: handler] : [[VNDetectRectanglesRequest alloc] initWithCompletionHandler: handler];
    q.regionOfInterest = r; NSError *e = nil; BOOL ok = [[[VNImageRequestHandler alloc] initWithCGImage: page options: @{}] performRequests: @[q] error: &e];
    printf("region %s | performed %d, %s | handler called %d with %s, the same error %d | %s\n", what, ok, why(e).UTF8String, called, why(told).UTF8String, told == e, q.results ? [NSString stringWithFormat: @"%lu results", (unsigned long)q.results.count].UTF8String : "results nil");
    return 0;
}
int main(int argc, char **argv) {
    @autoreleasepool {
        setvbuf(stdout, NULL, _IOLBF, 0);
        if (argc > 1) return region(argv[1]);(stdout, NULL, _IOLBF, 0);
        printf("macOS %s\n", NSProcessInfo.processInfo.operatingSystemVersionString.UTF8String);
        VNRecognizeTextRequest *t = [VNRecognizeTextRequest new];
        printf("languages accurate: %s\n", [[t supportedRecognitionLanguagesAndReturnError: NULL] componentsJoinedByString: @" "].UTF8String); t.recognitionLevel = 1;
        printf("languages fast: %s\n", [[t supportedRecognitionLanguagesAndReturnError: NULL] componentsJoinedByString: @" "].UTF8String);
        for (NSNumber *size in @[@9, @12, @18, @24, @48]) for (int dark = 0; dark < 2; dark++) {
            CGImageRef page = draw(640, 240, dark, ^(CGContextRef c) {
                NSDictionary *look = @{NSFontAttributeName: [NSFont fontWithName: @"Helvetica" size: size.doubleValue], NSForegroundColorAttributeName: dark ? NSColor.whiteColor : NSColor.blackColor};
                [@"The quick brown fox" drawAtPoint: NSMakePoint(40, 160) withAttributes: look]; [@"Invoice 2024-117" drawAtPoint: NSMakePoint(40, 60) withAttributes: look]; });
            readText([NSString stringWithFormat: @"Helvetica %@%s", size, dark ? " on dark" : ""], [[VNImageRequestHandler alloc] initWithCGImage: page options: @{}], 640, 240, nil);
            if (!dark && size.intValue == 18) {
                VNImageRequestHandler *h = [[VNImageRequestHandler alloc] initWithCGImage: page options: @{}];
                readText(@"the same, fast", h, 640, 240, ^(VNRecognizeTextRequest *r) { r.recognitionLevel = 1; });
                readText(@"the same, without language correction", h, 640, 240, ^(VNRecognizeTextRequest *r) { r.usesLanguageCorrection = NO; });
                readText(@"the same, a language that doesn't exist", h, 640, 240, ^(VNRecognizeTextRequest *r) { r.recognitionLanguages = @[@"xx-XX"]; });
                readText(@"the same, French", h, 640, 240, ^(VNRecognizeTextRequest *r) { r.recognitionLanguages = @[@"fr-FR"]; });
                readText(@"the same, no languages", h, 640, 240, ^(VNRecognizeTextRequest *r) { r.recognitionLanguages = @[]; });
                readText(@"the same, text at least half as high as the picture", h, 640, 240, ^(VNRecognizeTextRequest *r) { r.minimumTextHeight = 0.5; });
                readText(@"the same, a region without text", h, 640, 240, ^(VNRecognizeTextRequest *r) { r.regionOfInterest = CGRectMake(0.8, 0, 0.2, 0.2); });
                readText(@"the same, the upper half", h, 640, 240, ^(VNRecognizeTextRequest *r) { r.regionOfInterest = CGRectMake(0, 0.5, 1, 0.5); });
            }
        }
        for (NSString *kind in @[@"text", @"codes", @"faces", @"rectangles"]) for (NSString *size in @[@"zero", @"point", @"line", @"tiny"]) alone(argv[0], (char *)[NSString stringWithFormat: @"%@ %@", size, kind].UTF8String);
        // words that are hard to read: what the confidences are
        CGImageRef hard = draw(640, 240, NO, ^(CGContextRef c) {
            [@"faint words here" drawAtPoint: NSMakePoint(40, 180) withAttributes: @{NSFontAttributeName: [NSFont fontWithName: @"Helvetica" size: 18], NSForegroundColorAttributeName: [NSColor colorWithWhite: 0.9 alpha: 1]}];
            [@"xqzv kjhw rrtl" drawAtPoint: NSMakePoint(40, 120) withAttributes: @{NSFontAttributeName: [NSFont fontWithName: @"Helvetica" size: 18]}];
            [@"tiny little words" drawAtPoint: NSMakePoint(40, 60) withAttributes: @{NSFontAttributeName: [NSFont fontWithName: @"Helvetica" size: 6]}]; });
        readText(@"faint, nonsense and tiny", [[VNImageRequestHandler alloc] initWithCGImage: hard options: @{}], 640, 240, nil);
        // the orientation: in the call, in the file, both
        CGImageRef turned = draw(400, 80, NO, ^(CGContextRef c) { CGContextTranslateCTM(c, 400, 80); CGContextRotateCTM(c, M_PI); [@"Upside down again" drawAtPoint: NSMakePoint(30, 30) withAttributes: @{NSFontAttributeName: [NSFont fontWithName: @"Helvetica" size: 20]}]; });
        for (NSNumber *inside in @[@0, @1, @3]) {
            NSMutableData *file = [NSMutableData data]; CGImageDestinationRef d = CGImageDestinationCreateWithData((CFMutableDataRef)file, CFSTR("public.jpeg"), 1, NULL);
            CGImageDestinationAddImage(d, turned, (CFDictionaryRef)(inside.intValue ? @{(id)kCGImagePropertyOrientation: inside} : @{})); CGImageDestinationFinalize(d);
            readText([NSString stringWithFormat: @"upside down in a file with orientation %@, none given", inside], [[VNImageRequestHandler alloc] initWithData: file options: @{}], 400, 80, nil);
            readText([NSString stringWithFormat: @"upside down in a file with orientation %@, down given", inside], [[VNImageRequestHandler alloc] initWithData: file orientation: kCGImagePropertyOrientationDown options: @{}], 400, 80, nil);
            readText([NSString stringWithFormat: @"upside down in a file with orientation %@, up given", inside], [[VNImageRequestHandler alloc] initWithData: file orientation: kCGImagePropertyOrientationUp options: @{}], 400, 80, nil);
        }
        readText(@"no picture at all", [[VNImageRequestHandler alloc] initWithData: [NSData dataWithBytes: "no image" length: 8] options: @{}], 1, 1, nil);
        readText(@"empty data", [[VNImageRequestHandler alloc] initWithData: [NSData data] options: @{}], 1, 1, nil);
        readText(@"a file that isn't there", [[VNImageRequestHandler alloc] initWithURL: [NSURL fileURLWithPath: @"/no/such/picture.png"] options: @{}], 1, 1, nil);
        readText(@"a picture of one pixel", [[VNImageRequestHandler alloc] initWithCGImage: draw(1, 1, NO, ^(CGContextRef c) {}) options: @{}], 1, 1, nil);
        // Codes
        NSArray *kinds = @[@[@"CIQRCodeGenerator", @"https://example.org/?a=1"], @[@"CIQRCodeGenerator", @"12345"], @[@"CICode128BarcodeGenerator", @"ABC-1234"], @[@"CIAztecCodeGenerator", @"Aztec 77"], @[@"CIPDF417BarcodeGenerator", @"Boarding pass 12A"]];
        for (NSArray *kind in kinds) for (NSNumber *scale in @[@2, @4, @8]) {
            CIFilter *f = [CIFilter filterWithName: kind[0]]; [f setValue: [kind[1] dataUsingEncoding: NSISOLatin1StringEncoding] forKey: @"inputMessage"];
            CIImage *image = [f.outputImage imageByApplyingTransform: CGAffineTransformMakeScale(scale.doubleValue, scale.doubleValue)]; CGRect x = image.extent;
            CGImageRef code = [[CIContext contextWithOptions: nil] createCGImage: image fromRect: x];
            CGImageRef page = draw(1200, 700, NO, ^(CGContextRef c) { CGContextSetInterpolationQuality(c, 1); CGContextDrawImage(c, CGRectMake(100, 50, x.size.width, x.size.height), code); });
            VNDetectBarcodesRequest *r = [VNDetectBarcodesRequest new]; NSError *e = nil; BOOL ok = [[[VNImageRequestHandler alloc] initWithCGImage: page options: @{}] performRequests: @[r] error: &e];
            printf("code %s \"%s\" x%s at 100 50 %g %g | performed %d %s, %lu found\n", [kind[0] UTF8String], [kind[1] UTF8String], scale.stringValue.UTF8String, x.size.width, x.size.height, ok, why(e).UTF8String, (unsigned long)r.results.count);
            for (VNBarcodeObservation *o in r.results) {
                NSData *raw = o.payloadData; CIBarcodeDescriptor *d = o.barcodeDescriptor;
                printf("    %s, string %s, data %s (%lu), confidence %g, inverted %d, supplemental %s, box %s, corners %.1f %.1f / %.1f %.1f / %.1f %.1f / %.1f %.1f, descriptor %s", o.symbology.UTF8String, o.payloadStringValue.UTF8String ?: "nil",
                       raw ? hex(raw).UTF8String : "nil", (unsigned long)raw.length, o.confidence, o.isColorInverted, o.supplementalPayloadString.UTF8String ?: "nil", rect(o.boundingBox, 1200, 700).UTF8String,
                       o.topLeft.x * 1200, o.topLeft.y * 700, o.topRight.x * 1200, o.topRight.y * 700, o.bottomRight.x * 1200, o.bottomRight.y * 700, o.bottomLeft.x * 1200, o.bottomLeft.y * 700, d ? NSStringFromClass([d class]).UTF8String : "nil");
                if ([d isKindOfClass: [CIQRCodeDescriptor class]]) printf(" version %ld mask %d level %ld, %s", (long)[(CIQRCodeDescriptor *)d symbolVersion], [(CIQRCodeDescriptor *)d maskPattern], (long)[(CIQRCodeDescriptor *)d errorCorrectionLevel], hex([(CIQRCodeDescriptor *)d errorCorrectedPayload]).UTF8String);
                if ([d isKindOfClass: [CIAztecCodeDescriptor class]]) printf(" compact %d layers %ld words %ld", [(CIAztecCodeDescriptor *)d isCompact], (long)[(CIAztecCodeDescriptor *)d layerCount], (long)[(CIAztecCodeDescriptor *)d dataCodewordCount]);
                if ([d isKindOfClass: [CIPDF417CodeDescriptor class]]) printf(" compact %d rows %ld columns %ld", [(CIPDF417CodeDescriptor *)d isCompact], (long)[(CIPDF417CodeDescriptor *)d rowCount], (long)[(CIPDF417CodeDescriptor *)d columnCount]);
                printf("\n");
            }
            if (scale.intValue == 4) {
                r.symbologies = @[VNBarcodeSymbologyEAN13]; ok = [[[VNImageRequestHandler alloc] initWithCGImage: page options: @{}] performRequests: @[r] error: &e];
                printf("    only EAN-13 asked for: performed %d, %s\n", ok, r.results ? [NSString stringWithFormat: @"%lu found", (unsigned long)r.results.count].UTF8String : "results nil");
                if ([kind[0] isEqual: @"CIQRCodeGenerator"]) for (CIQRCodeFeature *q in [[CIDetector detectorOfType: CIDetectorTypeQRCode context: nil options: @{CIDetectorAccuracy: CIDetectorAccuracyHigh}] featuresInImage: [CIImage imageWithCGImage: page]])
                    printf("    CIDetector: %s \"%s\" bounds %s\n", q.type.UTF8String, q.messageString.UTF8String, NSStringFromRect(q.bounds).UTF8String);
            }
        }
        // Requests that nobody can answer
        CGImageRef page = draw(64, 64, NO, ^(CGContextRef c) {});
        for (Class c in @[[VNRequest class], [VNImageBasedRequest class]]) for (NSNumber *empty in @[@0, @1]) {
            __block int called = 0; __block NSError *told = nil; VNRequest *r = [[c alloc] initWithCompletionHandler: ^(VNRequest *q, NSError *x) { called++; told = [x retain]; }]; NSError *e = nil;
            if (empty.boolValue) { if (![r respondsToSelector: @selector(setRegionOfInterest:)]) continue; [(VNImageBasedRequest *)r setRegionOfInterest: CGRectZero]; }
            BOOL ok = NO; @try { ok = [[[VNImageRequestHandler alloc] initWithCGImage: page options: @{}] performRequests: @[r] error: &e]; } @catch (NSException *x) { printf("raises %s %s\n", x.name.UTF8String, x.reason.UTF8String); }
            printf("a bare %s%s | performed %d, %s | handler called %d with %s, the same error %d\n", NSStringFromClass(c).UTF8String, empty.boolValue ? " with an empty region" : "", ok, why(e).UTF8String, called, why(told).UTF8String, told == e);
        }
    }
    return 0;
}
