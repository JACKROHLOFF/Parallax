// check.h: how every test here speaks. "ok NAME" or "FAIL NAME: got ..., expected ..." a line, "note ..." for what is only told; the program ends with 0 if nothing failed, else 1.
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
static int failed;
static inline void expect(int good, const char *name, const char *format, ...) {
  if (good) { printf("ok %s\n", name); fflush(stdout); return; }
  va_list a; va_start(a, format); printf("FAIL %s: ", name); vprintf(format, a); va_end(a); printf("\n"); fflush(stdout); failed++;
}
static inline int finish(void) { printf(failed ? "FAILED %d\n" : "passed\n", failed); return failed != 0; }
#ifdef __OBJC__
#import <Foundation/Foundation.h>
static inline NSString *scratch(void) { // a folder of this run's own
  static NSString *folder; if (folder) return folder;
  char t[] = "/tmp/fmf-XXXXXX"; if (!mkdtemp(t)) { perror("mkdtemp"); exit(2); }
  return folder = [[NSString stringWithUTF8String: t] retain];
}
static inline BOOL waitFor(NSTimeInterval seconds, BOOL (^over)(void)) { // turns the run loop until it is over
  NSDate *end = [NSDate dateWithTimeIntervalSinceNow: seconds];
  while (!over() && [end timeIntervalSinceNow] > 0) @autoreleasepool { [[NSRunLoop currentRunLoop] runMode: NSDefaultRunLoopMode beforeDate: [NSDate dateWithTimeIntervalSinceNow: 0.02]]; }
  return over();
}
#endif
