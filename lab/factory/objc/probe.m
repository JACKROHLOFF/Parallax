// probe FILE FIRST [END]: asks a framework's classes what they do, by calling them. The same program runs on genuine macOS and in Darling; what it says has no addresses, no private names and no
// times of day in it, so that two answers can be held against each other. ask.py writes FILE, drive.py starts the program again after a question that ended it.
//
// The first line of FILE is {"load": [libraries], "public": [class names], "getters": {class: [names]}, "deep": n}, each other one a session {"id": n, "steps": [...]}. "@n" is printed before a session and
// "=n.k<TAB>answer" after each of its steps. A step's object stays in the slot "as", an argument is known as "step.index", and "is" in an answer says that it is that very object.
//   {"do": "new", "on": class, "sel": selector, "args": [...], "as": slot}    allocates one and sends it an initializer
//   {"do": "call", "on": slot or class, "sel", "args", "as", "look": [getters]}  sends a message; says the result and which of the getters now say something else
//   {"do": "value", "spec": argument, "as": slot}: something that is written like an argument
//   {"do": "look", "on": slot, "names": [getters]}   {"do": "copy" | "mutable" | "code", "on", "as"}   {"do": "same", "on": slot, "with": slot}   {"do": "has", "on": class, "sels": ["-x"], "of": [protocols]}
//   {"do": "const", "names": [[name, type]...]}      {"do": "fn", "name", "types", "args"}             {"do": "wait", "for": number of events, "most": seconds}: what blocks and delegates were told
// Built without ARC, for macOS and for Darling alike.
#import <Foundation/Foundation.h>
#import <CoreFoundation/CoreFoundation.h>
#import <objc/runtime.h>
#import <dispatch/dispatch.h>
#include <dlfcn.h>
#include <execinfo.h>
#include <fcntl.h>
#include <mach/mach.h>
#include <pthread.h>
#include <signal.h>
#include <sys/stat.h>
#include <unistd.h>

typedef union { double d; float f; long long i; id o; SEL s; Class c; void *p; unsigned char bytes[512]; } Value;
static int deepest = 3;  // how far an object's properties are followed; one step is enough where everything knows everything else (views, windows)
static NSMutableDictionary *slots, *getters; static NSMutableSet *named; static CFMutableDictionaryRef labels;
static struct { Class of; SEL what; BOOL looked; } asking[16]; static int within; static NSSet *skips;  // what is being asked right now, one inside the other; the getters that ended the program before
static NSMutableArray *events; static BOOL calling; static double began; static NSString *stepping;

#pragma mark - What a value is, in words

static void tell(NSMutableString *out, id o, int deep);
static void look(NSMutableString *out, id o, NSArray *names, int deep);

static void quote(NSMutableString *out, NSString *s) {
  [out appendString:@"\""]; NSUInteger n = [s length], most = n > 1500 ? 1500 : n;
  for (NSUInteger i = 0; i < most; i++) {
    unichar c = [s characterAtIndex:i];
    if (c == '0' && i + 9 < n && [s characterAtIndex:i + 1] == 'x') {  // an address
      NSUInteger j = i + 2; while (j < n && isxdigit([s characterAtIndex:j])) j++;
      if (j - i > 7) { [out appendString:@"0x*"]; i = j - 1; continue; }
    }
    if (c == '"' || c == '\\') [out appendFormat:@"\\%c", c]; else if (c < 32 || c > 126) [out appendFormat:@"\\u%04x", c]; else [out appendFormat:@"%c", c];
  }
  [out appendString:@"\""];
}

static NSString *plain(NSString *s) {  // without what is different in each run or for each user
  static NSString *home; if (!home) home = [NSHomeDirectory() retain];
  if ([home length] > 1 && [s rangeOfString:home].length) s = [s stringByReplacingOccurrencesOfString:home withString:@"~"];
  if ([s length] == 36 && [[[NSUUID alloc] initWithUUIDString:s] autorelease]) return @"*uuid*";
  return s;
}

static void number(NSMutableString *out, double d) {
  if (d != d) [out appendString:@"{\"f\":\"nan\"}"]; else if (d > 1.7e308 || d < -1.7e308) [out appendFormat:@"{\"f\":\"%sinf\"}", d < 0 ? "-" : ""];
  else if (d == 1.7976931348623157e308) [out appendString:@"{\"f\":\"max\"}"]; else [out appendFormat:@"%.10g", d];
}

static NSMutableDictionary *pairs;  // with KINDS=1, for Darling: which private classes stand for a public one ("#PRIVATE PUBLIC")
static NSString *kind(id o) {  // the nearest class that a public header names
  for (Class c = object_getClass(o); c; c = class_getSuperclass(c)) { NSString *n = [NSString stringWithUTF8String:class_getName(c)]; if ([named containsObject:n]) return n; }
  return @"";
}

static const char *skip(const char *t) { while (*t && strchr("rnNoORVA", *t)) t++; return t; }

