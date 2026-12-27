// The part of the generated program that every case shares: reads a list of cases, makes the receiver and the arguments, calls the method
// and prints what came back, in words that don't depend on addresses or on the names of private classes. Built the same way for macOS and
// for Darling, without ARC. generate.py puts the headers, the values of pools.py and the tables RECEIVERS_ and VALUES_ around it.
//
//   calls CASES FIRST [END]   CASES: one case per line (number, class, + or -, selector, receiver, arguments as pool:index, tab-separated)
// For each case "@number" is printed before the call and "=number<TAB>result" after it, so that whoever started the program knows which case
// ended it, and goes on with the next one.

typedef union { double d; float f; long long i; BOOL b; id o; SEL s; Class c; const void *p; NSRange range; NSPoint point; NSSize size; NSRect rect;
#ifdef LAB_APPKIT
  CGAffineTransform affine; CATransform3D transform; NSEdgeInsets insets;
#endif
  unsigned char bytes[128]; } Value;

static void put(NSMutableString *out, const char *type, const void *at, int deep);

static NSString *clean(NSString *s) {  // no addresses, no line breaks
  NSMutableString *m = [NSMutableString string]; NSUInteger n = [s length];
  for (NSUInteger i = 0; i < n && i < 600; i++) {
    unichar c = [s characterAtIndex:i];
    if (c == '0' && i + 2 < n && [s characterAtIndex:i + 1] == 'x') {
      NSUInteger j = i + 2; while (j < n && isxdigit([s characterAtIndex:j])) j++;
      if (j - i > 7) { [m appendString:@"0x*"]; i = j - 1; continue; }
    }
    if (c == '\\') [m appendString:@"\\\\"]; else if (c < 32 || c == 127 || (c >= 0xd800 && c < 0xe000) || c > 126) [m appendFormat:@"\\u%04x", c]; else [m appendFormat:@"%c", (char)c];
  }
  return m;
}

static NSString *number(double d) {
  if (d != d) return @"nan";
  if (d == 0) return @"0";
  if (d > 1.7e308 || d < -1.7e308) return d > 0 ? @"inf" : @"-inf";
  return [NSString stringWithFormat:@"%.6g", d];
}

// The nearest class that a public header names: @"__NSCFString" and the like say nothing.
static NSString *kind(id o) {
  Class c = object_getClass(o);
  if (class_isMetaClass(c)) return [NSString stringWithFormat:@"class %s", class_getName(o)];
  for (; c; c = class_getSuperclass(c)) for (int i = 0; PUBLIC_[i]; i++) if (!strcmp(PUBLIC_[i], class_getName(c))) return [NSString stringWithUTF8String:PUBLIC_[i]];
  return @"object";
}

