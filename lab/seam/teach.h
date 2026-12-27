// teach.h: a part of seam.m. Teaching by force: the app is given macOS's answers. When the system here answers a question otherwise than macOS did (at the same place in the app, with the same values), that is written down
// and the app gets macOS's answer; so it stays on the way that it took there, and one run shows every wrong answer along that way instead of the first.
//
//   SEAM_TEACH=FILE   macOS's answers, made from one or two recordings by "seam.py lessons"
//                     Made from a recording of the app's other half (macOS on ARM, Darling on Intel), in which every place lies elsewhere, they go by the question instead: class, method, values
//   SEAM_PLAN=FILE    an experiment: which of macOS's answers the app gets in which of its functions (factory-next/intelligence). Lines "part<1>+<1>7 12": in this function all but questions 7 and 12;
//                     "part<1>-<1>7 12": these two and no other. Part "" is the start, "*" every function that no line names; a function without a line gets none. The numbers are those of the "N" lines of the lessons
//   SEAM_FORCE=0      compare only: the app keeps what it got (what forcing is measured against)
//
// More lines in the recording: "! seq answer" macOS's answer, which the app was given; "? seq answer" macOS's answer, which can't be given (an object of which only the class is known, where there is another one already);
// "x seq name reason" the call raised an exception here and not on macOS; "~ seq" the place is known, but there the app never asked this.
// "n seq number given" which question it was, by the lessons' own number, and whether the plan lets the app have macOS's answer.
// An object that macOS made and this system doesn't is replaced by an empty one of the same class, or of a made-up class of that name which answers everything with nothing.

typedef struct { int n, id; const char **answers; _Atomic int used; } Lesson;
static CFMutableDictionaryRef lessons, known_places, chains;  // question -> Lesson; "image+offset name" -> anything; class -> its line of ancestors
static BOOL forcing = YES;
typedef struct { BOOL all; int n, *ids; } Plan;  // all: every question but these; otherwise none but these
static CFMutableDictionaryRef plans; static Plan *_Atomic planned; static char *_Atomic part_now = "";
static void without_actions(const char *s, char *to, size_t room) {  // "button 'Open' [open:]" is "button 'Open'": private actions have other names on another system
	char *t = to, *end = to + room - 1;
	while (*s && t < end) { const char *e; if (*s == ' ' && s[1] == '[' && (e = strpbrk(s + 2, "[]")) && *e == ']') { s = e + 1; continue; } *t++ = *s++; }
	*t = 0;
}
static void part_begins(const char *name) {
	char b[900]; without_actions(name, b, sizeof b); part_now = strdup(b);
	if (plans) { Plan *p = (Plan *)CFDictionaryGetValue(plans, part_now); planned = p ?: (Plan *)(*b ? CFDictionaryGetValue(plans, "*") : NULL); }
}
static BOOL may_give(int id) {
	if (!forcing || !plans) return forcing;
	Plan *p = planned; if (!p) return NO;
	for (int i = 0; i < p->n; i++) if (p->ids[i] == id) return !p->all;
	return p->all;
}
extern void seam_call(Regs *r, void *to);

