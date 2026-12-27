// headless.m: a screen without a screen for AppKit in the bare process: one display, windows that keep their picture in memory, and a keyboard focus that goes where the program puts it. Nothing here is Darling's.
// BARE_SCREEN=1440x900x1 sets width, height and scale; BARE_PICTURES=folder writes every flushed window as a .bmp.
#import <AppKit/AppKit.h>
#import <AppKit/DarlingDisplay.h>
@class NSDraggingManager; @interface NSCGSDraggingManager : NSObject + (id)sharedManager; @end
#import <CoreGraphics/CGWindowPrivate.h>
#import <CoreGraphics/CGSConnection.h>
#import <CoreGraphics/CGSScreen.h>
#import <CoreGraphics/CGSWindow.h>
#import <Onyx2D/O2Context_builtin_FT.h>
#import <Onyx2D/O2Surface.h>
#include <stdio.h>
#include <stdlib.h>

static void screen(double *w, double *h, double *s) { *w = 1440; *h = 900; *s = 1; const char *e = getenv("BARE_SCREEN"); if (e) sscanf(e, "%lfx%lfx%lf", w, h, s); }

@interface BareConnection : CGSConnection @end
@implementation BareConnection
+ (BOOL)isAvailable { return YES; }
- (NSArray *)createScreens {
    double w, h, s; screen(&w, &h, &s); CGSScreen *x = [CGSScreen new]; x.displayID = 1; x.bounds = CGRectMake(0, 0, w, h); x.backingScale = s; x.name = @"Built-in Display";
    x.modes = @[ @{ @"Width": @(w), @"Height": @(h), @"PixelWidth": @(w * s), @"PixelHeight": @(h * s), @"Depth": @24, @"RefreshRate": @60 } ]; x.currentMode = 0; return [[NSArray alloc] initWithObjects: x, nil];
}
- (NSArray *)buildScreens { return [self createScreens]; }
- (CGPoint)mouseLocation { return CGPointZero; }
- (void *)nativeDisplay { return NULL; }
@end

@interface BareContext : O2Context_builtin_FT @end
@implementation BareContext
- (id)initWithSurface:(O2Surface *)surface size:(NSSize)size {
    if ((self = [super initWithSurface: surface flipped: NO])) { CGFloat x = O2SurfaceGetWidth(surface) / size.width, y = O2SurfaceGetHeight(surface) / size.height; if (x != 1 || y != 1) { O2ContextScaleCTM(self, x, y); } }
    return self;
}
@end