static void show(NSMutableString *out, id o, int deep) {
  if (!o) { [out appendString:@"nil"]; return; }
  Class c = object_getClass(o);
  if (class_isMetaClass(c)) { [out appendString:kind(o)]; return; }
  if (![o respondsToSelector:@selector(isKindOfClass:)]) { [out appendString:@"object"]; return; }
  if ([o isKindOfClass:[NSString class]]) { [out appendFormat:@"\"%@\"", clean(o)]; return; }
  if ([o isKindOfClass:[NSDecimalNumber class]]) { [out appendFormat:@"decimal %@", clean([o description])]; return; }
  if ([o isKindOfClass:[NSNumber class]]) { [out appendString:number([o doubleValue])]; return; }
  if ([o isKindOfClass:[NSDate class]]) { [out appendFormat:@"date %.3f", [o timeIntervalSinceReferenceDate]]; return; }
  if ([o isKindOfClass:[NSData class]]) {
    const unsigned char *b = [o bytes]; NSUInteger n = [o length]; [out appendFormat:@"data %lu ", (unsigned long)n];
    for (NSUInteger i = 0; i < n && i < 48; i++) [out appendFormat:@"%02x", b[i]];
    return;
  }
  if ([o isKindOfClass:[NSNull class]]) { [out appendString:@"null"]; return; }
  if ([o isKindOfClass:[NSURL class]]) { [out appendFormat:@"url %@", clean([o absoluteString] ?: @"nil")]; return; }
  if ([o isKindOfClass:[NSError class]]) { [out appendFormat:@"error %@ %ld", [o domain], (long)[o code]]; return; }
  if ([o isKindOfClass:[NSArray class]] || [o isKindOfClass:[NSOrderedSet class]] || [o isKindOfClass:[NSSet class]]) {
    BOOL set = [o isKindOfClass:[NSSet class]]; [out appendFormat:@"%@%lu(", set ? @"set" : @"array", (unsigned long)[o count]];
    if (deep < 3) {
      NSMutableArray *parts = [NSMutableArray array]; int n = 0;
      for (id x in o) { if (n++ == 12) break; NSMutableString *s = [NSMutableString string]; show(s, x, deep + 1); [parts addObject:s]; }
      if (set) [parts sortUsingSelector:@selector(compare:)];
      [out appendString:[parts componentsJoinedByString:@", "]];
    }
    [out appendString:@")"]; return;
  }
  if ([o isKindOfClass:[NSDictionary class]]) {
    [out appendFormat:@"dictionary%lu(", (unsigned long)[o count]];
    if (deep < 3) {
      NSMutableArray *parts = [NSMutableArray array]; int n = 0;
      for (id k in o) { if (n++ == 24) break; NSMutableString *s = [NSMutableString string]; show(s, k, deep + 1); [s appendString:@": "]; show(s, [o objectForKey:k], deep + 1); [parts addObject:s]; }
      [parts sortUsingSelector:@selector(compare:)]; [out appendString:[parts componentsJoinedByString:@", "]];
    }
    [out appendString:@")"]; return;
  }
  [out appendFormat:@"<%@", kind(o)];
  if ([o isKindOfClass:[NSAttributedString class]]) {
    NSUInteger i = 0, n = [o length]; [out appendFormat:@" \"%@\"", clean([o string])];
    while (deep < 2 && i < n) {
      NSRange r; NSDictionary *a = [o attributesAtIndex:i effectiveRange:&r];
      [out appendFormat:@" %lu+%lu[%@]", (unsigned long)r.location, (unsigned long)r.length, [[[a allKeys] sortedArrayUsingSelector:@selector(compare:)] componentsJoinedByString:@" "]]; i = NSMaxRange(r);
    }
  } else if ([o isKindOfClass:[NSLocale class]]) [out appendFormat:@" %@", [o localeIdentifier]];
  else if ([o isKindOfClass:[NSTimeZone class]]) [out appendFormat:@" %@", [o name]];
  else if ([o isKindOfClass:[NSCalendar class]]) [out appendFormat:@" %@", [o calendarIdentifier]];
  else if ([o isKindOfClass:[NSUUID class]]) [out appendString:deep ? @"" : @" uuid"];
  else if ([o isKindOfClass:[NSIndexSet class]]) { [out appendString:@" "]; __block int n = 0; [o enumerateRangesUsingBlock:^(NSRange r, BOOL *stop) { [out appendFormat:@"%lu+%lu ", (unsigned long)r.location, (unsigned long)r.length]; *stop = ++n > 8; }]; }
  else if ([o isKindOfClass:[NSPredicate class]]) [out appendFormat:@" %@", clean([o predicateFormat])];
  else if ([o isKindOfClass:[NSExpression class]] || [o isKindOfClass:[NSURLRequest class]] || [o isKindOfClass:[NSUnit class]]) [out appendFormat:@" %@", clean([o description])];
  else if ([o isKindOfClass:[NSDateComponents class]]) [out appendFormat:@" %ld-%ld-%ld %ld:%ld:%ld w%ld", (long)[o year], (long)[o month], (long)[o day], (long)[o hour], (long)[o minute], (long)[o second], (long)[o weekday]];
  else if ([o isKindOfClass:[NSValue class]]) { const char *t = [o objCType]; NSUInteger size = 0; NSGetSizeAndAlignment(t, &size, NULL); if (size <= 128) { char b[128]; [o getValue:b]; [out appendString:@" "]; put(out, t, b, deep + 1); } }
#ifdef LAB_APPKIT
  else if ([o isKindOfClass:[NSColor class]]) { NSColor *c = [o colorUsingColorSpace:[NSColorSpace sRGBColorSpace]]; if (c) [out appendFormat:@" %.2f %.2f %.2f %.2f", [c redComponent], [c greenComponent], [c blueComponent], [c alphaComponent]]; }
  else if ([o isKindOfClass:[NSFont class]]) [out appendFormat:@" %@ %@", [o fontName], number([o pointSize])];
  else if ([o isKindOfClass:[NSImage class]]) [out appendFormat:@" %@", NSStringFromSize([o size])];
  else if ([o isKindOfClass:[NSBezierPath class]]) {
    NSInteger n = [o elementCount]; [out appendFormat:@" %ld:", (long)n];
    for (NSInteger i = 0; i < n && i < 16; i++) { NSPoint p[3]; NSBezierPathElement e = [o elementAtIndex:i associatedPoints:p]; [out appendFormat:@" %ld", (long)e]; for (int k = 0; k < (e == NSBezierPathElementCurveTo ? 3 : e == NSBezierPathElementClosePath ? 0 : 1); k++) [out appendFormat:@"(%@,%@)", number(round(p[k].x * 100) / 100), number(round(p[k].y * 100) / 100)]; }
  }
  else if ([o isKindOfClass:[NSAffineTransform class]]) { NSAffineTransformStruct s = [o transformStruct]; [out appendFormat:@" %@ %@ %@ %@ %@ %@", number(s.m11), number(s.m12), number(s.m21), number(s.m22), number(s.tX), number(s.tY)]; }
  else if ([o isKindOfClass:[NSMenuItem class]]) [out appendFormat:@" %@", clean([o title])];
  else if ([o isKindOfClass:[NSView class]] && !deep) [out appendFormat:@" %@", NSStringFromRect([o frame])];
#endif
  [out appendString:@">"];
}

