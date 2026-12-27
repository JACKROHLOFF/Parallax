// What the packages for upstream guess outside of Core Image: network listeners, downloads, reading of codes and text, names of ScreenCaptureKit.
// Build: xcrun clang -w -fblocks -framework AppKit -framework CoreImage -framework Vision -framework Network -framework ScreenCaptureKit package-values.m -o /tmp/package-values
// Run:   /tmp/package-values > package-values.macos     (a minute; macOS may ask for the local network, for the browser: either answer is an answer)
#import <AppKit/AppKit.h>
#import <CoreImage/CoreImage.h>
#import <Network/Network.h>
#import <ScreenCaptureKit/ScreenCaptureKit.h>
#import <Vision/Vision.h>
#include <objc/runtime.h>
#include <spawn.h>
#include <sys/wait.h>

extern char **environ;
static dispatch_queue_t q;

static nw_parameters_t tcp(void) {
    return nw_parameters_create_secure_tcp(NW_PARAMETERS_DISABLE_PROTOCOL, NW_PARAMETERS_DEFAULT_CONFIGURATION);
}

static void states(nw_listener_t l, const char *what) {
    nw_listener_set_queue(l, q);
    nw_listener_set_state_changed_handler(l, ^(nw_listener_state_t s, nw_error_t e) {
        printf("  %s: state %d, error domain %d code %d, port %s\n", what, s, e ? nw_error_get_error_domain(e) : 0, e ? nw_error_get_error_code(e) : 0, nw_listener_get_port(l) ? "known" : "0");
    });
}

static void network(void) {
    nw_listener_t l = nw_listener_create(tcp());
    states(l, "without a connection handler");
    printf("port before the start: %s\n", nw_listener_get_port(l) ? "known" : "0");
    nw_listener_start(l);
    sleep(1);
    nw_listener_cancel(l);
    sleep(1);
    nw_parameters_t p = tcp();
    nw_parameters_set_local_endpoint(p, nw_endpoint_create_host("127.0.0.1", "47311"));
    l = nw_listener_create_with_port("47312", p);
    printf("a port that contradicts the local endpoint: %s\n", l ? "a listener" : "NULL");
    if (l) {
        states(l, "contradicting");
        nw_listener_set_new_connection_handler(l, ^(nw_connection_t c) {});
        nw_listener_start(l);
        sleep(1);
        printf("its port: %d\n", nw_listener_get_port(l));
        nw_listener_cancel(l);
    }
    for (NSString *port in @[@"", @"0", @"http", @"70000", @"-1", @"nonsense"]) {
        l = nw_listener_create_with_port(port.UTF8String, tcp());
        printf("port \"%s\": %s\n", port.UTF8String, l ? "a listener" : "NULL");
    }
}

static void browser(void) {
    char name[64];
    snprintf(name, sizeof name, "Darling Test %d", getpid());
    NSString *own = [@(name) retain];
    nw_browser_t b = nw_browser_create(nw_browse_descriptor_create_bonjour_service("_darlingtest._tcp", NULL), tcp());
    nw_browser_set_queue(b, q);
    nw_browser_set_state_changed_handler(b, ^(nw_browser_state_t s, nw_error_t e) { printf("  browser state %d, error %d\n", s, e ? nw_error_get_error_code(e) : 0); });
    nw_browser_set_browse_results_changed_handler(b, ^(nw_browse_result_t old, nw_browse_result_t new, bool complete) {
        nw_endpoint_t e = nw_browse_result_copy_endpoint(new ?: old);
        if ([@(nw_endpoint_get_bonjour_service_name(e) ?: "") isEqual: own])
            printf("  browser: old %d new %d changes 0x%llx complete %d, on %zu interfaces\n", old != NULL, new != NULL, (unsigned long long) nw_browse_result_get_changes(old, new), complete,
                   new ? nw_browse_result_get_interfaces_count(new) : 0);
    });
    nw_browser_start(b);
    nw_listener_t l = nw_listener_create(tcp());
    states(l, "advertising");
    nw_listener_set_new_connection_handler(l, ^(nw_connection_t c) {});
    nw_listener_set_advertise_descriptor(l, nw_advertise_descriptor_create_bonjour_service(name, "_darlingtest._tcp", NULL));
    nw_listener_set_advertised_endpoint_changed_handler(l, ^(nw_endpoint_t e, bool added) { printf("  listener: %s\n", added ? "advertised" : "withdrawn"); });
    nw_listener_start(l);
    sleep(4);
    printf("the descriptor is taken away\n");
    nw_listener_set_advertise_descriptor(l, NULL);
    sleep(12);
    printf("the listener ends\n");
    nw_listener_cancel(l);
    sleep(6);
}

