// build: -framework Foundation
// Class check for fix-foundation 04: every method that changes an array or an ordered set by objects, against the plain rule, over thousands of random contents; and the object that is taken out may be owned by the collection alone.
#import <Foundation/Foundation.h>
static int bad;
#define CHECK(ok, ...) do { if (!(ok)) { bad++; if (bad < 30) { printf("FAIL %s: ", __func__); printf(__VA_ARGS__); puts(""); } } } while (0)
static int dead_asked, alive;
@interface Thing : NSObject { @public int v; BOOL dead; } @end
@implementation Thing
+ (Thing *)v:(int)v { Thing *t = NSAllocateObject(self, 0, NULL); t->v = v; alive++; return t; }
- (void)dealloc { dead = YES; alive--; if (0) [super dealloc]; } // the memory stays, so that a question to a dead one can be seen
- (BOOL)isEqual:(id)o { if (dead || ((Thing *)o)->dead) dead_asked++; return ((Thing *)o)->v == v; }
- (NSUInteger)hash { return v; }
@end
static NSMutableArray *filled(int n, BOOL set) { id a = set ? [[NSMutableOrderedSet alloc] init] : [[NSMutableArray alloc] init]; for (int i = 0; i < n; i++) { Thing *t = [Thing v:i % 3]; [a addObject:t]; [t release]; } return a; }
static void owned(void) { // MRC code writes [stack removeObject:[stack lastObject]]
    for (int n = 1; n < 7; n++) for (int k = 0; k < n; k++) for (int how = 0; how < 6; how++) { NSMutableArray *a = filled(n, how == 5); if (k >= (int)a.count) { [a release]; continue; } dead_asked = 0; id o = [a objectAtIndex:k]; NSRange all = NSMakeRange(0, a.count);
        switch (how) { case 0: [a removeObject:o]; break; case 1: [a removeObject:o inRange:all]; break; case 2: [a removeObjectIdenticalTo:o]; break; case 3: [a removeObjectIdenticalTo:o inRange:all]; break; case 4: [a replaceObjectAtIndex:k withObject:o]; break; case 5: [a removeObject:o]; }
        CHECK(!dead_asked, "way %d, %d objects, number %d: a released object was asked %d times", how, n, k, dead_asked); if (how < 2) for (Thing *t in a) CHECK(t->v != k % 3, "one was left"); [a release]; } }
static void rules(void) { srandom(7);
    for (int turn = 0; turn < 4000; turn++) { @autoreleasepool { NSMutableArray *x = [NSMutableArray array], *y = [NSMutableArray array]; int n = random() % 9, m = random() % 9; while (n--) [x addObject:@(random() % 10)]; while (m--) [y addObject:@(random() % 10)];
        NSMutableOrderedSet *o = [NSMutableOrderedSet orderedSetWithArray:x]; NSArray *start = [[o array] copy]; NSSet *s = [NSSet setWithArray:y]; NSOrderedSet *p = [NSOrderedSet orderedSetWithArray:y];
        NSMutableArray *in = [NSMutableArray array], *out = [NSMutableArray array]; for (id e in start) [[s containsObject:e] ? in : out addObject:e];
        NSMutableOrderedSet *a = [[o mutableCopy] autorelease], *b = [[o mutableCopy] autorelease], *c = [[o mutableCopy] autorelease], *d = [[o mutableCopy] autorelease]; [a intersectSet:s]; [b intersectOrderedSet:p]; [c minusSet:s]; [d minusOrderedSet:p];
        CHECK([[a array] isEqual:in], "intersectSet"); CHECK([[b array] isEqual:in], "intersectOrderedSet"); CHECK([[c array] isEqual:out], "minusSet"); CHECK([[d array] isEqual:out], "minusOrderedSet");
        for (id e in [a array]) CHECK([a containsObject:e] && [a indexOfObject:e] != NSNotFound, "the set and its order disagree"); CHECK([o intersectsSet:s] == (in.count > 0), "intersectsSet");
        NSMutableArray *z = [[x mutableCopy] autorelease], *w = [NSMutableArray array]; NSUInteger at = random() % (x.count + 1), len = random() % (x.count - at + 1); id gone = @(random() % 10); [z removeObject:gone inRange:NSMakeRange(at, len)];
        for (NSUInteger i = 0; i < x.count; i++) if (i < at || i >= at + len || ![x[i] isEqual:gone]) [w addObject:x[i]]; CHECK([z isEqual:w], "removeObject:inRange:"); [start release]; } } }
static void beyond(void) { for (NSUInteger n = 0; n < 3; n++) for (NSUInteger at = 0; at < 5; at++) for (NSUInteger len = 0; len < 5; len++) for (int k = 0; k < 6; k++) { @autoreleasepool { NSMutableArray *a = [NSMutableArray array]; for (NSUInteger i = 0; i < n; i++) [a addObject:@(i)]; NSRange r = NSMakeRange(at, len); NSString *said = nil;
        @try { switch (k) { case 0: [a subarrayWithRange:r]; break; case 1: [a removeObjectsInRange:r]; break; case 2: [a removeObject:@9 inRange:r]; break; case 3: [a indexOfObject:@9 inRange:r]; break; case 4: [a replaceObjectsInRange:r withObjectsFromArray:@[]]; break; case 5: [a indexOfObjectIdenticalTo:@9 inRange:r]; } } @catch (NSException *e) { said = e.name; }
        CHECK((at + len > n) == [said isEqual:NSRangeException], "way %d {%lu,%lu} of %lu: %s", k, at, len, n, said.UTF8String ?: "nothing"); } } }
int main(void) { @autoreleasepool { setvbuf(stdout, NULL, _IOLBF, 0); rules(); beyond(); owned(); printf(bad ? "%d FAILED\n" : "OK\n", bad); } return bad != 0; }