static void put(NSMutableString *out, const char *type, const void *at, int deep) {
  type = skip(type);
  switch (*type) {
    case 'v': [out appendString:@"\"void\""]; return;
    case '@': tell(out, *(id *)at, deep); return;
    case '#': if (*(Class *)at) { [out appendString:@"{\"class\":"]; quote(out, [NSString stringWithUTF8String:class_getName(*(Class *)at)]); [out appendString:@"}"]; } else [out appendString:@"null"]; return;
    case ':': if (*(SEL *)at) { [out appendString:@"{\"sel\":"]; quote(out, NSStringFromSelector(*(SEL *)at)); [out appendString:@"}"]; } else [out appendString:@"null"]; return;
    case 'c': [out appendFormat:@"%d", *(signed char *)at]; return;
    case 'C': [out appendFormat:@"%u", *(unsigned char *)at]; return;
    case 'B': [out appendString:*(unsigned char *)at ? @"true" : @"false"]; return;
    case 's': [out appendFormat:@"%d", *(short *)at]; return;
    case 'S': [out appendFormat:@"%u", *(unsigned short *)at]; return;
    case 'i': [out appendFormat:@"%d", *(int *)at]; return;
    case 'I': [out appendFormat:@"%u", *(unsigned *)at]; return;
    case 'l': case 'q': [out appendFormat:@"%lld", *(long long *)at]; return;
    case 'L': case 'Q': [out appendFormat:@"%llu", *(unsigned long long *)at]; return;
    case 'f': number(out, *(float *)at); return;
    case 'd': number(out, *(double *)at); return;
    case '*': { const char *s = *(const char **)at; if (s) { [out appendString:@"{\"chars\":"]; quote(out, [NSString stringWithUTF8String:s] ?: @"?"); [out appendString:@"}"]; } else [out appendString:@"null"]; return; }
    case '[': { int n = atoi(type + 1); const char *of = type + 1; while (isdigit(*of)) of++; NSUInteger size = 0; NSGetSizeAndAlignment(of, &size, NULL); [out appendString:@"["];
      for (int i = 0; i < n && i < 64; i++) { if (i) [out appendString:@","]; put(out, of, (const char *)at + i * size, deep + 1); } [out appendString:@"]"]; return; }
    case '{': {
      const char *field = strchr(type, '='), *close = strchr(type, '}'); if (!field || (close && close < field)) { [out appendString:@"{\"struct\":0}"]; return; }
      NSUInteger offset = 0; [out appendString:@"["]; field++; BOOL first = YES;
      while (*field && *field != '}') {
        if (*field == '"') { field = strchr(field + 1, '"') + 1; continue; }
        NSUInteger size = 0, align = 1; const char *next = NSGetSizeAndAlignment(field, &size, &align); if (!align) align = 1;
        offset = (offset + align - 1) / align * align; if (!first) [out appendString:@","]; first = NO;
        put(out, field, (const char *)at + offset, deep + 1); offset += size; field = next;
      }
      [out appendString:@"]"]; return;
    }
    case '(': [out appendString:@"{\"union\":0}"]; return;
    case '^': if (*(void **)at && CFDictionaryContainsKey(labels, *(void **)at)) { [out appendString:@"{\"is\":"]; quote(out, (NSString *)CFDictionaryGetValue(labels, *(void **)at)); [out appendString:@"}"]; return; }
      if (type[1] == '{' && *(void **)at && (!strncmp(type + 2, "CG", 2) || !strncmp(type + 2, "__C", 3) || !strncmp(type + 2, "__Sec", 5) || !strncmp(type + 2, "__IO", 4))) {
        CFTypeID t = CFGetTypeID(*(CFTypeRef *)at); if (t == CFStringGetTypeID() || t == CFNumberGetTypeID() || t == CFArrayGetTypeID() || t == CFDictionaryGetTypeID() || t == CFURLGetTypeID() || t == CFDataGetTypeID() || t == CFBooleanGetTypeID()) { tell(out, *(id *)at, deep); return; }
        CFStringRef s = CFCopyTypeIDDescription(t); [out appendString:@"{\"cf\":"]; quote(out, (NSString *)s); [out appendString:@"}"]; CFRelease(s); return; }
      [out appendString:*(void **)at ? @"{\"pointer\":1}" : @"null"]; return;
    default: [out appendString:@"{\"unknown\":1}"]; return;
  }
}

static void list(NSMutableString *out, id all, int deep, BOOL sorted) {
  NSMutableArray *parts = [NSMutableArray array]; int n = 0;
  for (id x in all) { if (n++ == 40) break; NSMutableString *s = [NSMutableString string]; tell(s, x, deep + 1); [parts addObject:s]; }
  if (sorted) [parts sortUsingSelector:@selector(compare:)];
  [out appendFormat:@"[%@]", [parts componentsJoinedByString:@","]];
}