@interface Watcher : NSObject <NSURLSessionDownloadDelegate>
@end
@implementation Watcher
- (void)URLSession:(NSURLSession *)s downloadTask:(NSURLSessionDownloadTask *)t didFinishDownloadingToURL:(NSURL *)u { printf("  finished\n"); }
@end

static void addresses(void) {
    for (NSString *text in @[@"data:text/plain;base64,aGVsbG8=", @"data:,hello", @"data:text/plain", @"data:", @"data:text/html;charset=utf-8,%3Cb%3E", @"data:;base64,!!!", @"data:text/plain;base64,aGVsbG8",
                             @"data:TEXT/Plain;charset=\"utf-8\",a%20b%zz", @"file:///no/such/file", @"file:///", @"file:///etc", @"about:blank", @"nonsense:thing"]) {
        dispatch_semaphore_t done = dispatch_semaphore_create(0);
        NSURL *url = [NSURL URLWithString: text];
        if (!url) {
            printf("%s: no NSURL\n", text.UTF8String);
            continue;
        }
        [[[NSURLSession sharedSession] dataTaskWithURL: url completionHandler: ^(NSData *data, NSURLResponse *r, NSError *e) {
            printf("%s: %ld bytes, %s, type %s, encoding %s, expected %lld, name %s, error %s %ld under %s %ld\n", text.UTF8String, data ? (long) data.length : -1, r ? class_getName([r class]) : "no response",
                   r.MIMEType.UTF8String ?: "-", r.textEncodingName.UTF8String ?: "-", r ? r.expectedContentLength : 0, [text hasPrefix: @"file"] ? "-" : r.suggestedFilename.UTF8String ?: "-", e.domain.UTF8String ?: "-", (long) e.code,
                   [[e.userInfo objectForKey: NSUnderlyingErrorKey] domain].UTF8String ?: "-", (long) [[e.userInfo objectForKey: NSUnderlyingErrorKey] code]);
            dispatch_semaphore_signal(done);
        }] resume];
        dispatch_semaphore_wait(done, dispatch_time(DISPATCH_TIME_NOW, 5 * NSEC_PER_SEC));
    }
}

static CGImageRef draw(int width, int height, void (^body)(CGContextRef)) {
    CGColorSpaceRef space = CGColorSpaceCreateDeviceRGB();
    CGContextRef context = CGBitmapContextCreate(NULL, width, height, 8, 0, space, kCGImageAlphaPremultipliedLast);
    CGContextSetGrayFillColor(context, 1, 1);
    CGContextFillRect(context, CGRectMake(0, 0, width, height));
    [NSGraphicsContext setCurrentContext: [NSGraphicsContext graphicsContextWithCGContext: context flipped: NO]];
    body(context);
    return CGBitmapContextCreateImage(context);
}

static NSString *place(CGRect r, double w, double h) {
    return [NSString stringWithFormat: @"%.1f %.1f %.1f %.1f", r.origin.x * w, r.origin.y * h, r.size.width * w, r.size.height * h];
}

