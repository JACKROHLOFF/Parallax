// hand: eyes and hands of the lab in its genuine macOS machine (mac-host/mac): what lab-input, sway and Tesseract do in the Linux one. Reads one command per line, answers each with one line of JSON.
//   windows                          every window of an ordinary app on the screen, from the front to the back
//   shot FILE X Y W H SCALE          what the screen shows there, as raw RGB rows; png FILE X Y W H SCALE: as a picture
//   words FILE W H                   the words in a raw picture, each with its place (Vision)
//   wallpaper                        one plain colour behind everything, the one that the hidden Linux desktop has
//   move X Y | click | double | right | down | up | drag X Y | scroll N | key cmd+shift+a | type TEXT | sleep MS     real events, as from a mouse and a keyboard
#import <AppKit/AppKit.h>
#import <ScreenCaptureKit/ScreenCaptureKit.h>
#import <Vision/Vision.h>

static CGPoint at;
static CGEventSourceRef source;

static void say(id what) { NSData *d = [NSJSONSerialization dataWithJSONObject:what options:NSJSONWritingFragmentsAllowed error:NULL]; fwrite(d.bytes, 1, d.length, stdout); fputc('\n', stdout); fflush(stdout); }

static id windows(void) {
    static NSSet *system; if (!system) system = [NSSet setWithArray:@[@"Window Server", @"Dock", @"Control Center", @"Notification Center", @"loginwindow", @"Spotlight", @"SystemUIServer", @"TextInputMenuAgent", @"WindowManager", @"Finder", @"Wallpaper", @"screencaptureui"]];
    NSMutableArray *out = [NSMutableArray array];
    for (NSDictionary *w in CFBridgingRelease(CGWindowListCopyWindowInfo(kCGWindowListOptionOnScreenOnly | kCGWindowListExcludeDesktopElements, kCGNullWindowID))) {
        if ([system containsObject:w[(id)kCGWindowOwnerName] ?: @""] || [w[(id)kCGWindowAlpha] doubleValue] < 0.05) continue;
        NSInteger layer = [w[(id)kCGWindowLayer] integerValue]; if (layer < 0 || layer == 24 || layer == 25) continue;  // the menu bar and what lies in it
        CGRect r = CGRectZero; CGRectMakeWithDictionaryRepresentation((CFDictionaryRef)w[(id)kCGWindowBounds], &r);
        [out addObject:@{@"app": w[(id)kCGWindowOwnerName] ?: @"", @"pid": w[(id)kCGWindowOwnerPID], @"title": w[(id)kCGWindowName] ?: @"", @"id": w[(id)kCGWindowNumber], @"layer": @(layer), @"area": @[@(r.origin.x), @(r.origin.y), @(r.size.width), @(r.size.height)]}];
    }
    return out;
}

static CGImageRef picture(CGRect r) {
    __block CGImageRef got = NULL; dispatch_semaphore_t done = dispatch_semaphore_create(0);
    [SCScreenshotManager captureImageInRect:r completionHandler:^(CGImageRef i, NSError *e) { if (i) got = CGImageRetain(i); else fprintf(stderr, "no picture: %s\n", e.description.UTF8String); dispatch_semaphore_signal(done); }];
    dispatch_semaphore_wait(done, dispatch_time(DISPATCH_TIME_NOW, 15 * NSEC_PER_SEC));
    return got;
}

static CGContextRef drawn(CGRect r, double scale) {
    CGImageRef i = picture(r); if (!i) return NULL;
    size_t w = round(r.size.width * scale), h = round(r.size.height * scale); CGColorSpaceRef space = CGColorSpaceCreateWithName(kCGColorSpaceSRGB);
    CGContextRef c = CGBitmapContextCreate(NULL, w, h, 8, w * 4, space, (CGBitmapInfo)kCGImageAlphaNoneSkipLast); CGColorSpaceRelease(space);
    CGContextSetInterpolationQuality(c, kCGInterpolationMedium); CGContextDrawImage(c, CGRectMake(0, 0, w, h), i); CGImageRelease(i);
    return c;
}

