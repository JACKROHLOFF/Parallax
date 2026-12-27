#import <Foundation/Foundation.h>
#include <string>
#include <map>
#include <stdexcept>
@interface Greeter : NSObject - (instancetype) initWithName: (NSString *) n; - (NSString *) greet; - (void) fail; @end
@interface NSString (Mine) - (NSString *) shout; @end
@implementation NSString (Mine) - (NSString *) shout { return [[self uppercaseString] stringByAppendingString: @"!"]; } @end
static int started; __attribute__((constructor)) static void before(void) { started = 7; }
static thread_local int mine = 5; static thread_local int other;
struct Guard { const char *n; ~Guard() { printf("left %s\n", n); } };
__attribute__((noinline)) int deep(int n) { Guard g{"deep"}; if (n > 3) throw std::runtime_error("too deep"); return deep(n + 1) + 1; }
int main(int argc, char **argv) { @autoreleasepool {
  setvbuf(stdout, NULL, _IONBF, 0); Greeter *g = [[Greeter alloc] initWithName: @"world"]; printf("%s %d %d %d\n", [[[g greet] shout] UTF8String], started, mine++ + other, mine);
  @try { [g fail]; } @catch (NSException *e) { printf("caught %s: %s\n", [[e name] UTF8String], [[e reason] UTF8String]); } @finally { printf("finally\n"); }
  try { deep(0); } catch (const std::exception &e) { printf("caught %s\n", e.what()); }
  std::map<std::string, int> m; m["a"] = 1; m["b"] = 2; __block int sum = 0; [@[@1, @2, @3] enumerateObjectsUsingBlock: ^(NSNumber *x, NSUInteger i, BOOL *stop) { sum += [x intValue]; }]; printf("%zu %d %s\n", m.size(), sum, [[[NSBundle mainBundle] bundlePath] UTF8String]);
  dispatch_async(dispatch_get_main_queue(), ^{ printf("from the queue\n"); CFRunLoopStop(CFRunLoopGetMain()); }); CFRunLoopRun(); } return 3; }