static BOOL hexes(const char *s, int n) { for (int i = 0; i < n; i++) if (!isxdigit(s[i])) return NO; return YES; }
static BOOL uuid(const char *s) { return hexes(s, 8) && s[8] == '-' && hexes(s + 9, 4) && s[13] == '-' && hexes(s + 14, 4) && s[18] == '-' && hexes(s + 19, 4) && s[23] == '-' && hexes(s + 24, 12); }
static BOOL word_in(char c) { return isalnum(c) || c == '_' || c == '.' || c == '$'; }
// What two recordings may say differently without meaning anything else: names of private classes, home and temporary folders, identifiers, addresses, the last digits of a fraction
static void simplify(const char *s, char *to, size_t room) {
	char *t = to, *end = to + room - 64;
	while (*s && t < end) {
		if (*s == '/') {
			if (!strncmp(s, "/Volumes/SystemRoot", 19)) { s += 19; continue; }
			if (!strncmp(s, "/private/var", 12) || !strncmp(s, "/private/tmp", 12) || !strncmp(s, "/private/etc", 12)) { s += 8; continue; }
			if (!strncmp(s, "/Users/", 7)) { s += 7; while (*s && !strchr("/\"\\ ", *s)) s++; *t++ = '~'; continue; }
			if (!strncmp(s, "/var/folders/", 13)) { const char *e = strstr(s, "/T"), *q = strchr(s, '"'); if (e && (!q || e < q)) { memcpy(t, "/tmp", 4); t += 4; s = e + 2; continue; } }
		}
		if (*s == '<' && (isalpha(s[1]) || s[1] == '_')) { const char *e = s + 1; while (word_in(*e)) e++; if (*e == '>') { *t++ = '<'; *t++ = '>'; s = e + 1; continue; } }
		BOOL begin = t == to || !word_in(t[-1]);
		if (begin && isxdigit(*s) && uuid(s)) { memcpy(t, "UUID", 4); t += 4; s += 36; continue; }
		if (begin && *s == '0' && s[1] == 'x' && hexes(s + 2, 6)) { memcpy(t, "ADDRESS", 7); t += 7; s += 2; while (isxdigit(*s)) s++; continue; }
		if (begin && (isdigit(*s) || (*s == '-' && isdigit(s[1])))) {
			const char *e = s + 1; BOOL broken = NO;
			while (isdigit(*e)) e++;
			if (*e == '.' && isdigit(e[1])) { broken = YES; e++; while (isdigit(*e)) e++; }
			if (*e == 'e' && (isdigit(e[1]) || ((e[1] == '-' || e[1] == '+') && isdigit(e[2])))) { broken = YES; e += 2; while (isdigit(*e)) e++; }
			if (!word_in(*e)) { if (broken) t += snprintf(t, 40, "%.5g", strtod(s, NULL)); else { size_t n = MIN(e - s, 40); memcpy(t, s, n); t += n; } s = e; continue; }
		}
		*t++ = *s++;
	}
	*t = 0;
}
static BOOL near_enough(const char *a, const char *b) {  // the same but for the last digits of its numbers
	while (*a && *b) {
		if ((isdigit(*a) || (*a == '-' && isdigit(a[1]))) && (isdigit(*b) || (*b == '-' && isdigit(b[1])))) {
			char *p, *q; double x = strtod(a, &p), y = strtod(b, &q);
			if (fabs(x - y) > 2e-5 * MAX(fabs(x), fabs(y)) + 1e-5) return NO;
			a = p; b = q; continue;
		}
		if (*a++ != *b++) return NO;
	}
	return *a == *b;
}
static BOOL agree(const char *ours, const char *theirs) {
	char a[6000], b[6000]; if (!strcmp(ours, theirs)) return YES;
	simplify(ours, a, sizeof a); simplify(theirs, b, sizeof b); return near_enough(a, b);
}