static id words(NSString *file, size_t w, size_t h) {
    NSData *raw = [NSData dataWithContentsOfFile:file]; if (raw.length < w * h * 3) return @[];
    CGColorSpaceRef space = CGColorSpaceCreateWithName(kCGColorSpaceSRGB); CGDataProviderRef p = CGDataProviderCreateWithCFData((CFDataRef)raw);
    CGImageRef i = CGImageCreate(w, h, 8, 24, w * 3, space, (CGBitmapInfo)0, p, NULL, NO, kCGRenderingIntentDefault); CGDataProviderRelease(p); CGColorSpaceRelease(space);
    VNRecognizeTextRequest *ask = [VNRecognizeTextRequest new]; ask.recognitionLevel = VNRequestTextRecognitionLevelAccurate; ask.usesLanguageCorrection = NO; ask.minimumTextHeight = 0;
    NSMutableArray *out = [NSMutableArray array]; NSUInteger line = 0;
    if ([[[VNImageRequestHandler alloc] initWithCGImage:i options:@{}] performRequests:@[ask] error:NULL]) for (VNRecognizedTextObservation *o in ask.results) {
        VNRecognizedText *t = [o topCandidates:1].firstObject; line++;
        [t.string enumerateSubstringsInRange:NSMakeRange(0, t.string.length) options:NSStringEnumerationByWords usingBlock:^(NSString *s, NSRange r, NSRange e, BOOL *stop) {
            VNRectangleObservation *b = [t boundingBoxForRange:r error:NULL]; CGRect q = b ? b.boundingBox : o.boundingBox;
            [out addObject:@{@"text": s, @"at": @[@(round(q.origin.x * w)), @(round((1 - CGRectGetMaxY(q)) * h)), @(round(q.size.width * w)), @(round(q.size.height * h))], @"line": [@(line) stringValue]}];
        }];
    }
    CGImageRelease(i); return out;
}

static void nap(double ms) { usleep(ms * 1000); }
static void mouse(CGEventType kind, CGMouseButton button, int clicks) {
    CGEventRef e = CGEventCreateMouseEvent(source, kind, at, button); if (clicks) CGEventSetIntegerValueField(e, kCGMouseEventClickState, clicks);
    CGEventPost(kCGHIDEventTap, e); CFRelease(e); nap(12);
}
static const char *plain = "asdfhgzxcv\0bqweryt123465=97-80]ou[ip\0lj'k;\\,/nm.\0 `", *above = "ASDFHGZXCV\0BQWERYT!@#$^%+(&_*)}OU{IP\0LJ\"K:|<?NM>\0 ~";
static int code(unichar c, BOOL *up) { for (int k = 0; k < 51; k++) { if (plain[k] && plain[k] == c) { *up = NO; return k; } if (above[k] && above[k] == c) { *up = YES; return k; } } return -1; }
static void press(int k, CGEventFlags flags, unichar c) {
    for (int down = 1; down >= 0; down--) { CGEventRef e = CGEventCreateKeyboardEvent(source, k, down); CGEventSetFlags(e, flags); if (c) CGEventKeyboardSetUnicodeString(e, 1, &c); CGEventPost(kCGHIDEventTap, e); CFRelease(e); nap(10); }
}
static void key(NSString *what) {
    NSDictionary *named = @{@"return": @36, @"enter": @36, @"tab": @48, @"space": @49, @"delete": @51, @"backspace": @51, @"escape": @53, @"esc": @53, @"left": @123, @"right": @124, @"down": @125, @"up": @126, @"home": @115, @"end": @119, @"pageup": @116, @"pagedown": @121, @"comma": @43, @"period": @47, @"f1": @122, @"f2": @120, @"f3": @99, @"f5": @96, @"f6": @97, @"f11": @103};
    NSArray *parts = [what componentsSeparatedByString:@"+"]; NSString *last = parts.lastObject; CGEventFlags flags = 0; BOOL up = NO;
    struct { NSString *name; CGEventFlags flag; int code; } mods[] = {{@"cmd", kCGEventFlagMaskCommand, 55}, {@"shift", kCGEventFlagMaskShift, 56}, {@"alt", kCGEventFlagMaskAlternate, 58}, {@"ctrl", kCGEventFlagMaskControl, 59}};
    int k = named[last] ? [named[last] intValue] : last.length ? code([last characterAtIndex:0], &up) : -1; if (k < 0) return;
    for (int i = 0; i < 4; i++) if ([parts containsObject:mods[i].name] || (i == 1 && up)) { flags |= mods[i].flag; CGEventRef e = CGEventCreateKeyboardEvent(source, mods[i].code, true); CGEventSetFlags(e, flags); CGEventPost(kCGHIDEventTap, e); CFRelease(e); nap(10); }
    press(k, flags, 0);
    for (int i = 3; i >= 0; i--) if (flags & mods[i].flag) { flags &= ~mods[i].flag; CGEventRef e = CGEventCreateKeyboardEvent(source, mods[i].code, false); CGEventSetFlags(e, flags); CGEventPost(kCGHIDEventTap, e); CFRelease(e); nap(10); }
}

