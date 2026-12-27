// there_and_back.m: a detector. For each class of AppKit and Foundation that can be copied or archived: sets each simple property to another value and asks whether (1) the object says it, (2) a copy has it, (3) an archived and unarchived one has it.
// What doesn't come back is a lead and no verdict: macOS keeps some properties out of archives on purpose. Copies are the surer half. The same program run on macOS gives the right list; compare the two.
//   t list            names of the classes            t CLASS...        a line for each loss: LOST set|copy|archive CLASS PROPERTY (was, set to, came back)      "END CLASS n properties" last; no END: it ended the program
#import <Cocoa/Cocoa.h>
#import <objc/runtime.h>
#include <stdio.h>
static id value(NSString *type, id now) { // another one than it has
  unichar c = [type length] ? [type characterAtIndex: 0] : 0; if (strchr("Bc", c) && c) return [NSNumber numberWithBool: ![now boolValue]]; if (strchr("iIqQlLsS", c) && c) { long v = [now longValue]; return [NSNumber numberWithLong: v == 1 ? 2 : 1]; } if (c == 'd' || c == 'f') return [NSNumber numberWithDouble: [now doubleValue] == 0.5 ? 0.25 : 0.5];
  if ([type hasPrefix: @"@\"NSString\""]) return [now isEqual: @"other"] ? @"another" : @"other"; if ([type hasPrefix: @"@\"NSColor\""]) return [NSColor colorWithCalibratedRed: 0.2 green: 0.4 blue: 0.6 alpha: 1]; if ([type hasPrefix: @"@\"NSFont\""]) return [NSFont fontWithName: @"Courier" size: 17]; if ([type hasPrefix: @"@\"NSAttributedString\""]) return [[[NSAttributedString alloc] initWithString: @"other"] autorelease]; return nil;
}
static BOOL equal(id a, id b) { if (a == b || [a isEqual: b]) return YES; if ([a isKindOfClass: [NSNumber class]] && [b isKindOfClass: [NSNumber class]]) return fabs([a doubleValue] - [b doubleValue]) < 1e-4; if ([a isKindOfClass: [NSColor class]] && [b isKindOfClass: [NSColor class]]) { a = [a colorUsingColorSpaceName: NSCalibratedRGBColorSpace]; b = [b colorUsingColorSpaceName: NSCalibratedRGBColorSpace]; return a && b && fabs([a redComponent] - [b redComponent]) < 0.01 && fabs([a greenComponent] - [b greenComponent]) < 0.01; } return NO; }
static id get(id o, NSString *k) { @try { return [o valueForKey: k]; } @catch (id e) { return @"(raises)"; } }
static const char *s(id x) { return x ? [[[x description] stringByReplacingOccurrencesOfString: @"\n" withString: @" "] UTF8String] : "nil"; }
static void ask(const char *name) { @autoreleasepool {
  Class c = objc_getClass(name); if (!c) return; __block int n = 0; id first = nil; @try { first = [[[c alloc] init] autorelease]; } @catch (id e) { } if (!first) { printf("END %s no object\n", name); return; }
  NSMutableSet *seen = [NSMutableSet set]; for (Class k = c; k && k != [NSObject class] && k != [NSResponder class]; k = class_getSuperclass(k)) { unsigned count = 0; objc_property_t *p = class_copyPropertyList(k, &count);
    for (unsigned i = 0; i < count; i++) @autoreleasepool {
      NSString *key = [NSString stringWithUTF8String: property_getName(p[i])]; if ([seen containsObject: key] || [key hasPrefix: @"_"] || [key hasPrefix: @"accessibility"]) continue; [seen addObject: key]; char *ro = property_copyAttributeValue(p[i], "R"), *ty = property_copyAttributeValue(p[i], "T"); BOOL skip = ro != NULL; NSString *type = ty ? [NSString stringWithUTF8String: ty] : @""; free(ro); free(ty); if (skip) continue;
      printf("at %s %s\n", name, [key UTF8String]); fflush(stdout); id o = nil; @try { o = [[[c alloc] init] autorelease]; id was = get(o, key); if ([was isEqual: @"(raises)"]) continue; id v = value(type, was); if (!v) continue; [o setValue: v forKey: key]; id now = get(o, key); n++;
        if (equal(now, was) && !equal(now, v)) { printf("LOST set %s %s (was %s, set to %s)\n", name, [key UTF8String], s(was), s(v)); continue; }
        if (equal(now, was)) continue; if ([o respondsToSelector: @selector(copyWithZone:)]) { id z = [[o copy] autorelease]; if (z != o && !equal(get(z, key), now)) printf("LOST copy %s %s (was %s, is %s, copy has %s)\n", name, [key UTF8String], s(was), s(now), s(get(z, key))); }
        if ([c conformsToProtocol: @protocol(NSCoding)]) { NSData *data = [NSKeyedArchiver archivedDataWithRootObject: o]; id z = [NSKeyedUnarchiver unarchiveObjectWithData: data]; if (!equal(get(z, key), now)) printf("LOST archive %s %s (was %s, is %s, unarchived has %s)\n", name, [key UTF8String], s(was), s(now), s(get(z, key))); }
      } @catch (id e) { printf("RAISES %s %s %s\n", name, [key UTF8String], s([e respondsToSelector: @selector(reason)] ? [e reason] : e)); } }
    free(p); }
  printf("END %s %d properties\n", name, n); fflush(stdout);
} }
int main(int argc, char **argv) { @autoreleasepool { [NSApplication sharedApplication];
  if (argc > 1 && strcmp(argv[1], "list")) { for (int i = 1; i < argc; i++) ask(argv[i]); return 0; }
  int n = objc_getClassList(NULL, 0); Class *all = malloc(sizeof(Class) * n); n = objc_getClassList(all, n); for (int i = 0; i < n; i++) { const char *m = class_getName(all[i]); if (strncmp(m, "NS", 2)) continue; BOOL is = NO; for (Class k = all[i]; k; k = class_getSuperclass(k)) if (class_conformsToProtocol(k, @protocol(NSCopying)) || class_conformsToProtocol(k, @protocol(NSCoding))) is = YES; if (is) printf("%s\n", m); }
} return 0; }