static const char *skip(const char *t) { while (*t && strchr("rnNoORV", *t)) t++; return t; }

static void put(NSMutableString *out, const char *type, const void *at, int deep) {
  type = skip(type);
  switch (*type) {
    case 'v': return;
    case '@': case '#': show(out, *(id *)at, deep); return;
    case ':': [out appendString:*(SEL *)at ? NSStringFromSelector(*(SEL *)at) : @"NULL"]; return;
    case 'c': [out appendFormat:@"%d", *(signed char *)at]; return;
    case 'C': [out appendFormat:@"%u", *(unsigned char *)at]; return;
    case 'B': [out appendFormat:@"%d", *(unsigned char *)at != 0]; return;
    case 's': [out appendFormat:@"%d", *(short *)at]; return;
    case 'S': [out appendFormat:@"%u", *(unsigned short *)at]; return;
    case 'i': [out appendFormat:@"%d", *(int *)at]; return;
    case 'I': [out appendFormat:@"%u", *(unsigned *)at]; return;
    case 'l': case 'q': [out appendFormat:@"%lld", *(long long *)at]; return;
    case 'L': case 'Q': [out appendFormat:@"%llu", *(unsigned long long *)at]; return;
    case 'f': [out appendString:number(*(float *)at)]; return;
    case 'd': [out appendString:number(*(double *)at)]; return;
    case '*': { const char *s = *(const char **)at; [out appendString:s ? [NSString stringWithFormat:@"c\"%@\"", clean([NSString stringWithUTF8String:s] ?: @"?")] : @"NULL"]; return; }
    case '{': case '(': {
      const char *name = type + 1, *field = strchr(type, '='); if (!field) { [out appendString:@"{?}"]; return; }
      if (*type == '(' ) { [out appendString:@"(union)"]; return; }
      NSUInteger offset = 0; [out appendString:@"{"]; field++; BOOL first = YES; (void)name;
      while (*field && *field != '}') {
        if (*field == '"') { field = strchr(field + 1, '"') + 1; continue; }
        NSUInteger size = 0, align = 1; const char *next = NSGetSizeAndAlignment(field, &size, &align); if (!align) align = 1;
        offset = (offset + align - 1) / align * align; if (!first) [out appendString:@" "]; first = NO;
        put(out, field, (const char *)at + offset, deep + 1); offset += size; field = next;
      }
      [out appendString:@"}"]; return;
    }
    case '^': [out appendString:*(void **)at ? @"pointer" : @"NULL"]; return;
    default: [out appendFormat:@"?%c", *type]; return;
  }
}