// ---- making what macOS gave
static NSString *read_text(const char **p) {  // from the opening quote on; nil if the recording cut it short
	const char *s = *p + 1; NSMutableString *o = [NSMutableString string];
	while (*s && *s != '"') {
		unichar u = (unsigned char)*s;
		if (*s == '\\') { unsigned v = 0; if (s[1] == 'u' && sscanf(s + 2, "%4x", &v) == 1) { u = v; s += 5; } else if (s[1]) u = *++s; }
		CFStringAppendCharacters((CFMutableStringRef)o, &u, 1); s++;
	}
	if (*s == '"') s++;
	BOOL cut = *s == '+'; if (cut) { s++; while (isdigit(*s)) s++; }
	*p = s; return cut ? nil : o;
}
static BOOL read_object(const char **p, id *to) {
	const char *s = *p; char *e; *to = nil; int n = 0;
	if (!strncmp(s, "nil", 3)) { *p = s + 3; return YES; }
	if (*s == '"') { *to = read_text(p); return *to != nil; }
	if (*s == '@') {
		if (!strncmp(s, "@true", 5)) { *p = s + 5; *to = @YES; return YES; }
		if (!strncmp(s, "@false", 6)) { *p = s + 6; *to = @NO; return YES; }
		const char *q = s + 1; while (isdigit(*q) || strchr("-+", *q)) { if (!*q) break; q++; }
		if (*q == '.' || *q == 'e') { *to = [NSNumber numberWithDouble:strtod(s + 1, &e)]; } else { *to = [NSNumber numberWithLongLong:strtoll(s + 1, &e, 10)]; }
		if (e == s + 1) return NO;
		*p = e; return YES;
	}
	if (!strncmp(s, "url \"", 5)) { *p = s + 4; NSString *t = read_text(p); *to = t ? [NSURL URLWithString:t] : nil; return *to != nil; }
	if (!strncmp(s, "styled \"", 8)) { *p = s + 7; NSString *t = read_text(p); *to = t ? [[[NSAttributedString alloc] initWithString:t] autorelease] : nil; return *to != nil; }
	if (!strncmp(s, "null", 4)) { *p = s + 4; *to = [NSNull null]; return YES; }
	if (!strncmp(s, "class ", 6)) { char name[256]; const char *q = s + 6; while (word_in(*q) && n < 255) name[n++] = *q++; name[n] = 0; *p = q; *to = (id)objc_getClass(name); return *to != nil; }
	if (!strncmp(s, "error \"", 7)) { *p = s + 6; NSString *t = read_text(p); if (!t) return NO; long code = strtol(*p, &e, 10); *p = e; *to = [NSError errorWithDomain:t code:code userInfo:nil]; return YES; }
	if (sscanf(s, "data%d(", &n) == 1 && n >= 0 && n <= 8) {
		uint8_t b[8]; const char *q = strchr(s, '(') + 1; for (int i = 0; i < n; i++, q += 2) { unsigned v; if (sscanf(q, "%2x", &v) != 1) return NO; b[i] = v; }
		*p = q + 1; *to = [NSData dataWithBytes:b length:n]; return YES;
	}
	int array = !strncmp(s, "array", 5) && isdigit(s[5]), set = !strncmp(s, "set", 3) && isdigit(s[3]), map = !strncmp(s, "dictionary", 10) && isdigit(s[10]);
	if (!array && !set && !map) return NO;
	n = atoi(s + (array ? 5 : set ? 3 : 10)); s = strchr(s, '('); if (!s) return NO;
	s++; NSMutableArray *some = [NSMutableArray array], *names = [NSMutableArray array];
	if (set && n) return NO;
	while (*s && *s != ')') {
		id x = nil;
		if (map) { NSString *k = *s == '"' ? read_text(&s) : nil; if (!k || strncmp(s, ": ", 2)) return NO; s += 2; [names addObject:k]; }
		if (!read_object(&s, &x) || !x) return NO;
		[some addObject:x]; if (!strncmp(s, ", ", 2)) s += 2;
	}
	if (*s != ')' || (int)[some count] != n) return NO;
	*p = s + 1; *to = array ? [NSMutableArray arrayWithArray:some] : set ? [NSMutableSet set] : [NSMutableDictionary dictionaryWithObjects:some forKeys:names]; return YES;
}

static id nothing_signature(id me, SEL _cmd, SEL s) { struct objc_super up = { me, class_getSuperclass(object_getClass(me)) }; id g = ((id (*)(struct objc_super *, SEL, SEL))objc_msgSendSuper)(&up, _cmd, s); return g ?: [NSMethodSignature signatureWithObjCTypes:"@@:"]; }
static void nothing_forward(id me, SEL _cmd, NSInvocation *v) { NSUInteger n = [[v methodSignature] methodReturnLength]; if (n) { void *zero = calloc(1, n); [v setReturnValue:zero]; free(zero); } }
static id stand_in(const char *name) {  // for an object that macOS made and this system doesn't
	const char *line = CFDictionaryGetValue(chains, name); char copy[1600]; strlcpy(copy, line ?: name, sizeof copy);
	char *rest = copy, *one, *made_up = NULL; Class real = Nil;
	while ((one = strsep(&rest, "\t"))) { if ((real = objc_getClass(one))) break; if (!made_up) made_up = one; }
	if (!real) real = [NSObject class];
	if (made_up) {
		Class c = objc_allocateClassPair(real, made_up, 0);
		if (c) { class_addMethod(c, @selector(methodSignatureForSelector:), (IMP)nothing_signature, "@@::"); class_addMethod(c, @selector(forwardInvocation:), (IMP)nothing_forward, "v@:@"); objc_registerClassPair(c); real = c; }
	}
	id o = nil;
	@try { o = [[real alloc] init]; } @catch (id e) { o = nil; }
	return o ?: class_createInstance(real, 0);
}