static void codes(void) {
    for (NSArray *kind in @[@[@"CIQRCodeGenerator", @"https://example.org/?a=1"], @[@"CIQRCodeGenerator", @"12345"], @[@"CIQRCodeGenerator", @"gr\u00fcn"], @[@"CICode128BarcodeGenerator", @"ABC-1234"],
                             @[@"CICode128BarcodeGenerator", @"123456"], @[@"CIAztecCodeGenerator", @"Aztec 77"], @[@"CIPDF417BarcodeGenerator", @"Boarding pass 12A"]]) {
        CIFilter *filter = [CIFilter filterWithName: kind[0]];
        [filter setValue: [kind[1] dataUsingEncoding: NSISOLatin1StringEncoding] forKey: @"inputMessage"];
        CIImage *image = [filter.outputImage imageByApplyingTransform: CGAffineTransformMakeScale(4, 4)];
        CGRect e = image.extent;
        CGImageRef code = [[CIContext contextWithOptions: nil] createCGImage: image fromRect: e];
        CGImageRef page = draw(800, 600, ^(CGContextRef c) {
            CGContextSetInterpolationQuality(c, kCGInterpolationNone);
            CGContextDrawImage(c, CGRectMake(100, 50, e.size.width, e.size.height), code);
        });
        VNDetectBarcodesRequest *request = [VNDetectBarcodesRequest new];
        NSError *error = nil;
        [[[VNImageRequestHandler alloc] initWithCGImage: page options: @{}] performRequests: @[request] error: &error];
        printf("%s \"%s\", drawn at 100 50 %g %g: %lu found, error %ld\n", [kind[0] UTF8String], [kind[1] UTF8String], e.size.width, e.size.height, (unsigned long) request.results.count, (long) error.code);
        for (VNBarcodeObservation *found in request.results) {
            printf("  %s \"%s\" confidence %g at %s corners %s %s %s %s\n", found.symbology.UTF8String, found.payloadStringValue.UTF8String ?: "nil", found.confidence, place(found.boundingBox, 800, 600).UTF8String,
                   NSStringFromPoint(found.topLeft).UTF8String, NSStringFromPoint(found.topRight).UTF8String, NSStringFromPoint(found.bottomRight).UTF8String, NSStringFromPoint(found.bottomLeft).UTF8String);
            printf("  payloadData %s\n", found.payloadData.description.UTF8String ?: "nil");
            CIBarcodeDescriptor *d = found.barcodeDescriptor;
            printf("  descriptor %s", d ? class_getName([d class]) : "nil");
            if ([d isKindOfClass: [CIQRCodeDescriptor class]])
                printf(" version %ld mask %d level %ld payload %s", (long) [(CIQRCodeDescriptor *) d symbolVersion], [(CIQRCodeDescriptor *) d maskPattern], (long) [(CIQRCodeDescriptor *) d errorCorrectionLevel],
                       [(CIQRCodeDescriptor *) d errorCorrectedPayload].description.UTF8String);
            printf("\n");
        }
    }
}