static void tell(NSMutableString *out, id o, int deep) {
  if (!o) { [out appendString:@"null"]; return; }
  NSString *label = (NSString *)CFDictionaryGetValue(labels, o);
  if (pairs) { const char *real = object_getClassName(o); if (!class_isMetaClass(object_getClass(o))) [pairs setObject:kind(o) forKey:[NSString stringWithUTF8String:real]]; }
  if (label) { [out appendString:@"{\"is\":"]; quote(out, label); [out appendString:@"}"]; return; }
  Class c = object_getClass(o);
  if (class_isMetaClass(c)) { [out appendString:@"{\"class\":"]; quote(out, [NSString stringWithUTF8String:class_getName((Class)o)]); [out appendString:@"}"]; return; }
  if (!class_respondsToSelector(c, @selector(isKindOfClass:))) { [out appendString:@"{\"c\":\"\"}"]; return; }
  if (deep > 5) { [out appendString:@"{\"deep\":1}"]; return; }
  if ([o isKindOfClass:[NSString class]]) { quote(out, plain(o)); return; }
  if ([o isKindOfClass:[NSDecimalNumber class]]) { [out appendString:@"{\"decimal\":"]; quote(out, [o description]); [out appendString:@"}"]; return; }
  if ([o isKindOfClass:[NSNumber class]]) {
    if (CFGetTypeID(o) == CFBooleanGetTypeID()) { [out appendFormat:@"{\"n\":%s}", [o boolValue] ? "true" : "false"]; return; }
    const char *t = [o objCType]; [out appendString:@"{\"n\":"]; if (*t == 'd' || *t == 'f') { number(out, [o doubleValue]); [out appendString:@",\"t\":\"d\""]; } else [out appendFormat:@"%lld", [o longLongValue]]; [out appendString:@"}"]; return;
  }
  if ([o isKindOfClass:[NSNull class]]) { [out appendString:@"{\"null\":1}"]; return; }
  if ([o isKindOfClass:[NSDate class]]) {
    double t = [o timeIntervalSinceReferenceDate], now = CFAbsoluteTimeGetCurrent();
    if (t > began - 120 && t < now + 120) [out appendString:@"{\"date\":\"now\"}"]; else { [out appendString:@"{\"date\":"]; number(out, t); [out appendString:@"}"]; }
    return;
  }
  if ([o isKindOfClass:[NSData class]]) {
    const unsigned char *b = [o bytes]; NSUInteger n = [o length]; [out appendFormat:@"{\"data\":%lu,\"hex\":\"", (unsigned long)n];
    for (NSUInteger i = 0; i < n && i < 64; i++) [out appendFormat:@"%02x", b[i]];
    [out appendString:@"\"}"]; return;
  }
  if ([o isKindOfClass:[NSURL class]]) { [out appendString:@"{\"url\":"]; quote(out, plain([o absoluteString] ?: @"")); [out appendString:@"}"]; return; }
  if ([o isKindOfClass:[NSUUID class]]) { [out appendString:@"{\"uuid\":"]; quote(out, [[o UUIDString] hasPrefix:@"0000000"] ? [o UUIDString] : @"*"); [out appendString:@"}"]; return; }
  if ([o isKindOfClass:[NSError class]]) {
    [out appendString:@"{\"error\":"]; quote(out, [o domain]); [out appendFormat:@",\"code\":%ld,\"info\":", (long)[o code]];
    NSMutableDictionary *info = [NSMutableDictionary dictionaryWithDictionary:[o userInfo]]; [info removeObjectForKey:@"NSDebugDescription"]; tell(out, deep < 3 ? info : nil, deep + 1); [out appendString:@"}"]; return;
  }
  if ([o isKindOfClass:[NSException class]]) { [out appendString:@"{\"x\":"]; quote(out, [o name]); [out appendString:@",\"why\":"]; quote(out, plain([o reason] ?: @"")); [out appendString:@"}"]; return; }
  if ([o isKindOfClass:[NSArray class]]) { list(out, o, deep, NO); return; }
  if ([o isKindOfClass:[NSSet class]]) { [out appendString:@"{\"set\":"]; list(out, o, deep, YES); [out appendString:@"}"]; return; }
  if ([o isKindOfClass:[NSOrderedSet class]]) { [out appendString:@"{\"ordered\":"]; list(out, [o array], deep, NO); [out appendString:@"}"]; return; }
  if ([o isKindOfClass:[NSDictionary class]]) {
    NSMutableArray *parts = [NSMutableArray array]; int n = 0;
    for (id k in o) { if (n++ == 60) break; NSMutableString *s = [NSMutableString stringWithString:@"["]; tell(s, k, deep + 1); [s appendString:@","]; tell(s, [o objectForKey:k], deep + 1); [s appendString:@"]"]; [parts addObject:s]; }
    [parts sortUsingSelector:@selector(compare:)]; [out appendFormat:@"{\"dict\":[%@]}", [parts componentsJoinedByString:@","]]; return;
  }
  NSString *k = kind(o); [out appendString:@"{\"c\":"]; quote(out, k);
  if ([o isKindOfClass:[NSAttributedString class]]) { [out appendString:@",\"text\":"]; quote(out, [o string]); }
  else if ([o isKindOfClass:[NSLocale class]]) { [out appendString:@",\"text\":"]; quote(out, [o localeIdentifier]); }
  else if ([o isKindOfClass:[NSTimeZone class]]) { [out appendString:@",\"text\":"]; quote(out, [o name]); }
  else if ([o isKindOfClass:[NSCalendar class]]) { [out appendString:@",\"text\":"]; quote(out, [o calendarIdentifier]); }
  else if ([o isKindOfClass:[NSIndexSet class]] || [o isKindOfClass:[NSPredicate class]] || [o isKindOfClass:[NSExpression class]] || [o isKindOfClass:[NSUnit class]] || [o isKindOfClass:[NSMeasurement class]] || [o isKindOfClass:[NSURLRequest class]] || [o isKindOfClass:[NSDateComponents class]] || [o isKindOfClass:[NSPersonNameComponents class]] || [o isKindOfClass:[NSScanner class]]) { [out appendString:@",\"text\":"]; quote(out, plain([o description])); }
  else if ([o isKindOfClass:[NSValue class]]) { const char *t = [o objCType]; NSUInteger size = 0; NSGetSizeAndAlignment(t, &size, NULL); if (size <= 512) { Value b; memset(&b, 0, sizeof b); [o getValue:&b]; [out appendString:@",\"value\":"]; put(out, t, &b, deep + 1); } }
  else if (deep < deepest) for (Class s = c; s; s = class_getSuperclass(s)) {
    NSArray *names = [getters objectForKey:[NSString stringWithUTF8String:class_getName(s)]];
    if (names) { [out appendString:@",\"has\":"]; look(out, o, names, deep + 1); break; }
  }
  [out appendString:@"}"];
}

static void failed(NSMutableString *out, id e) {
  if ([e isKindOfClass:[NSException class]]) tell(out, e, 0); else [out appendString:@"{\"x\":\"\"}"];
}

static void look(NSMutableString *out, id o, NSArray *names, int deep) {
  BOOL first = YES; [out appendString:@"{"];
  for (NSString *n in names) {
    SEL s = NSSelectorFromString(n); if (![o respondsToSelector:s]) continue;
    if (skips && [skips containsObject:[NSString stringWithFormat:@"%s %@", object_getClassName(o), n]]) { if (!first) [out appendString:@","]; first = NO; quote(out, n); [out appendString:@":{\"none\":\"ended\"}"]; continue; }
    NSMethodSignature *sig = [o methodSignatureForSelector:s]; if (!sig || [sig numberOfArguments] != 2 || !*skip([sig methodReturnType]) || *skip([sig methodReturnType]) == 'v' || [sig methodReturnLength] > sizeof(Value)) continue;
    NSMutableString *t = [NSMutableString string]; int k = within++; if (k < 16) { asking[k].of = object_getClass(o); asking[k].what = s; asking[k].looked = YES; }
    @try {
      NSInvocation *c = [NSInvocation invocationWithMethodSignature:sig]; [c setSelector:s]; [c invokeWithTarget:o];
      Value v; memset(&v, 0, sizeof v); [c getReturnValue:&v]; put(t, [sig methodReturnType], &v, deep);
    } @catch (id e) { [t setString:@""]; failed(t, e); }
    within = k;
    if (!first) [out appendString:@","]; first = NO; quote(out, n); [out appendString:@":"]; [out appendString:t];
  }
  [out appendString:@"}"];
}

#pragma mark - Blocks and delegates that write down what they are told

static void happened(NSString *who, NSString *what, NSMutableString *with) {
  @synchronized (events) { [events addObject:[NSString stringWithFormat:@"[\"%@\",\"%@\",%@,\"%s%s\"]", who, what, with, calling ? "during" : "later", pthread_main_np() ? "" : ", another thread"]]; }
}