static id obey(NSString *command) {
    NSRange r = [command rangeOfString:@" "]; NSString *w = r.length ? [command substringToIndex:r.location] : command, *rest = r.length ? [command substringFromIndex:NSMaxRange(r)] : @""; NSArray *f = [rest componentsSeparatedByString:@" "];
    double n[8] = {0}; for (NSUInteger i = 0; i < f.count && i < 8; i++) n[i] = [f[i] doubleValue];
    if ([w isEqual:@"windows"]) return windows();
    if ([w isEqual:@"wallpaper"]) {
        NSBitmapImageRep *r = [[NSBitmapImageRep alloc] initWithBitmapDataPlanes:NULL pixelsWide:64 pixelsHigh:64 bitsPerSample:8 samplesPerPixel:3 hasAlpha:NO isPlanar:NO colorSpaceName:NSDeviceRGBColorSpace bytesPerRow:192 bitsPerPixel:24];
        for (int i = 0; i < 64 * 64; i++) { r.bitmapData[i * 3] = 0xdf; r.bitmapData[i * 3 + 1] = 0xe8; r.bitmapData[i * 3 + 2] = 0xef; }
        NSString *file = [NSHomeDirectory() stringByAppendingPathComponent:@"Pictures/plain.png"]; [[r representationUsingType:NSBitmapImageFileTypePNG properties:@{}] writeToFile:file atomically:YES];
        NSError *e = nil; BOOL done = YES; for (NSScreen *screen in NSScreen.screens) done &= [NSWorkspace.sharedWorkspace setDesktopImageURL:[NSURL fileURLWithPath:file] forScreen:screen options:@{} error:&e];
        return done ? @YES : e.description;
    }
    if ([w isEqual:@"words"]) return words(f[0], n[1], n[2]);
    if ([w isEqual:@"shot"] || [w isEqual:@"png"]) {
        CGContextRef c = drawn(CGRectMake(n[1], n[2], n[3], n[4]), n[5] ?: 1); if (!c) return @NO;
        if ([w isEqual:@"png"]) { CGImageRef i = CGBitmapContextCreateImage(c); [[[[NSBitmapImageRep alloc] initWithCGImage:i] representationUsingType:NSBitmapImageFileTypePNG properties:@{}] writeToFile:f[0] atomically:YES]; CGImageRelease(i); }
        else { size_t count = CGBitmapContextGetWidth(c) * CGBitmapContextGetHeight(c); const uint8_t *from = CGBitmapContextGetData(c); NSMutableData *d = [NSMutableData dataWithLength:count * 3]; uint8_t *to = d.mutableBytes;
            for (size_t i = 0; i < count; i++) { to[i * 3] = from[i * 4]; to[i * 3 + 1] = from[i * 4 + 1]; to[i * 3 + 2] = from[i * 4 + 2]; } [d writeToFile:f[0] atomically:NO]; }
        CGContextRelease(c); return @YES;
    }
    if ([w isEqual:@"move"]) { at = CGPointMake(n[0], n[1]); mouse(kCGEventMouseMoved, 0, 0); }
    else if ([w isEqual:@"click"]) { mouse(kCGEventLeftMouseDown, 0, 1); nap(30); mouse(kCGEventLeftMouseUp, 0, 1); }
    else if ([w isEqual:@"double"]) for (int i = 1; i < 3; i++) { mouse(kCGEventLeftMouseDown, 0, i); mouse(kCGEventLeftMouseUp, 0, i); }
    else if ([w isEqual:@"right"]) { mouse(kCGEventRightMouseDown, 1, 1); nap(30); mouse(kCGEventRightMouseUp, 1, 1); }
    else if ([w isEqual:@"down"]) mouse(kCGEventLeftMouseDown, 0, 1);
    else if ([w isEqual:@"up"]) mouse(kCGEventLeftMouseUp, 0, 1);
    else if ([w isEqual:@"drag"]) { CGPoint a = at; for (int i = 1; i <= 10; i++) { at = CGPointMake(a.x + (n[0] - a.x) * i / 10, a.y + (n[1] - a.y) * i / 10); mouse(kCGEventLeftMouseDragged, 0, 1); } }
    else if ([w isEqual:@"scroll"]) { CGEventRef e = CGEventCreateScrollWheelEvent(source, kCGScrollEventUnitLine, 1, (int)n[0]); CGEventPost(kCGHIDEventTap, e); CFRelease(e); nap(12); }
    else if ([w isEqual:@"key"]) key(rest);
    else if ([w isEqual:@"type"]) for (NSUInteger i = 0; i < rest.length; i++) { BOOL up = NO; int k = code([rest characterAtIndex:i], &up); press(k < 0 ? 49 : k, up ? kCGEventFlagMaskShift : 0, k < 0 ? [rest characterAtIndex:i] : 0); }
    else if ([w isEqual:@"sleep"]) nap(n[0]);
    else if (![w isEqual:@"size"]) return @{@"unknown": command};
    return @YES;
}

int main(void) {
    source = CGEventSourceCreate(kCGEventSourceStateHIDSystemState); char *line = NULL; size_t room = 0;
    [NSApplication sharedApplication];
    while (getline(&line, &room, stdin) > 0) @autoreleasepool { line[strcspn(line, "\n")] = 0; @try { say(obey(@(line))); } @catch (NSException *e) { say(@{@"exception": e.reason ?: @"?"}); } }
}