static BOOL read_struct(const char **p, const char *type, uint8_t *to) {  // {1,2,{3,4}} into its members
	const char *m = inside_of(bare(type)), *s = *p; size_t o = 0; if (*s++ != '{') return NO;
	while (*m && *m != '}') {
		if (*m == '"') { m++; while (*m && *m != '"') m++; if (*m) m++; continue; }
		Form g = form(m); o = (o + g.align - 1) / g.align * g.align; if (o + g.size > 128) return NO;
		char *e = NULL;
		switch (*bare(m)) {
			case '{': if (!read_struct(&s, m, to + o)) return NO; e = (char *)s; break;
			case 'd': *(double *)(to + o) = strtod(s, &e); break;
			case 'f': *(float *)(to + o) = strtof(s, &e); break;
			case 'q': case 'Q': *(uint64_t *)(to + o) = *s == '-' ? (uint64_t)strtoll(s, &e, 10) : strtoull(s, &e, 10); break;
			case 'i': case 'I': case 'l': case 'L': *(uint32_t *)(to + o) = (uint32_t)strtoll(s, &e, 10); break;
			case 's': case 'S': *(uint16_t *)(to + o) = (uint16_t)strtol(s, &e, 10); break;
			case 'c': case 'C': case 'B': *(to + o) = (uint8_t)strtol(s, &e, 10); break;
			default: return NO;
		}
		if (!e || (e == s && *bare(m) != '{')) return NO;
		s = e; if (*s == ',') s++;
		o += g.size; m = after(m);
	}
	if (*s != '}') return NO;
	*p = s + 1; return YES;
}
static void give(Regs *r, uint64_t whole, uint64_t second) {
#if __arm64__
	r->x[0] = whole; r->x[1] = second;
#else
	r->x[6] = whole; r->x[2] = second;
#endif
}

// Puts macOS's answer where the app looks for it. NO: it can't be made from what the recording says
static BOOL force(Regs *r, const char *type, const char *theirs, id ours, BOOL of_a_value) {
	const char *s = theirs; char *e;
	if (!type) {  // nobody here knows the method: the text tells what it was
		if (!strncmp(s, "void", 4)) return YES;
		if (isdigit(*s) || *s == '-') { double d = strtod(s, &e); give(r, (uint64_t)(int64_t)d, 0); r->q[0] = d; return YES; }
		if (*s == '{') return NO;
		type = "@";
	}
	type = bare(type);
	switch (*type) {
		case 'v': return YES;
		case 'c': case 'C': case 'B': case 's': case 'S': case 'i': case 'I': case 'l': case 'L': case 'q': case 'Q': {
			if (of_a_value || !(isdigit(*s) || *s == '-')) return NO;  // how long a text is goes with the text
			give(r, *s == '-' ? (uint64_t)strtoll(s, NULL, 10) : strtoull(s, NULL, 10), 0); return YES;
		}
		case 'd': r->q[0] = strtod(s, NULL); return isdigit(*s) || *s == '-';
		case 'f': { float f = strtof(s, NULL); memcpy(&r->q[0], &f, 4); return isdigit(*s) || *s == '-'; }
		case ':': give(r, strcmp(s, "nil") ? (uint64_t)(void *)sel_registerName(s + 1) : 0, 0); return YES;
		case '#': if (!strncmp(s, "class ", 6)) { id c = nil; if (!read_object(&s, &c)) return NO; give(r, (uint64_t)c, 0); return YES; } give(r, 0, 0); return !strcmp(s, "nil");
		case '*': if (!strcmp(s, "nil")) { give(r, 0, 0); return YES; } if (*s == 'c') { s++; NSString *t = read_text(&s); if (!t) return NO; give(r, (uint64_t)strdup([t UTF8String]), 0); return YES; } return NO;
		case '^': if (!strcmp(s, "nil")) { give(r, 0, 0); return YES; } if (strncmp(type, "^{__CF", 6) && strncmp(type, "^{CG", 4)) return NO; break;
		case '@': break;
		case '{': {
			Form f = form(type); uint8_t b[128] = { 0 }; if (!f.known || f.size > 128 || !read_struct(&s, type, b)) return NO;
#if __arm64__
			if ((f.all == 'd' || f.all == 'f') && f.parts <= 4) { size_t w = f.all == 'd' ? 8 : 4; for (int i = 0; i < f.parts; i++) memcpy(&r->q[2 * i], b + i * w, w); return YES; }
			if (f.size <= 16) { memcpy(r->x, b, 16); return YES; }
			memcpy((void *)r->x8, b, f.size); return YES;
#else
			if (f.size > 16) { if (!r->x[6]) return NO; memcpy((void *)r->x[6], b, f.size); return YES; }  // where the app wanted it, and the call has given that back
			if (f.all != 'd' && f.all != 'f') { give(r, *(uint64_t *)b, *(uint64_t *)(b + 8)); return YES; }
			memcpy(&r->q[0], b, 8); memcpy(&r->q[2], b + 8, 8); return YES;
#endif
		}
		default: return NO;
	}
	if (type[1] == '?') { if (strcmp(s, "nil")) return NO; give(r, 0, 0); return YES; }
	id o = nil;
	if (*s == '<') {
		if (ours) return NO;  // another object of that class is there already: what it says will tell
		char name[256]; int n = 0; for (s++; word_in(*s) && n < 255; s++) name[n++] = *s;
		name[n] = 0; o = stand_in(name);
	} else if (!read_object(&s, &o)) return NO;
	give(r, (uint64_t)[o retain], 0); return YES;  // whoever thinks that it is his may let it go; the others leave it lying
}