struct Told { void *isa; int flags, reserved; void *invoke; void *about; char *who, *kinds; };
static struct { unsigned long reserved, size; const char *signature; } about = { 0, sizeof(struct Told), "v@?" };

// Whole numbers and pointers come in one row of registers and fractions in another, whatever their order: one function can take them all.
static long long told(struct Told *b, long long a1, long long a2, long long a3, long long a4, long long a5, long long a6, long long a7, double d0, double d1, double d2, double d3, double d4, double d5, double d6, double d7) {
  long long whole[] = { a1, a2, a3, a4, a5, a6, a7 }; double part[] = { d0, d1, d2, d3, d4, d5, d6, d7 }; int w = 0, p = 0;
  NSAutoreleasePool *pool = [[NSAutoreleasePool alloc] init]; NSMutableString *out = [NSMutableString stringWithString:@"["];
  for (const char *k = b->kinds + 1; *k; k++) {
    char type[2] = { *k, 0 }; if (k > b->kinds + 1) [out appendString:@","];
    if (*k == 'd') { if (p < 8) put(out, type, &part[p++], 1); } else if (*k == 'f') { float f; memcpy(&f, &part[p++], 4); put(out, type, &f, 1); }
    else if (*k == '?') { [out appendString:@"{\"unknown\":1}"]; w++; } else if (w < 7) { if (*k == '^') [out appendString:whole[w++] ? @"{\"pointer\":1}" : @"null"]; else put(out, type, &whole[w++], 1); }
  }
  [out appendString:@"]"]; happened([NSString stringWithUTF8String:b->who], @"", out); [pool drain]; return 0;
}

@interface LabListener : NSObject { @public NSDictionary *methods; NSString *who; } @end
@implementation LabListener
- (BOOL)respondsToSelector:(SEL)s { return [methods objectForKey:NSStringFromSelector(s)] || [super respondsToSelector:s]; }
- (BOOL)conformsToProtocol:(Protocol *)p { return YES; }
- (NSMethodSignature *)methodSignatureForSelector:(SEL)s { NSString *t = [methods objectForKey:NSStringFromSelector(s)]; return t ? [NSMethodSignature signatureWithObjCTypes:[t UTF8String]] : [super methodSignatureForSelector:s]; }
- (void)forwardInvocation:(NSInvocation *)call {
  NSMutableString *out = [NSMutableString stringWithString:@"["]; NSMethodSignature *sig = [call methodSignature];
  for (NSUInteger i = 2; i < [sig numberOfArguments]; i++) {
    Value v; memset(&v, 0, sizeof v); NSUInteger size = 0; NSGetSizeAndAlignment([sig getArgumentTypeAtIndex:i], &size, NULL); if (i > 2) [out appendString:@","];
    if (size <= sizeof v) { [call getArgument:&v atIndex:i]; put(out, [sig getArgumentTypeAtIndex:i], &v, 1); } else [out appendString:@"{\"unknown\":1}"];
  }
  [out appendString:@"]"]; happened(who, NSStringFromSelector([call selector]), out);
  Value none; memset(&none, 0, sizeof none); if ([sig methodReturnLength] && [sig methodReturnLength] <= sizeof none) [call setReturnValue:&none];
}
@end

#pragma mark - Values to call with

static id perform(id on, BOOL make, NSString *sel, NSArray *args, NSString *label, NSMutableString *out);

static void label(id o, NSString *name) { if (o && !CFDictionaryContainsKey(labels, o)) { [o retain]; CFDictionarySetValue(labels, o, [name retain]); } }

static id object(id spec, NSString *name) {
  if (!spec || spec == [NSNull null]) return nil;
  if ([spec isKindOfClass:[NSNumber class]]) return spec;
  id o = nil;
  if ([spec isKindOfClass:[NSString class]]) o = [NSMutableString stringWithString:spec];  // one that can change: only so does it show whether it is copied
  else if ([spec isKindOfClass:[NSArray class]]) { o = [NSMutableArray array]; int i = 0; for (id x in spec) { id made = object(x, [NSString stringWithFormat:@"%@.%d", name, i++]); if (made) [o addObject:made]; } }
  else {
    NSString *k = [[spec allKeys] objectAtIndex:0]; id v = [spec objectForKey:k];
    if ([spec objectForKey:@"slot"]) return [slots objectForKey:[spec objectForKey:@"slot"]];
    if ([spec objectForKey:@"on"]) {
      id on = [spec objectForKey:@"on"]; on = [on isKindOfClass:[NSString class]] ? (id)NSClassFromString(on) : object(on, [name stringByAppendingString:@".on"]);
      o = perform(on, [spec objectForKey:@"make"] != nil, [spec objectForKey:@"sel"], [spec objectForKey:@"args"], name, nil);
      for (NSArray *more in [spec objectForKey:@"then"]) perform(o, NO, [more objectAtIndex:0], [more objectAtIndex:1], [name stringByAppendingString:@".then"], nil);
      label(o, name); return o;
    }
    if ([spec objectForKey:@"made"]) { id (*make)(void) = (id (*)(void))dlsym(RTLD_DEFAULT, [[spec objectForKey:@"made"] UTF8String]); o = make ? make() : nil; label(o, name); return o; }
    if ([k isEqual:@"n"]) return v;
    if ([k isEqual:@"null"]) return [NSNull null];
    if ([k isEqual:@"date"]) o = [NSDate dateWithTimeIntervalSinceReferenceDate:[v doubleValue]];
    else if ([k isEqual:@"data"]) o = [NSMutableData dataWithData:[v dataUsingEncoding:NSUTF8StringEncoding]];
    else if ([k isEqual:@"url"]) o = [NSURL URLWithString:v];
    else if ([k isEqual:@"file"]) o = [NSURL fileURLWithPath:v];
    else if ([k isEqual:@"uuid"]) o = [[[NSUUID alloc] initWithUUIDString:v] autorelease];
    else if ([k isEqual:@"text"]) o = [[[NSMutableAttributedString alloc] initWithString:v] autorelease];
    else if ([k isEqual:@"set"]) o = [NSMutableSet setWithArray:object(v, name)];
    else if ([k isEqual:@"ordered"]) o = [NSMutableOrderedSet orderedSetWithArray:object(v, name)];
    else if ([k isEqual:@"dict"]) { o = [NSMutableDictionary dictionary]; int i = 0; for (NSArray *pair in v) { id a = object([pair objectAtIndex:0], [NSString stringWithFormat:@"%@.k%d", name, i]), b = object([pair objectAtIndex:1], [NSString stringWithFormat:@"%@.%d", name, i]); i++; if (a && b) [o setObject:b forKey:a]; } }
    else if ([k isEqual:@"error"]) o = [NSError errorWithDomain:[v objectAtIndex:0] code:[[v objectAtIndex:1] integerValue] userInfo:nil];
    else if ([k isEqual:@"const"]) { id *at = dlsym(RTLD_DEFAULT, [v UTF8String]); return at ? *at : nil; }
    else if ([k isEqual:@"class"]) return NSClassFromString(v);
    else if ([k isEqual:@"queue"]) o = [v isEqual:@"main"] ? (id)dispatch_get_main_queue() : (id)dispatch_queue_create("lab.queue", NULL);
    else if ([k isEqual:@"block"]) {
      struct Told *b = calloc(1, sizeof *b); b->isa = dlsym(RTLD_DEFAULT, "_NSConcreteGlobalBlock"); b->flags = 1 << 28 | 1 << 30; b->invoke = (void *)told; b->about = &about; b->who = strdup([name UTF8String]); b->kinds = strdup([v UTF8String]);
      CFDictionarySetValue(labels, b, [name retain]); return (id)b;
    }
    else if ([k isEqual:@"methods"]) { LabListener *l = [[[LabListener alloc] init] autorelease]; l->methods = [v retain]; l->who = [name retain]; o = l; }
  }
  label(o, name); return o;
}

