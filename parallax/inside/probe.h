// What every probe of parallax/system.py needs: random numbers that are the same everywhere, and the lines that Parallax reads.
#import <Foundation/Foundation.h>

static uint64_t probe_seed;
static uint32_t random_(uint32_t n) { probe_seed += 0x9E3779B97F4A7C15ull; uint64_t x = probe_seed; x = (x ^ (x >> 30)) * 0xBF58476D1CE4E5B9ull; x = (x ^ (x >> 27)) * 0x94D049BB133111EBull; return n ? (uint32_t)((x ^ (x >> 31)) >> 33) % n : 0; }
static NSMutableString *probe_told;
// What the program was told during the step: delegate methods, notifications, exceptions.
#define TELL(...) [probe_told appendFormat:@" %@", [NSString stringWithFormat:__VA_ARGS__]]
#define ATTEMPT(...) @try { __VA_ARGS__; } @catch (NSException *e) { TELL(@"raises %@", e.name); }
static NSString *clean(NSString *s) { s = s ?: @"nil"; for (NSArray *p in @[@[@"\n", @"¶"], @[@"\r", @"<"], @[@"\t", @"→"], @[@"|", @"¦"], @[@" ", @"·"]]) s = [s stringByReplacingOccurrencesOfString:p[0] withString:p[1]]; return s; }
static NSString *range_(NSRange r) { return r.location == NSNotFound ? @"none" : [NSString stringWithFormat:@"%lu+%lu", (unsigned long)r.location, (unsigned long)r.length]; }
#define PROBE_BEGIN @autoreleasepool { setvbuf(stdout, NULL, _IOLBF, 1 << 16); uint64_t seed_ = strtoull(argv[1], 0, 10); int cases_ = atoi(argv[2]), steps_ = atoi(argv[3]); \
    for (int case_ = argc > 4 ? atoi(argv[4]) : 0; case_ < cases_; case_++) @autoreleasepool { probe_seed = seed_ * 7000003ull + case_; probe_told = [NSMutableString string];
#define START(...) printf("%d start %s\n", case_, [NSString stringWithFormat:__VA_ARGS__].UTF8String)
#define STEPS for (int step = 0; step < steps_; step++) @autoreleasepool
// The fields come after what was done and what was told. Both are copied first: reading a state can itself tell something.
#define SAY(did, ...) do { NSString *told_ = [probe_told copy]; NSString *did_ = [did copy]; NSArray *all_ = @[__VA_ARGS__]; printf("%d.%d %s |%s | %s\n", case_, step, did_.UTF8String, told_.UTF8String, [all_ componentsJoinedByString:@" | "].UTF8String); probe_told = [NSMutableString string]; } while (0)
#define PROBE_END } fflush(stdout); _exit(0); }
