#import <Foundation/Foundation.h>
static NSMutableString *t; static NSUndoManager *u;
@interface T : NSObject @end
@implementation T - (void)hit:(id)x { [t appendFormat:@" hit%@(%d%d)", x, u.canUndo, u.canRedo]; } - (void)boom:(id)x { [t appendString:@" boom"]; [NSException raise:@"Boom" format:@"x"]; }
- (void)again:(id)x { @try { [u undo]; [t appendString:@" undone-again"]; } @catch (NSException *e) { [t appendFormat:@" {%@}", e.reason]; } @try { [u redo]; [t appendString:@" redone"]; } @catch (NSException *e) { [t appendFormat:@" {%@}", e.reason]; } }
- (void)clear:(id)x { [u removeAllActions]; [t appendFormat:@" cleared l%ld", (long)u.groupingLevel]; } - (void)off:(id)x { [u disableUndoRegistration]; [u registerUndoWithTarget:self selector:@selector(hit:) object:x]; [u enableUndoRegistration]; } @end
#define Q(n, ...) t = [NSMutableString string]; @try { __VA_ARGS__; } @catch (NSException *e) { [t appendFormat:@" raises %@: %@", e.name, e.reason]; } printf("%s:%s | l%ld %d%d '%s' '%s'\n", n, t.UTF8String, (long)u.groupingLevel, u.canUndo, u.canRedo, u.undoActionName.UTF8String, u.redoActionName.UTF8String)
int main() { @autoreleasepool { [NSNotificationCenter.defaultCenter addObserverForName:NSUndoManagerCheckpointNotification object:nil queue:nil usingBlock:^(NSNotification *n) { [t appendString:@" c"]; }];
    T *o = [T new]; u = [NSUndoManager new]; 
    Q("canUndo", (void)u.canUndo); Q("canRedo", (void)u.canRedo); Q("names", (void)u.undoActionName; (void)u.redoActionName; (void)u.undoMenuItemTitle; (void)u.redoMenuItemTitle); Q("level", (void)u.groupingLevel);
    Q("name while off", [u disableUndoRegistration]; [u setActionName:@"X"]); Q("discard while off", [u setActionIsDiscardable:YES]); Q("begin while off", [u beginUndoGrouping]); Q("on", [u enableUndoRegistration]; [u removeAllActions]);
    Q("name nil", [u setActionName:nil]); [u removeAllActions]; Q("enable too often", [u enableUndoRegistration]); Q("off+removeAll", [u disableUndoRegistration]; [u removeAllActions]; [t appendFormat:@" on%d", u.undoRegistrationEnabled]); if (!u.undoRegistrationEnabled) [u enableUndoRegistration];
    Q("hit", [u registerUndoWithTarget:o selector:@selector(hit:) object:@1]; [u setActionName:@"A"]; [u undo]);
    Q("boom", [u registerUndoWithTarget:o selector:@selector(hit:) object:@2]; [u registerUndoWithTarget:o selector:@selector(boom:) object:@3]; [u undo]); Q("after boom", [t appendFormat:@"%d%d", u.undoing, u.redoing]); Q("undo after boom", [u undo]); u = [NSUndoManager new];
    Q("again", [u registerUndoWithTarget:o selector:@selector(again:) object:@4]; [u undo]); u = [NSUndoManager new];
    Q("clear", [u registerUndoWithTarget:o selector:@selector(hit:) object:@5]; [u registerUndoWithTarget:o selector:@selector(clear:) object:@6]; [u undo]); Q("after clear", [u undo]); u = [NSUndoManager new];
    Q("off inside", [u registerUndoWithTarget:o selector:@selector(off:) object:@7]; [u undo]); u = [NSUndoManager new];
    Q("nil target", [u registerUndoWithTarget:(id _Nonnull)nil selector:@selector(hit:) object:@1]; [u undo]); Q("prepared nil", [[u prepareWithInvocationTarget:(id _Nonnull)nil] hit:@1]); u = [NSUndoManager new];
    Q("titles", [t appendFormat:@" %@|%@|%@|%@", [u undoMenuTitleForUndoActionName:@"Z"], [u redoMenuTitleForUndoActionName:@"Z"], [u undoMenuTitleForUndoActionName:@""], [u undoMenuTitleForUndoActionName:(id _Nonnull)nil]]); Q("levels", [t appendFormat:@" %lu %@ %d", (unsigned long)u.levelsOfUndo, u.runLoopModes, u.groupsByEvent]);
    fflush(stdout); _exit(0); } }