static BOOL give(Value *at, const char *type, id spec, NSString *name) {  // the argument as the method wants it
  type = skip(type); memset(at, 0, sizeof *at); if (!spec || spec == [NSNull null]) return YES;
  BOOL n = [spec isKindOfClass:[NSNumber class]];
  switch (*type) {
    case 'c': case 'C': case 'B': if (!n) return NO; at->bytes[0] = *type == 'B' ? [spec boolValue] : [spec charValue]; return YES;
    case 's': case 'S': { if (!n) return NO; short x = [spec shortValue]; memcpy(at, &x, 2); return YES; }
    case 'i': case 'I': { if (!n) return NO; int x = (int)[spec longLongValue]; memcpy(at, &x, 4); return YES; }
    case 'l': case 'q': if (!n) return NO; at->i = [spec longLongValue]; return YES;
    case 'L': case 'Q': if (!n) return NO; at->i = (long long)([spec doubleValue] < 0 ? (unsigned long long)[spec longLongValue] : [spec unsignedLongLongValue]); return YES;
    case 'f': if (!n) return NO; at->f = [spec floatValue]; return YES;
    case 'd': if (!n) return NO; at->d = [spec doubleValue]; return YES;
    case ':': if (n) return NO; at->s = NSSelectorFromString([spec isKindOfClass:[NSString class]] ? spec : [spec objectForKey:@"sel"]); return YES;
    case '@': case '#': at->o = object(spec, name); return YES;
    case '*': if (![spec isKindOfClass:[NSString class]]) return NO; at->p = strdup([spec UTF8String]); return YES;
    case '^': {
      if (type[1] == '@') { static id room[64]; static int next; id *slot = &room[next++ % 64]; *slot = nil; at->p = slot; return YES; }  // an NSError **: read again after the call
      if ([spec isKindOfClass:[NSDictionary class]] && [spec objectForKey:@"fields"]) { Value *v = calloc(1, sizeof *v); NSArray *f = [spec objectForKey:@"fields"]; for (NSUInteger i = 0; i < [f count] && i < 64; i++) v->bytes[i] = [[f objectAtIndex:i] charValue]; at->p = v; return YES; }
      at->o = object(spec, name); return at->o != nil;  // a CFStringRef is an NSString
    }
    case '{': {
      NSArray *f = [spec isKindOfClass:[NSArray class]] ? spec : [spec objectForKey:@"fields"]; NSUInteger used = 0, offset = 0; const char *field = strchr(type, '='); int depth = 1; if (!field) return NO; field++;
      while (*field && depth) {
        if (*field == '"') { field = strchr(field + 1, '"') + 1; continue; }
        if (*field == '{') { field = strchr(field, '='); if (!field) return NO; field++; depth++; continue; }
        if (*field == '}') { field++; depth--; continue; }
        NSUInteger size = 0, align = 1; const char *next = NSGetSizeAndAlignment(field, &size, &align); offset = (offset + align - 1) / align * align; if (offset + size > sizeof *at) return NO;
        Value one; give(&one, field, used < [f count] ? [f objectAtIndex:used] : [NSNumber numberWithInt:0], name); memcpy(at->bytes + offset, &one, size); used++; offset += size; field = next;
      }
      return YES;
    }
  }
  return NO;
}

// Sends a message; the result goes to out, and is returned if it is an object.
static id perform(id on, BOOL make, NSString *sel, NSArray *args, NSString *name, NSMutableString *out) {
  if (!on) { [out appendString:@"{\"none\":\"class\"}"]; return nil; }
  SEL s = NSSelectorFromString(sel); id target = make ? [(Class)on alloc] : on;
  if (![target respondsToSelector:s]) { [out appendString:@"{\"none\":\"method\"}"]; return nil; }
  NSMethodSignature *sig = [target methodSignatureForSelector:s];
  if (!sig || [sig numberOfArguments] != [args count] + 2) { [out appendString:@"{\"none\":\"arguments\"}"]; return nil; }
  NSInvocation *call = [NSInvocation invocationWithMethodSignature:sig]; [call setSelector:s]; NSMutableArray *errors = [NSMutableArray array]; int i = 0;
  for (id spec in args) {
    Value v; const char *t = [sig getArgumentTypeAtIndex:i + 2]; NSUInteger size = 0; NSGetSizeAndAlignment(skip(t), &size, NULL);
    if (size > sizeof v || !give(&v, t, spec, [NSString stringWithFormat:@"%@.%d", name, i])) { [out appendFormat:@"{\"none\":\"argument %d: %s\"}", i, skip(t)]; return nil; }
    [call setArgument:&v atIndex:i + 2]; if (skip(t)[0] == '^' && skip(t)[1] == '@' && v.p) [errors addObject:[NSValue valueWithPointer:v.p]]; i++;
  }
  calling = YES; int k = within++; if (k < 16) { asking[k].of = make ? (Class)on : object_getClass(on); asking[k].what = s; asking[k].looked = NO; }
  @try { [call invokeWithTarget:target]; } @catch (id e) { calling = NO; within = k; if (!out) return nil; failed(out, e); return nil; }
  calling = NO; within = k;
  const char *t = skip([sig methodReturnType]); Value v; memset(&v, 0, sizeof v); if ([sig methodReturnLength] && [sig methodReturnLength] <= sizeof v) [call getReturnValue:&v];
  if (out) {
    if ([errors count]) [out appendString:@"{\"result\":"];
    put(out, t, &v, 0);
    if ([errors count]) { [out appendString:@",\"errors\":["]; for (NSUInteger k = 0; k < [errors count]; k++) { if (k) [out appendString:@","]; tell(out, *(id *)[[errors objectAtIndex:k] pointerValue], 0); } [out appendString:@"]}"]; }
  }
  return *t == '@' || !strncmp(t, "^{CG", 4) ? v.o : nil;
}