static char *copy_simple(const char *s) { static char b[8000]; simplify(s, b, sizeof b); return strdup(b); }
static void learn_lessons(const char *file) {
	CFDictionaryKeyCallBacks keys = { 0, NULL, NULL, NULL, same_text, hash_text };
	lessons = CFDictionaryCreateMutable(NULL, 0, &keys, NULL); known_places = CFDictionaryCreateMutable(NULL, 0, &keys, NULL); chains = CFDictionaryCreateMutable(NULL, 0, &keys, NULL);
	int id = 0;
	FILE *f = fopen(file, "r"); char *row = NULL; size_t room = 0; if (!f) { fprintf(stderr, "seam: %s: %s\n", file, strerror(errno)); return; }
	while (getline(&row, &room, f) > 0) {  // "K<1>class<1>line of ancestors" or "L<1>image+offset name<1>values<1>answer", or "L<1>?class name<1>values<1>answer" for one that goes by the question, with "part<2>" before the "?" if it holds in this function of the app only; "N<1>number<1>": of the lines from here on; <1> is the character with the number 1
		row[strcspn(row, "\n")] = 0; char *rest = row, *kind = strsep(&rest, "\1"), *a = strsep(&rest, "\1"), *b = strsep(&rest, "\1"); if (!b) continue;
		if (*kind == 'K') { CFDictionarySetValue(chains, strdup(a), strdup(b)); continue; }
		if (*kind == 'N') { id = atoi(a); continue; }
		if (!rest) continue;
		char *question = NULL, *simple = copy_simple(b); asprintf(&question, "%s\1%s", a, simple); free(simple);
		Lesson *l = (Lesson *)CFDictionaryGetValue(lessons, question);
		if (!l) { l = calloc(1, sizeof *l); l->id = id; CFDictionarySetValue(lessons, question, l); } else free(question);
		if (!CFDictionaryContainsKey(known_places, a)) CFDictionarySetValue(known_places, strdup(a), l);
		l->answers = realloc(l->answers, (l->n + 1) * sizeof *l->answers); l->answers[l->n++] = strdup(rest);
	}
	fclose(f); free(row);
	const char *plan = getenv("SEAM_PLAN"); if (!plan) return;
	plans = CFDictionaryCreateMutable(NULL, 0, &keys, NULL); row = NULL; f = fopen(plan, "r"); if (!f) { fprintf(stderr, "seam: %s: %s\n", plan, strerror(errno)); return; }  // no plan to be read: nothing is given
	while (getline(&row, &room, f) > 0) {
		row[strcspn(row, "\n")] = 0; char *rest = row, *a = strsep(&rest, "\1"), *how = strsep(&rest, "\1"), *one; if (!how || !rest) continue;
		char b[900]; without_actions(a, b, sizeof b); Plan *p = calloc(1, sizeof *p); p->all = *how == '+';
		while ((one = strsep(&rest, " "))) if (*one) { p->ids = realloc(p->ids, (p->n + 1) * sizeof *p->ids); p->ids[p->n++] = atoi(one); }
		CFDictionarySetValue(plans, strdup(b), p);
	}
	fclose(f); free(row); part_begins("");
}