static BOOL give(NSInvocation *call, const char *type, int index, Value v, int form) {  // form: how the value was written, see VALUES_
  Value a; memset(&a, 0, sizeof a); type = skip(type);
  double d = form == 'd' ? v.d : (double)v.i; long long i = form == 'd' ? (long long)v.d : v.i;
  switch (*type) {
    case 'c': case 'C': case 'B': a.bytes[0] = (unsigned char)i; break;
    case 's': case 'S': { short x = (short)i; memcpy(&a, &x, 2); break; }
    case 'i': case 'I': { int x = (int)i; memcpy(&a, &x, 4); break; }
    case 'l': case 'q': case 'L': case 'Q': a.i = i; break;
    case 'f': a.f = (float)d; break;
    case 'd': a.d = d; break;
    default: a = v;
  }
  [call setArgument:&a atIndex:index]; return YES;
}

// What a call changed: the simple properties of the receiver, before and after.
static NSMutableDictionary *look(id o, const char *class) {
  NSMutableDictionary *seen = [NSMutableDictionary dictionary];
  for (int i = 0; GETTERS_[i].class; i++) {
    if (strcmp(GETTERS_[i].class, class)) continue;
    SEL s = sel_registerName(GETTERS_[i].name); NSMethodSignature *sig = [o methodSignatureForSelector:s];
    if (!sig || [sig numberOfArguments] != 2 || [sig methodReturnLength] == 0 || [sig methodReturnLength] > 128) continue;
    @try {
      NSInvocation *c = [NSInvocation invocationWithMethodSignature:sig]; [c setSelector:s]; [c invokeWithTarget:o];
      Value v; memset(&v, 0, sizeof v); [c getReturnValue:&v]; NSMutableString *t = [NSMutableString string]; put(t, [sig methodReturnType], &v, 1);
      [seen setObject:t forKey:NSStringFromSelector(s)];
    } @catch (id e) { }
  }
  return seen;
}