#pragma mark - One step

static NSArray *which(id names) { return [names isKindOfClass:[NSString class]] ? [getters objectForKey:names] : names; }  // a class's name stands for all its getters

static id whom(NSString *on) { return [slots objectForKey:on] ?: (id)NSClassFromString(on); }

static void keep(NSString *as, id o) { if (as && o) { [slots setObject:o forKey:as]; label(o, as); } }

static void changes(NSMutableString *out, NSString *a, NSString *b, id o, NSArray *names) {  // the getters that answer otherwise than before
  NSData *(^bytes)(NSString *) = ^(NSString *s) { return [s dataUsingEncoding:NSUTF8StringEncoding]; };
  NSDictionary *was = [NSJSONSerialization JSONObjectWithData:bytes(a) options:0 error:NULL], *is = [NSJSONSerialization JSONObjectWithData:bytes(b) options:0 error:NULL];
  NSMutableArray *other = [NSMutableArray array]; for (NSString *n in names) if ([is objectForKey:n] && ![[is objectForKey:n] isEqual:[was objectForKey:n]]) [other addObject:n];
  look(out, o, other, 1);
}

static void step(NSMutableString *out, NSDictionary *s, NSString *name) {
  NSString *what = [s objectForKey:@"do"], *as = [s objectForKey:@"as"]; stepping = name;
  if ([what isEqual:@"value"]) { id o = object([s objectForKey:@"spec"], name); if (o) CFDictionaryRemoveValue(labels, o); keep(as, o); [out appendString:o ? @"{\"there\":1}" : @"null"]; return; }
  if ([what isEqual:@"new"] || [what isEqual:@"call"]) {
    BOOL make = [what isEqual:@"new"]; id on = make ? (id)NSClassFromString([s objectForKey:@"on"]) : whom([s objectForKey:@"on"]); NSArray *names = which([s objectForKey:@"look"]);
    if (!on) { [out appendString:@"{\"none\":\"class\"}"]; return; }
    NSMutableString *before = [NSMutableString string], *after = [NSMutableString string]; if (names) look(before, on, names, 1);
    if (names) [out appendString:@"{\"said\":"];
    id o = perform(on, make, [s objectForKey:@"sel"], [s objectForKey:@"args"] ?: [NSArray array], name, out);
    if (names) { look(after, on, names, 1); [out appendString:@",\"now\":"]; changes(out, before, after, on, names); [out appendString:@"}"]; }
    if (make && o) [o retain];
    keep(as, o);
  } else if ([what isEqual:@"look"]) {
    id o = whom([s objectForKey:@"on"]); if (o) look(out, o, which([s objectForKey:@"names"]), 0); else [out appendString:@"{\"none\":\"object\"}"];
  } else if ([what isEqual:@"copy"] || [what isEqual:@"mutable"]) {
    id o = whom([s objectForKey:@"on"]); if (!o) { [out appendString:@"{\"none\":\"object\"}"]; return; }
    if (![o respondsToSelector:[what isEqual:@"copy"] ? @selector(copyWithZone:) : @selector(mutableCopyWithZone:)]) { [out appendString:@"{\"none\":\"method\"}"]; return; }
    id c = [what isEqual:@"copy"] ? [o copy] : [o mutableCopy]; [out appendFormat:@"{\"itself\":%s,\"kind\":", c == o ? "true" : "false"]; quote(out, c ? kind(c) : @"nil"); [out appendString:@"}"]; keep(as, c);
  } else if ([what isEqual:@"code"]) {
    id o = whom([s objectForKey:@"on"]); if (!o) { [out appendString:@"{\"none\":\"object\"}"]; return; }
    if (![o respondsToSelector:@selector(encodeWithCoder:)]) { [out appendString:@"{\"none\":\"method\"}"]; return; }
    NSError *e = nil; NSData *d = [NSKeyedArchiver archivedDataWithRootObject:o requiringSecureCoding:NO error:&e]; if (!d) { [out appendString:@"{\"archive\":"]; tell(out, e, 0); [out appendString:@"}"]; return; }
    NSKeyedUnarchiver *u = [[[NSKeyedUnarchiver alloc] initForReadingFromData:d error:&e] autorelease]; [u setRequiresSecureCoding:NO]; id c = [u decodeObjectForKey:@"root"];
    [out appendFormat:@"{\"secure\":%s,\"kind\":", [[o class] respondsToSelector:@selector(supportsSecureCoding)] && [[o class] supportsSecureCoding] ? "true" : "false"]; quote(out, c ? kind(c) : @"nil"); [out appendString:@"}"]; keep(as, c);
  } else if ([what isEqual:@"same"]) {
    id a = whom([s objectForKey:@"on"]), b = whom([s objectForKey:@"with"]); if (!a || !b) { [out appendString:@"{\"none\":\"object\"}"]; return; }
    [out appendFormat:@"{\"equal\":%s,\"hash\":%s,\"itself\":%s}", [a isEqual:b] ? "true" : "false", [a hash] == [b hash] ? "true" : "false", a == b ? "true" : "false"];
  } else if ([what isEqual:@"has"]) {
    Class c = NSClassFromString([s objectForKey:@"on"]); if (!c) { [out appendString:@"{\"none\":\"class\"}"]; return; }
    [out appendString:@"{\"up\":["]; BOOL first = YES; for (Class u = class_getSuperclass(c); u; u = class_getSuperclass(u)) { NSString *n = [NSString stringWithUTF8String:class_getName(u)]; if (![named containsObject:n]) continue; if (!first) [out appendString:@","]; first = NO; quote(out, n); }
    [out appendString:@"],\"without\":["]; first = YES;
    for (NSString *x in [s objectForKey:@"sels"]) { SEL q = NSSelectorFromString([x substringFromIndex:1]); if ([x hasPrefix:@"+"] ? class_respondsToSelector(object_getClass(c), q) : class_respondsToSelector(c, q)) continue; if (!first) [out appendString:@","]; first = NO; quote(out, x); }
    [out appendString:@"],\"not\":["]; first = YES;
    for (NSString *x in [s objectForKey:@"of"]) { Protocol *p = NSProtocolFromString(x); if (p && [c conformsToProtocol:p]) continue; if (!first) [out appendString:@","]; first = NO; quote(out, x); }
    [out appendString:@"]}"];
  } else if ([what isEqual:@"const"]) {
    [out appendString:@"{"]; BOOL first = YES;
    for (NSArray *pair in [s objectForKey:@"names"]) {
      void *at = dlsym(RTLD_DEFAULT, [[pair objectAtIndex:0] UTF8String]); if (!first) [out appendString:@","]; first = NO; quote(out, [pair objectAtIndex:0]); [out appendString:@":"];
      if (!at) [out appendString:@"{\"none\":\"symbol\"}"]; else put(out, [[pair objectAtIndex:1] UTF8String], at, 1);
    }
    [out appendString:@"}"];
  } else if ([what isEqual:@"fn"]) {
    void *at = dlsym(RTLD_DEFAULT, [[s objectForKey:@"name"] UTF8String]); if (!at) { [out appendString:@"{\"none\":\"symbol\"}"]; return; }
    const char *t = [[s objectForKey:@"types"] UTF8String]; NSArray *args = [s objectForKey:@"args"]; long long w[8] = { 0 }; double p[8] = { 0 }; int wi = 0, pi = 0; NSMutableArray *errors = [NSMutableArray array];
    const char *k = NSGetSizeAndAlignment(t, NULL, NULL); int i = 0;
    for (id spec in args) {
      Value v; if (!give(&v, k, spec, [NSString stringWithFormat:@"%@.%d", name, i])) { [out appendFormat:@"{\"none\":\"argument %d: %s\"}", i, skip(k)]; return; }
      if (*skip(k) == 'd') p[pi++ & 7] = v.d; else if (*skip(k) == 'f') { double x = 0; memcpy(&x, &v.f, 4); p[pi++ & 7] = x; } else w[wi++ & 7] = v.i;
      if (skip(k)[0] == '^' && skip(k)[1] == '@' && v.p) [errors addObject:[NSValue valueWithPointer:v.p]]; k = NSGetSizeAndAlignment(k, NULL, NULL); i++;
    }
    Value r; memset(&r, 0, sizeof r); calling = YES;
    if (*skip(t) == 'd') r.d = ((double (*)(long long, long long, long long, long long, long long, long long, long long, long long, double, double, double, double, double, double, double, double))at)(w[0], w[1], w[2], w[3], w[4], w[5], w[6], w[7], p[0], p[1], p[2], p[3], p[4], p[5], p[6], p[7]);
    else if (*skip(t) == 'f') r.f = ((float (*)(long long, long long, long long, long long, long long, long long, long long, long long, double, double, double, double, double, double, double, double))at)(w[0], w[1], w[2], w[3], w[4], w[5], w[6], w[7], p[0], p[1], p[2], p[3], p[4], p[5], p[6], p[7]);
    else r.i = ((long long (*)(long long, long long, long long, long long, long long, long long, long long, long long, double, double, double, double, double, double, double, double))at)(w[0], w[1], w[2], w[3], w[4], w[5], w[6], w[7], p[0], p[1], p[2], p[3], p[4], p[5], p[6], p[7]);
    calling = NO; if ([errors count]) [out appendString:@"{\"result\":"]; put(out, t, &r, 0);
    if ([errors count]) { [out appendString:@",\"errors\":["]; for (NSUInteger q = 0; q < [errors count]; q++) { if (q) [out appendString:@","]; tell(out, *(id *)[[errors objectAtIndex:q] pointerValue], 0); } [out appendString:@"]}"]; }
  } else if ([what isEqual:@"wait"]) {
    double end = CFAbsoluteTimeGetCurrent() + [[s objectForKey:@"most"] doubleValue]; NSUInteger want = [[s objectForKey:@"for"] unsignedIntegerValue];
    for (;;) { NSUInteger n; @synchronized (events) { n = [events count]; } if (n >= want || CFAbsoluteTimeGetCurrent() > end) break; CFRunLoopRunInMode(kCFRunLoopDefaultMode, 0.02, true); }
    @synchronized (events) { [out appendFormat:@"[%@]", [events componentsJoinedByString:@","]]; }
  } else [out appendString:@"{\"none\":\"step\"}"];
}