static Lesson *lesson(const char *place, const char *simple) {
	char *key = NULL; asprintf(&key, "%s\1%s", place, simple); Lesson *l = (Lesson *)CFDictionaryGetValue(lessons, key); free(key); return l;
}
// By the question alone. who: whom the app asked, Nil for a function and for a value, which stands in the question itself. The object here may be of a private class that macOS doesn't have, and the other way round:
// the lesson stands under the class that macOS had and under its nearest public one, and is looked for under the class here and all above it
static Lesson *lesson_of_question(Class who, BOOL plus, const char *name, const char *simple) {
	const char *part = part_now; Class c;
	for (int here = 1; here >= 0; here--) {  // what holds in this function of the app goes before what holds always
		char key[1500], head[904] = ""; if (here) snprintf(head, sizeof head, "%s\2", part);
		if (!who) { snprintf(key, sizeof key, "%s? %s", head, name); Lesson *l = lesson(key, simple); if (l) return l; }
		for (c = who; c; c = class_getSuperclass(c)) { snprintf(key, sizeof key, "%s?%s%s %s", head, plus ? "+" : "", class_getName(c), name); Lesson *l = lesson(key, simple); if (l) return l; }
	}
	return NULL;
}
// Makes the call, compares, and gives the app what macOS gave. line: what was written about the question, from the values on. Gives YES if the place should go on being watched
static BOOL teach(Regs *r, void *to, const char *place, const char *question, BOOL of_a_value, Class who, BOOL plus, const char *name) {
	id raised = nil; int saved = errno;
	pthread_setspecific(inside, NULL); errno = saved;
	@try { seam_call(r, to); } @catch (id e) { raised = e; }
	saved = errno; pthread_setspecific(inside, (void *)1);
	char line[6000], ours[6000], simple[8000]; Text t = { ours, ours + sizeof ours }; uint8_t b[160]; id object = nil;
	if (!raised) {
		if (r->types) { const char *s = bare(r->types); const void *v = *s == 'v' ? b : answer(r, s, b); put_value(&t, s, v, 0); if (v && (*s == '@' || *s == '^')) object = *(id *)v; }
		for (int i = 0; i < r->out_count; i++) { id o = nil; put(&t, "\t"); if (!readable(r->outs[i], &o, 8)) put(&t, "?"); else if ((void *)o == r->before[i]) put(&t, o ? "untouched" : "nil"); else put_object(&t, o, 0); }
		*t.p = 0; t = (Text){ line, line + sizeof line }; put(&t, "=\t%llu\t%s", r->seq, ours); send(&t, line);
	} else {
		BOOL named = [raised isKindOfClass:[NSException class]]; t = (Text){ line, line + sizeof line };
		put(&t, "x\t%llu\t", r->seq); put_text(&t, named ? [raised name] : @"not an NSException", 60); put(&t, " "); put_text(&t, named ? [raised reason] ?: @"" : @"", 300); send(&t, line);
	}
	simplify(question, simple, sizeof simple);
	Lesson *l = !r->types ? (Lesson *)CFDictionaryGetValue(known_places, place) : lesson(place, simple) ?: lesson_of_question(who, plus, name, simple); BOOL watch = NO;  // of a method that isn't here nobody knows what it was given
	const char *theirs = l ? l->answers[MIN(l->used++, l->n - 1)] : NULL;
	if (!theirs) { if (CFDictionaryContainsKey(known_places, place)) { t = (Text){ line, line + sizeof line }; put(&t, "~\t%llu", r->seq); send(&t, line); } }
	else if (!strcmp(theirs, "?")) theirs = NULL;  // macOS itself doesn't say the same twice
	if (theirs && (raised || !agree(ours, theirs))) {
		char *first = strdup(theirs); first[strcspn(first, "\t")] = 0;  // without what came back through pointers
		watch = YES; BOOL did = NO, may = may_give(l->id);
		if (l->id) { t = (Text){ line, line + sizeof line }; put(&t, "n\t%llu\t%d\t%d", r->seq, l->id, may); send(&t, line); }
		if (may) @try { did = force(r, r->types ?: NULL, first, raised ? nil : object, of_a_value); } @catch (id e) { did = NO; }
		if (raised && may && !did) { give(r, 0, 0); r->q[0] = 0; did = YES; }
		t = (Text){ line, line + sizeof line }; put(&t, "%c\t%llu\t%s", did ? '!' : '?', r->seq, theirs); send(&t, line); free(first);
		if (did) raised = nil;
	}
	pthread_setspecific(inside, NULL); errno = saved;
	if (raised) @throw raised;
	return watch;
}