static void text(void) {
    CGImageRef page = draw(640, 240, ^(CGContextRef c) {
        for (int i = 0; i < 5; i++)
            [@[@"The quick brown fox jumps", @"Invoice 2024-117", @"xq7 Zv0O lI1|", @"tiny words down here", @"Total: 42.50 EUR"][i] drawAtPoint: NSMakePoint(40, 190 - 42 * i)
                withAttributes: @{NSFontAttributeName: [NSFont systemFontOfSize: (CGFloat[]) {18, 24, 14, 7, 12}[i]]}];
    });
    for (int fast = 0; fast < 2; fast++)
        for (NSArray *languages in @[@[], @[@"en-US"], @[@"th-TH"], @[@"xx-XX"], @[@"de-DE", @"en-US"]]) {
            VNRecognizeTextRequest *request = [VNRecognizeTextRequest new];
            request.recognitionLevel = fast;
            if (languages.count) request.recognitionLanguages = languages;
            NSError *error = nil;
            BOOL ok = [[[VNImageRequestHandler alloc] initWithCGImage: page options: @{}] performRequests: @[request] error: &error];
            printf("text, level %d, languages %s: %d, error %s %ld \"%s\"\n", fast, [languages componentsJoinedByString: @" "].UTF8String, ok, error.domain.UTF8String ?: "-", (long) error.code, error.localizedDescription.UTF8String ?: "");
            for (VNRecognizedTextObservation *o in request.results)
                printf("  \"%s\" confidence %g, observation %g, at %s\n", [o topCandidates: 1].firstObject.string.UTF8String, [o topCandidates: 1].firstObject.confidence, o.confidence, place(o.boundingBox, 640, 240).UTF8String);
        }
    VNRectangleObservation *box = [VNRectangleObservation observationWithBoundingBox: CGRectMake(0, 0, 1, 1)];
    printf("an observation made by hand: confidence %g, revision %lu, a copy is %s\n", box.confidence, (unsigned long) box.requestRevision, [box copy] == box ? "the same object" : "another one");
    printf("VNRequest: current revision %lu, supported %s\n", (unsigned long) [VNRequest currentRevision], [VNRequest supportedRevisions].description.UTF8String);
    // The orientation that a file names: upside down.
    CGImageRef turned = draw(400, 80, ^(CGContextRef c) {
        CGContextTranslateCTM(c, 400, 80);
        CGContextRotateCTM(c, M_PI);
        [@"Upside down again" drawAtPoint: NSMakePoint(30, 30) withAttributes: @{NSFontAttributeName: [NSFont systemFontOfSize: 20]}];
    });
    NSMutableData *file = [NSMutableData data];
    CGImageDestinationRef to = CGImageDestinationCreateWithData((CFMutableDataRef) file, CFSTR("public.jpeg"), 1, NULL);
    CGImageDestinationAddImage(to, turned, (CFDictionaryRef) @{(id) kCGImagePropertyOrientation: @3});
    CGImageDestinationFinalize(to);
    for (int given = 0; given < 2; given++) {
        VNRecognizeTextRequest *request = [VNRecognizeTextRequest new];
        VNImageRequestHandler *handler = given ? [[VNImageRequestHandler alloc] initWithData: file orientation: kCGImagePropertyOrientationUp options: @{}] : [[VNImageRequestHandler alloc] initWithData: file options: @{}];
        [handler performRequests: @[request] error: NULL];
        printf("a file that says it is upside down, %s:", given ? "handler told it is upright" : "handler told nothing");
        for (VNRecognizedTextObservation *o in request.results) printf(" \"%s\" at %s", [o topCandidates: 1].firstObject.string.UTF8String, place(o.boundingBox, 400, 80).UTF8String);
        printf("\n");
    }
}

static void names(void) {
#define SAY(name) printf("%s = \"%s\"\n", #name, [(id) name description].UTF8String)
    SAY(SCStreamFrameInfoStatus); SAY(SCStreamFrameInfoDisplayTime); SAY(SCStreamFrameInfoScaleFactor); SAY(SCStreamFrameInfoContentScale); SAY(SCStreamFrameInfoContentRect); SAY(SCStreamFrameInfoBoundingRect);
    SAY(SCStreamFrameInfoScreenRect); SAY(SCStreamFrameInfoDirtyRects); SAY(SCStreamFrameInfoPresenterOverlayContentRect); SAY(SCStreamErrorDomain);
    SCStreamConfiguration *c = [SCStreamConfiguration new];
    printf("a new configuration: %zu x %zu, interval %lld/%d, format 0x%x, fits %d, cursor %d, queue %ld, resolution %ld\n", c.width, c.height, c.minimumFrameInterval.value, c.minimumFrameInterval.timescale, c.pixelFormat,
           c.scalesToFit, c.showsCursor, (long) c.queueDepth, (long) c.captureResolution);
}

int main(int argc, char **argv) {
    @autoreleasepool {
        setvbuf(stdout, NULL, _IOLBF, 0);
        const char *parts[] = {"names", "addresses", "codes", "text", "network", "browser"};
        void (*ask[])(void) = {names, addresses, codes, text, network, browser};
        if (argc == 1) {
            printf("macOS %s\n", [[NSProcessInfo processInfo] operatingSystemVersionString].UTF8String);
            for (int i = 0; i < 6; i++) {
                pid_t child;
                int status = 0;
                printf("== %s\n", parts[i]);
                char *arguments[] = {argv[0], (char *) parts[i], NULL};
                if (posix_spawn(&child, argv[0], NULL, NULL, arguments, environ) != 0) return 1;
                waitpid(child, &status, 0);
                if (status) printf("ended by %d\n", status);
            }
            return 0;
        }
        alarm(60);
        q = dispatch_queue_create("asked", NULL);
        for (int i = 0; i < 6; i++)
            if (strcmp(argv[1], parts[i]) == 0) ask[i]();
    }
    return 0;
}