// A call that takes memory without end is its own finding ("ends (77)"), and must not take the others along.
static void *memory(void *nothing) {
  for (;;) {
    struct mach_task_basic_info i; mach_msg_type_number_t n = MACH_TASK_BASIC_INFO_COUNT;
    if (task_info(mach_task_self(), MACH_TASK_BASIC_INFO, (task_info_t)&i, &n) == KERN_SUCCESS && i.resident_size > 1200UL << 20) { fprintf(stderr, "takes more than 1.2 GB\n"); _exit(77); }
    usleep(20000);
  }
  return NULL;
}

// What is called may close descriptors that aren't its own, and the next pipe then has their number: the answers go through a high one, and the questions are read before any is asked.
static int mouth = 1;
static void say(NSString *s) { const char *c = [s UTF8String]; size_t n = strlen(c); while (n) { ssize_t w = write(mouth, c, n); if (w <= 0) _exit(3); c += w; n -= w; } }

// "!SIGNAL<TAB>.CLASS SELECTOR<TAB>...<TAB>|FUNCTION<TAB>...": what was being asked when the program ended, the innermost last ("." in front of a getter that was only looked at, "+" of a class's method), and where in the code, the innermost first
static void ended(int signal) {
  char line[4096]; int n = snprintf(line, sizeof line, "!%d", signal); alarm(2); sigset_t none; sigemptyset(&none); sigprocmask(SIG_SETMASK, &none, NULL);
  struct sigaction plain = { .sa_handler = SIG_DFL }; sigaction(signal, &plain, NULL); sigaction(SIGALRM, &plain, NULL);
  for (int k = 0; k < within && k < 16 && n < 3000; k++) n += snprintf(line + n, sizeof line - n, "\t%s%s %s", asking[k].looked ? "." : class_isMetaClass(asking[k].of) ? "+" : "", class_getName(asking[k].of), sel_getName(asking[k].what));
  write(mouth, line, n); void *frames[40]; int many = backtrace(frames, 40), told = 0;
  for (int k = 1; k < many && told < 14; k++) {
    Dl_info i; if (!dladdr(frames[k], &i) || !i.dli_fname) continue;
    const char *name = strrchr(i.dli_fname, '/'); if (told || (i.dli_sname && strcmp(i.dli_sname, "_sigtramp"))) { n = snprintf(line, sizeof line, "\t|%.200s (%.60s)", i.dli_sname ?: "?", name ? name + 1 : i.dli_fname); write(mouth, line, n); told++; }
  }
  write(mouth, "\n", 1); kill(getpid(), signal); _exit(128 + signal);
}
static char *all; static size_t at, size;
static ssize_t next(char **line) { if (at >= size) return 0; char *from = all + at, *end = memchr(from, '\n', size - at); size_t n = end ? end - from + 1 : size - at; at += n; *line = from; return n; }