static NSString *result(char **f, int n) {
  NSMutableString *out = [NSMutableString string]; Class c = objc_getClass(f[1]);
  if (!c) return @"no class";
  id target = c; SEL s = sel_registerName(f[3]); int which = atoi(f[4]);
  if (*f[2] == '-') {
    target = RECEIVER_(f[1], which);
    if (!target) return @"no receiver";
  }
  if (![target respondsToSelector:s]) return @"absent";
  NSMethodSignature *sig = [target methodSignatureForSelector:s];
  if (!sig || (int)[sig numberOfArguments] != n - 5 + 2) return @"other arguments";
  NSInvocation *call = [NSInvocation invocationWithMethodSignature:sig]; [call setSelector:s];
  NSError *error = nil; NSError **slot = &error; BOOL wants_error = NO;
  for (int i = 5; i < n; i++) {
    char *at = strchr(f[i], ':'); *at = 0; Value v; memset(&v, 0, sizeof v); int form = VALUE_(atoi(f[i]), atoi(at + 1), &v); *at = ':';
    if (form == 'e') { [call setArgument:&slot atIndex:i - 3]; wants_error = YES; continue; }
    // A value of the wrong size would say nothing about the method.
    NSUInteger size = 0; NSGetSizeAndAlignment(skip([sig getArgumentTypeAtIndex:i - 3]), &size, NULL);
    const char *t = skip([sig getArgumentTypeAtIndex:i - 3]); if ((form == 's' && *t != '{') || (form == 'o' && !strchr("@#", *t)) || (form == 'p' && !strchr("^*@", *t)) || size > sizeof v) return [NSString stringWithFormat:@"argument %d has type %s", i - 5, t];
    give(call, t, i - 3, v, form);
  }
  BOOL changes = *f[2] == '-' && *skip([sig methodReturnType]) == 'v'; NSDictionary *before = changes ? look(target, f[1]) : nil;
  [call invokeWithTarget:target];
  if (changes) {
    NSDictionary *after = look(target, f[1]); NSMutableArray *parts = [NSMutableArray array];
    for (NSString *k in after) if (![[after objectForKey:k] isEqual:[before objectForKey:k]]) [parts addObject:[NSString stringWithFormat:@"%@=%@", k, [after objectForKey:k]]];
    [parts sortUsingSelector:@selector(compare:)]; [out appendString:@"void "]; [out appendString:[parts componentsJoinedByString:@"; "]];
    if ([target isKindOfClass:[NSString class]] || [target isKindOfClass:[NSArray class]] || [target isKindOfClass:[NSDictionary class]] || [target isKindOfClass:[NSSet class]] || [target isKindOfClass:[NSData class]] || [target isKindOfClass:[NSAttributedString class]] || [target isKindOfClass:[NSIndexSet class]] || [target isKindOfClass:[NSOrderedSet class]]) { [out appendString:@" now "]; show(out, target, 0); }
  } else {
    NSUInteger size = [sig methodReturnLength]; char *b = calloc(1, size + 16); if (size) [call getReturnValue:b];
    put(out, [sig methodReturnType], b, 0); free(b);
  }
  if (wants_error) { [out appendString:@" error: "]; show(out, error, 0); }
  return out;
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

int main(int argc, char **argv) {
  if (argc < 3) return 2;
  pthread_t guard; pthread_create(&guard, NULL, memory, NULL);
  setvbuf(stdout, NULL, _IONBF, 0); setenv("TZ", "UTC", 1); tzset();
  NSAutoreleasePool *outer = [[NSAutoreleasePool alloc] init];
  [NSTimeZone setDefaultTimeZone:[NSTimeZone timeZoneForSecondsFromGMT:0]];
#ifdef LAB_APPKIT
  [NSApplication sharedApplication];
#endif
  FILE *in = fopen(argv[1], "r"); if (!in) return 2;
  char *line = NULL; size_t room = 0; long first = atol(argv[2]), end = argc > 3 ? atol(argv[3]) : -1;
  while (getline(&line, &room, in) > 0) {
    line[strcspn(line, "\n")] = 0; long id = atol(line); if (id < first) continue; if (end >= 0 && id >= end) break;
    char *f[24]; int n = 0; for (char *p = line; p && n < 24; n++) { f[n] = p; if ((p = strchr(p, '\t'))) *p++ = 0; }
    printf("@%ld\n", id); alarm(6);
    NSAutoreleasePool *pool = [[NSAutoreleasePool alloc] init]; NSString *said;
    @try { said = result(f, n); } @catch (NSException *e) { said = [e isKindOfClass:[NSException class]] ? [@"raises " stringByAppendingString:[e name]] : @"throws"; }
    printf("=%ld\t%s\n", id, [said UTF8String]); [pool drain]; alarm(0);
  }
  puts("END"); [outer drain]; return 0;
}
