// undo SEED CASES STEPS FROM: NSUndoManager under random use: what is undone, in which groups, under which names, and who is told
#import <AppKit/AppKit.h>
static uint64_t z; static uint32_t rnd(uint32_t n) { z += 0x9E3779B97F4A7C15ull; uint64_t x = z; x = (x ^ (x >> 30)) * 0xBF58476D1CE4E5B9ull; x = (x ^ (x >> 27)) * 0x94D049BB133111EBull; return (uint32_t)((x ^ (x >> 31)) >> 33) % n; }
static NSMutableString *told; static NSUndoManager *u; static int depth;
@interface M : NSObject { @public NSMutableArray *v; } @end
@implementation M
- (void)add:(NSNumber *)x { if (u.isUndoing || u.isRedoing) [told appendFormat:@" %s+%@", u.isUndoing ? "u" : "r", x]; [v addObject:x]; [u registerUndoWithTarget:self selector:@selector(drop:) object:x]; }
- (void)drop:(NSNumber *)x { if (u.isUndoing || u.isRedoing) [told appendFormat:@" %s-%@", u.isUndoing ? "u" : "r", x]; if (v.count) [v removeLastObject]; [u registerUndoWithTarget:self selector:@selector(add:) object:x]; }
- (void)set:(NSNumber *)x named:(NSString *)n { [[u prepareWithInvocationTarget:self] set:v.lastObject named:n]; if (v.count) [v removeLastObject]; if (x) [v addObject:x]; if (n) [u setActionName:n]; }
- (void)multi:(NSNumber *)x { [told appendFormat:@" %s*%@", u.isUndoing ? "u" : u.isRedoing ? "r" : "", x]; if (u.isUndoing || u.isRedoing) [told appendFormat:@"[l%ld %d '%@' '%@']", (long)u.groupingLevel, u.canUndo, u.undoActionName, u.redoActionName];
    [u beginUndoGrouping]; if (u.isUndoing || u.isRedoing) [told appendFormat:@"[l%ld]", (long)u.groupingLevel]; [self add:x]; [u setActionName:@"Multi"]; [u registerUndoWithTarget:self selector:@selector(multi:) object:x]; [u endUndoGrouping]; if (u.isUndoing || u.isRedoing) [told appendFormat:@"[l%ld '%@' '%@']", (long)u.groupingLevel, u.undoActionName, u.redoActionName]; }
@end
int main(int c, char **a) { @autoreleasepool { setvbuf(stdout, NULL, _IOLBF, 1 << 16); uint64_t seed = strtoull(a[1], 0, 10); int cases = atoi(a[2]), steps = atoi(a[3]), from = c > 4 ? atoi(a[4]) : 0;
    for (NSString *n in @[NSUndoManagerCheckpointNotification, NSUndoManagerWillUndoChangeNotification, NSUndoManagerDidUndoChangeNotification, NSUndoManagerWillRedoChangeNotification, NSUndoManagerDidRedoChangeNotification, NSUndoManagerDidOpenUndoGroupNotification, NSUndoManagerWillCloseUndoGroupNotification, NSUndoManagerDidCloseUndoGroupNotification])
        [NSNotificationCenter.defaultCenter addObserverForName:n object:nil queue:nil usingBlock:^(NSNotification *x) { if (x.object != u) return; NSString *s = [[n stringByReplacingOccurrencesOfString:@"NSUndoManager" withString:@""] stringByReplacingOccurrencesOfString:@"Notification" withString:@""]; [told appendFormat:@" %@", [s isEqual:@"Checkpoint"] ? @"c" : s]; if (x.userInfo.count) [told appendFormat:@"{%@}", [x.userInfo.allValues componentsJoinedByString:@","]]; }];
    for (int k = from; k < cases; k++) @autoreleasepool { z = seed * 7000003ull + k; u = [NSUndoManager new]; u.groupsByEvent = rnd(3) > 0; if (!rnd(4)) u.levelsOfUndo = 2; M *m = [M new]; m->v = [NSMutableArray array]; depth = 0; told = [NSMutableString string]; int next = 1;
        printf("%d start event%d levels%lu | | - | -\n", k, u.groupsByEvent, (unsigned long)u.levelsOfUndo);
        for (int i = 0; i < steps; i++) @autoreleasepool { told = [NSMutableString string]; NSString *op = @"", *nm = @[@"Move", @"Paste", @"", @"Cut"][rnd(4)];
            @try { switch (rnd(22)) {
                case 0: case 1: case 2: op = [NSString stringWithFormat:@"add %d", next]; [m add:@(next++)]; break;
                case 3: op = [NSString stringWithFormat:@"set %d %@", next, nm]; [m set:@(next++) named:nm]; break;
                case 4: case 5: op = [NSString stringWithFormat:@"name %@", nm]; [u setActionName:nm]; break;
                case 6: op = @"begin"; [u beginUndoGrouping]; break;
                case 7: case 8: op = @"end"; [u endUndoGrouping]; break;
                case 9: case 10: case 11: op = @"undo"; [u undo]; break;
                case 12: op = @"redo"; [u redo]; break;
                case 13: op = @"undoNested"; [u undoNestedGroup]; break;
                case 14: op = @"disable/enable"; [u disableUndoRegistration]; [m add:@(next++)]; [u enableUndoRegistration]; break;
                case 15: op = @"removeAll"; if (rnd(3)) { op = @"discardable"; [u setActionIsDiscardable:YES]; } else if (rnd(2)) [u removeAllActions]; else { op = @"removeTarget"; [u removeAllActionsWithTarget:m]; } break;
                case 16: { NSUInteger n = rnd(4); op = [NSString stringWithFormat:@"levels %lu", (unsigned long)n]; u.levelsOfUndo = n; break; }
                case 17: if (rnd(3)) { int n = next++; op = [NSString stringWithFormat:@"block %d", n]; [u registerUndoWithTarget:m handler:^(M *x) { [told appendFormat:@" b%d", n]; [x->v addObject:@(n)]; }]; } else { op = @"event"; u.groupsByEvent = !u.groupsByEvent; } break;
                case 18: case 19: op = [NSString stringWithFormat:@"multi %d", next]; [m multi:@(next++)]; break;
                default: op = @"loop"; [NSRunLoop.currentRunLoop runMode:NSDefaultRunLoopMode beforeDate:NSDate.date]; } } @catch (NSException *e) { [told appendFormat:@" raises %@", e.name]; }
            NSString *said = [told copy];
            printf("%d.%d %s |%s | %s level%ld | %d%d '%s' '%s' '%s' '%s' d%d n%ld,%ld\n", k, i, op.UTF8String, said.UTF8String, [[m->v componentsJoinedByString:@","] UTF8String], (long)u.groupingLevel, u.canUndo, u.canRedo, u.undoActionName.UTF8String, u.redoActionName.UTF8String, u.undoMenuItemTitle.UTF8String, u.redoMenuItemTitle.UTF8String, u.undoActionIsDiscardable, (long)[[u valueForKey:@"undoCount"] integerValue], (long)[[u valueForKey:@"redoCount"] integerValue]); }
        [u removeAllActions]; [NSRunLoop.currentRunLoop runMode:NSDefaultRunLoopMode beforeDate:NSDate.date]; }
    fflush(stdout); _exit(0); } }