int main(int argc, char **argv) {
  if (argc < 3) return 2;
  pthread_t guard; pthread_create(&guard, NULL, memory, NULL);
  setenv("TZ", "UTC", 1); tzset(); began = CFAbsoluteTimeGetCurrent();
  [[NSAutoreleasePool alloc] init]; [NSTimeZone setDefaultTimeZone:[NSTimeZone timeZoneForSecondsFromGMT:0]];
  int in = open(argv[1], O_RDONLY); struct stat about; if (in < 0 || fstat(in, &about) || !(all = malloc(about.st_size))) return 2;
  for (ssize_t n; size < about.st_size && (n = read(in, all + size, about.st_size - size)) > 0; size += n);
  close(in); chdir("/"); mouth = fcntl(1, F_DUPFD_CLOEXEC, 200); if (mouth < 0) mouth = 1;  // macOS answered from there too
  if (getenv("SKIPS")) skips = [[NSSet alloc] initWithArray:[[NSString stringWithUTF8String:getenv("SKIPS")] componentsSeparatedByString:@"\n"]];
  if (getenv("LAST_WORDS")) {
    stack_t own = { .ss_sp = malloc(1 << 17), .ss_size = 1 << 17 }; sigaltstack(&own, NULL); void *some[2]; backtrace(some, 2);
    struct sigaction last = { .sa_handler = ended, .sa_flags = SA_ONSTACK }; for (int *s = (int[]){SIGSEGV, SIGBUS, SIGILL, SIGTRAP, SIGABRT, SIGFPE, SIGALRM, 0}; *s; s++) sigaction(*s, &last, NULL);
  }
  char *line = NULL; ssize_t length; long first = atol(argv[2]), end = argc > 3 ? atol(argv[3]) : -1; BOOL head = YES;
  events = [[NSMutableArray alloc] init]; if (getenv("KINDS")) pairs = [[NSMutableDictionary alloc] init];
  while ((length = next(&line)) > 0) {
    if (!head) { long id = atol(line + 6); if (id < first) continue; if (end >= 0 && id >= end) break; }  // {"id":12,...
    NSAutoreleasePool *pool = [[NSAutoreleasePool alloc] init]; NSError *e = nil;
    NSDictionary *d = [NSJSONSerialization JSONObjectWithData:[NSData dataWithBytesNoCopy:line length:length freeWhenDone:NO] options:0 error:&e]; if (!d) { fprintf(stderr, "a line that can't be read: %s\n", [[e description] UTF8String]); return 2; }
    if (head) {
      head = NO; for (NSString *lib in [d objectForKey:@"load"]) if (!dlopen([lib UTF8String], RTLD_LAZY | RTLD_GLOBAL)) fprintf(stderr, "%s\n", dlerror());
      named = [[NSMutableSet alloc] initWithArray:[d objectForKey:@"public"]]; getters = [[d objectForKey:@"getters"] retain]; if ([d objectForKey:@"deep"]) deepest = [[d objectForKey:@"deep"] intValue];
      Class app = NSClassFromString(@"NSApplication"); if (app && [d objectForKey:@"app"]) [app performSelector:@selector(sharedApplication)];
      [pool drain]; continue;
    }
    long id = atol(line + 6); within = 0; say([NSString stringWithFormat:@"@%ld\n", id]); alarm([[d objectForKey:@"most"] intValue] ?: 6);
    slots = [[NSMutableDictionary alloc] init]; labels = CFDictionaryCreateMutable(NULL, 0, NULL, &kCFTypeDictionaryValueCallBacks); @synchronized (events) { [events removeAllObjects]; } int k = 0;
    for (NSDictionary *s in [d objectForKey:@"steps"]) {
      NSMutableString *out = [NSMutableString string];
      @try { step(out, s, [NSString stringWithFormat:@"%d", k]); } @catch (NSObject *x) { calling = NO; [out setString:@""]; failed(out, x); }
      say([NSString stringWithFormat:@"=%ld.%d\t%@\n", id, k++, out]);
    }
    for (NSString *real in pairs) say([NSString stringWithFormat:@"#%@ %@\n", real, [pairs objectForKey:real]]);
    [pairs removeAllObjects]; say([NSString stringWithFormat:@"=%ld\tdone\n", id]); alarm(0);
    @try { [pool drain]; } @catch (NSObject *x) { }
  }
  say(@"END\n"); return 0;
}