@class BareWindow; static NSMutableArray *order; static BareWindow *focus;
@interface BareWindow : CGWindow { id _to; CGRect _at; NSUInteger _mask; int _height; BOOL _shown, _small; O2Context *_context; int _pictures; } @end
@implementation BareWindow
- (id)initWithDelegate:(NSWindow *)d { if ((self = [super init])) { _to = d; _at = [d frame]; _mask = [d styleMask]; [self syncDelegateProperties]; } return self; }
- (void)dealloc { [order removeObjectIdenticalTo: self]; if (focus == self) focus = nil; [_context release]; [super dealloc]; }
- (void)setDelegate:(id)d { _to = d; } - delegate { return _to; } - (void)invalidate { _to = nil; [self hideWindow]; } - (void)syncDelegateProperties { }
- (CGLContextObj)cglContext { return NULL; } - (CGFloat)backingScaleFactor { double w, h, s; screen(&w, &h, &s); return s; } - (NSUInteger)styleMask { return _mask; } - (void)setLevel:(int)v { _height = v; } - (void)setStyleMask:(NSUInteger)m { _mask = m; } - (void)setTitle:(NSString *)t { }
- (void)setFrame:(CGRect)f { BOOL size = !CGSizeEqualToSize(f.size, _at.size); _at = f; if (size) { [_context release]; _context = nil; [_to platformWindowDidInvalidateCGContext: self]; } } - (CGRect)frame { return _at; }
- (void)setOpaque:(BOOL)v { } - (void)setAlphaValue:(CGFloat)v { } - (void)setHasShadow:(BOOL)v { } - (void)setTitlebarKind:(int)k { } - (BOOL)moveByWindowSystem { return NO; }
- (void)up { if (!order) order = [NSMutableArray new]; [self retain]; [order removeObjectIdenticalTo: self]; NSUInteger i = 0; while (i < order.count && ((BareWindow *)order[i])->_height > _height) i++; [order insertObject: self atIndex: i]; [self release]; BOOL was = _shown; _shown = YES; _small = NO; if (!was) { [_to platformWindowExposed: self inRect: NSMakeRect(0, 0, _at.size.width, _at.size.height)]; [_to platformWindowOcclusionChanged: self]; } }
- (void)placeAboveWindow:(NSInteger)n { [self up]; } - (void)placeBelowWindow:(NSInteger)n { [self up]; if (n == 0) { [self retain]; [order removeObjectIdenticalTo: self]; [order addObject: self]; [self release]; } }
- (void)showWindowWithoutActivation { [self up]; } - (void)showWindowForAppActivation:(NSRect)f { [self up]; } - (void)hideWindowForAppDeactivation:(NSRect)f { [self hideWindow]; }
- (void)hideWindow { if (!_shown) return; _shown = NO; [order removeObjectIdenticalTo: self]; if (focus == self) { focus = nil; [_to platformWindowDeactivated: self checkForAppDeactivation: NO]; } [_to platformWindowOcclusionChanged: self]; }
- (void)sheetOrderFrontFromFrame:(NSRect)f aboveWindow:(CGWindow *)w { [self up]; } - (void)sheetOrderOutToFrame:(NSRect)f { [self hideWindow]; }
- (void)makeKey { if (focus == self || !_shown) return;  /* no window system gives the keyboard to a window that is not on the screen */ BareWindow *was = focus; focus = nil; if (was) [was->_to platformWindowDeactivated: was checkForAppDeactivation: NO]; focus = self; [_to platformWindowActivated: self displayIfNeeded: YES]; } - (void)makeMain { }
- (void)captureEvents { } - (void)miniaturize { _small = YES; [_to platformWindowMiniaturized: self]; } - (void)deminiaturize { _small = NO; [_to platformWindowDeminiaturized: self]; } - (BOOL)isMiniaturized { return _small; } - (BOOL)isOccluded { return !_shown; } - (BOOL)isMapped { return _shown; }
- (void)disableFlushWindow { } - (void)enableFlushWindow { } - (NSPoint)mouseLocationOutsideOfEventStream { return NSZeroPoint; } - (void)sendEvent:(CGEvent *)e { } - (void)flashWindow { } - (void)dirtyRect:(CGRect)r { }
- (O2Context *)cgContext {
    if (!_context && _at.size.width >= 1 && _at.size.height >= 1 && _at.size.width < 20000 && _at.size.height < 20000) { CGFloat s = self.backingScaleFactor; O2ColorSpaceRef c = O2ColorSpaceCreateDeviceRGB(); O2Surface *b = [[O2Surface alloc] initWithBytes: NULL width: _at.size.width * s height: _at.size.height * s bitsPerComponent: 8 bytesPerRow: 0 colorSpace: c bitmapInfo: kO2ImageAlphaPremultipliedFirst | kO2BitmapByteOrder32Little]; O2ColorSpaceRelease(c); _context = [[BareContext alloc] initWithSurface: b size: _at.size]; [b release]; }
    return _context; }
- (void)flushBuffer {
    const char *folder = getenv("BARE_PICTURES"); if (!folder || !_context) return; O2ContextFlush(_context); O2Surface *b = [(O2Context_builtin *)_context surface]; int w = O2SurfaceGetWidth(b), h = O2SurfaceGetHeight(b), row = O2SurfaceGetBytesPerRow(b); const char *p = O2SurfaceGetPixelBytes(b); char n[1200]; snprintf(n, sizeof n, "%s/window-%ld-%03d.bmp", folder, (long)[self windowNumber], _pictures++); FILE *f = fopen(n, "wb"); if (!f) return;
    unsigned char t[54] = {'B', 'M'}; *(int *)(t + 2) = 54 + 4 * w * h; *(int *)(t + 10) = 54; *(int *)(t + 14) = 40; *(int *)(t + 18) = w; *(int *)(t + 22) = -h; *(short *)(t + 26) = 1; *(short *)(t + 28) = 32; fwrite(t, 54, 1, f); for (int y = 0; y < h; y++) fwrite(p + y * row, 4, w, f); fclose(f); }
- (CGSubWindow *)createSubWindowWithFrame:(CGRect)f { return nil; } - (void)addEntriesToDeviceDictionary:(NSDictionary *)e { }
@end

@interface BareDisplay : DarlingDisplay @end
@implementation BareDisplay
- (CGWindow *)newWindowWithDelegate:(NSWindow *)d { return [[BareWindow alloc] initWithDelegate: d]; }
- (NSArray *)orderedWindowNumbers { NSMutableArray *a = [NSMutableArray array]; for (BareWindow *w in order) [a addObject: @([w windowNumber])]; return a; }
- (NSDraggingManager *)draggingManager { return [NSCGSDraggingManager sharedManager]; }
- (NSTimeInterval)textCaretBlinkInterval { return 0.5; } - (void)hideCursor { } - (void)unhideCursor { } - (void)setCursor:(id)c { } - (void)beep { } - (NSPoint)mouseLocation { return NSZeroPoint; } - (BOOL)usesPointerController { return NO; } - (float)doubleClickInterval { return 0.5; } - (NSUInteger)currentModifierFlags { return 0; } - (void)warpMouse:(NSPoint)p { } - (void)grabMouse:(BOOL)b { }
@end
