// seam.m: rides in an app (DYLD_INSERT_LIBRARIES) and writes down what crosses the border between the app's own code and the system: each message that the app sends to a class of the system,
// with its values and the answer; each method of the app that the system calls (delegates, overrides, actions); each function of the system's frameworks that it calls. The same app, on genuine macOS
// and in Darling, gives two such records whose lines name the same places in the app. seam.py lays them side by side: the first answer that differs is where the trouble begins.
//
//   SEAM=FILE            where to write; without it nothing happens
//   SEAM_MOST=3          how often a place may speak
//   SEAM_FUNCTIONS=FILE  the types of functions, "name<TAB>type code" per line; a function that isn't there is only named
//   SEAM_SWIFT=1         also the functions of Swift libraries, by name
//   SEAM_TEACH=FILE      give the app macOS's answers where they differ (teach.h)
//
// Lines (tab-separated): "m seq thread place class selector values..." a message to the system; "c ..." the system calls the app; "f seq thread place function values..."; "w ..." a Swift function;
// "= seq answer" what came back; "P seq NAME" from here on the app does NAME (seam_part, called by the explorer in witness.m), and every place may speak SEAM_MOST times again; "K class parents..." once for each class met; "I n name base" the app's own images; "R processor" the app starts here (once more). A place is image number + offset. No addresses, so that two runs can be compared.
#import <Foundation/Foundation.h>
#import <objc/message.h>
#import <objc/runtime.h>
#include <ctype.h>
#include <dlfcn.h>
#include <errno.h>
#include <fcntl.h>
#include <mach-o/dyld.h>
#include <mach-o/loader.h>
#include <mach-o/nlist.h>
#include <mach/mach.h>
#include <math.h>
#include <pthread.h>
#include <stdatomic.h>
#include <sys/stat.h>
#include <unistd.h>

#define STUBS 49152
#define PLACES (1 << 21)
typedef struct { void *to; _Atomic uint32_t count; uint32_t what; const char *name, *types; } Door;
typedef struct { _Atomic uint64_t place; _Atomic uint32_t count; _Atomic uint32_t skipped; } Place;
typedef struct {
	uint64_t x[10];        // x0-x8; Intel: rdi rsi rdx rcx r8 r9 rax
	double q[16];          // the low half of vector register n is q[2 * n]
	uint8_t *stack;        // arguments that found no register
	uint64_t place;        // where the call returns to
	void *entry;
	uint64_t kind, self;   // Swift's self
	uint32_t straight;     // 1: nothing to say, no way back through here
	uint32_t spare;        // 1: the answer is an object that isn't ready yet
	uint64_t seq, x8;      // from here on only for C
	const char *types;
	void *outs[4];         // values that the callee may fill (NSError **)
	int out_count;
	void *before[4];       // what was there: if it still is, nothing was given (and it may never have been anything)
	uint64_t words;        // Intel: how many words of the caller's stack are handed on (seam_asm.S knows the place: 352)
} Regs;
_Static_assert(!__x86_64__ || offsetof(Regs, words) == 352, "seam_asm.S");
_Static_assert(sizeof(Door) == 32 && sizeof(Place) == 16, "seam_asm.S counts on these sizes");
_Static_assert(offsetof(Regs, stack) == 208 && offsetof(Regs, entry) == 224 && offsetof(Regs, self) == 240 && offsetof(Regs, straight) == 248 && sizeof(Regs) <= 512, "seam_asm.S counts on these places");

extern char seam_stubs[];
Door *seam_doors;
Place *seam_places;
uint32_t seam_most = 3;
static uint32_t each = 3;  // seam_most is where a count ends; with each part of the run (seam_part) that end moves on by so many
static inline BOOL behind(_Atomic uint32_t *count) { if (*count + each >= seam_most) return NO; *count = seam_most - each; return YES; }  // silent in the parts before: that is not saved up
void *seam_real_msgSend, *seam_real_msgSendSuper2, *seam_real_msgSend_stret, *seam_real_msgSendSuper2_stret;
extern void seam_msgSend(void), seam_msgSendSuper2(void);
#if __x86_64__
extern void seam_msgSend_stret(void), seam_msgSendSuper2_stret(void);
#define STUB 16
#else
#define STUB 8
#endif

static int out = -1, doors;
static pthread_key_t inside;  // this thread is in here: what it calls now is our own business
static _Atomic uint64_t sequence;
static _Atomic int threads;
static pthread_key_t number;

// ---- the app's own images ----
typedef struct { uintptr_t base, low, high; char name[200]; } Image;
static Image images[256];
static _Atomic int image_count;
static char bundle[1200];

static int image_of(uint64_t p) {
	int n = image_count;
	for (int i = 0; i < n; i++) if (p >= images[i].low && p < images[i].high) return i;
	return -1;
}

// ---- text ----
typedef struct { char *p, *end; } Text;
static void put(Text *t, const char *format, ...) __attribute__((format(printf, 2, 3)));
static void put(Text *t, const char *format, ...) {
	va_list a; va_start(a, format);
	int n = vsnprintf(t->p, t->end - t->p, format, a);
	va_end(a);
	t->p = n < 0 ? t->p : t->p + n >= t->end ? t->end - 1 : t->p + n;
}
static void send(Text *t, char *begin) {
	if (t->p == t->end - 1) t->p--;
	*t->p++ = '\n';
	ssize_t n = write(out, begin, t->p - begin); (void)n;
}
static BOOL readable(const void *p, void *to, size_t n) {
	vm_size_t got = 0;
	return p && vm_read_overwrite(mach_task_self(), (vm_address_t)p, n, (vm_address_t)to, &got) == KERN_SUCCESS && got == n;
}

// ---- which classes are real, and what they are ----
enum { UNKNOWN, OTHER, STRING, NUMBER, ARRAY, DICTIONARY, SET, DATA, DATE, URL, NIL, ATTRIBUTED, FAULT, VALUE, EXCEPTION, NOTIFICATION, INDEXES };
static const char *const NAMES[] = { NULL, NULL, "NSString", "NSNumber", "NSArray", "NSDictionary", "NSSet", "NSData", "NSDate", "NSURL", "NSNull", "NSAttributedString", "NSError", "NSValue", "NSException", "NSNotification", "NSIndexSet" };
typedef struct { _Atomic uintptr_t c; _Atomic uint8_t family; } Known;
#define KNOWN (1 << 18)
static Known *known;
static pthread_mutex_t lock = PTHREAD_MUTEX_INITIALIZER;
static Known *find(uintptr_t c) {
	for (size_t i = (c >> 4) * 0x9E3779B97F4A7C15ull >> 46, n = 0; n < 4096; i = (i + 1) & (KNOWN - 1), n++) {
		uintptr_t was = known[i].c;
		if (was == c || !was) return &known[i];
	}
	return NULL;
}
static void learn(void) {
	static double last;
	double now = CFAbsoluteTimeGetCurrent();
	if (now - last < 0.05) return;
	unsigned n = 0; Class *all = objc_copyClassList(&n);
	for (unsigned i = 0; i < n; i++) for (int meta = 0; meta < 2; meta++) {
		uintptr_t c = (uintptr_t)(meta ? object_getClass(all[i]) : all[i]); Known *k = find(c);
		if (k && !k->c) k->c = c;
	}
	free(all); last = CFAbsoluteTimeGetCurrent();
}
static int family(Class c) {
	Known *k = find((uintptr_t)c);
	if (!k || !k->c) { pthread_mutex_lock(&lock); learn(); pthread_mutex_unlock(&lock); k = find((uintptr_t)c); }
	if (!k || !k->c) return UNKNOWN;
	if (k->family) return k->family;
	int f = OTHER; char line[1600]; Text t = { line, line + sizeof line };
	put(&t, "K");
	for (Class up = c; up; up = class_getSuperclass(up)) {
		const char *name = class_getName(up); put(&t, "\t%s", name);
		if (f == OTHER) for (int i = STRING; i <= INDEXES; i++) if (!strcmp(name, NAMES[i])) f = i;
	}
	if (image_of((uintptr_t)c) >= 0) f = OTHER;  // the app's own: asking it would be a part of the story
	k->family = f;
	if (!class_isMetaClass(c)) send(&t, line);
	return f;
}
static Class class_of(id o) {  // nil: not an object that one may ask
	uintptr_t p = (uintptr_t)o; uint64_t head;
#if __arm64__
	BOOL tagged = p >> 63;
#else
	BOOL tagged = p & 1;
#endif
	if (!tagged && (p & 7 || !readable(o, &head, 8) || !head)) return nil;
	Class c = object_getClass(o);
	return c && family(c) != UNKNOWN ? c : nil;
}

static void put_text(Text *t, NSString *s, NSUInteger most) {
	if (!s) { put(t, "nil"); return; }  // an attributed string that a nib is still making
	NSUInteger n = CFStringGetLength((CFStringRef)s), i; UniChar u[200]; most = MIN(most, 200);
	CFStringGetCharacters((CFStringRef)s, CFRangeMake(0, MIN(n, most)), u);
	put(t, "\"");
	for (i = 0; i < MIN(n, most); i++) {
		if (u[i] == '"' || u[i] == '\\') put(t, "\\%c", u[i]); else if (u[i] >= 32 && u[i] < 127) put(t, "%c", u[i]); else put(t, "\\u%04x", u[i]);
	}
	put(t, n > most ? "\"+%lu" : "\"", (unsigned long)(n - most));
}

static const char *put_value(Text *t, const char *type, const void *at, int deep);

// Which object it is, after a \2: its address without the low bits. seam.py leaves it out of every comparison; retrace.py follows an object with it from its making to the call in question.
static BOOL which = YES;
static void put_which(Text *t, id o) {
#if __arm64__
	if ((uintptr_t)o >> 63) return;
#else
	if ((uintptr_t)o & 1) return;
#endif
	if (which && o) put(t, "\2%lx", (unsigned long)((uintptr_t)o >> 4));
}

static void put_what(Text *t, id o, int deep);
static void put_object(Text *t, id o, int deep) {
	put_what(t, o, deep); Class c = class_of(o);
	if (!c || class_isMetaClass(c)) return;
	int f = family(c);
	if (f == OTHER) { t->p--; put_which(t, o); put(t, ">"); } else if (f != NUMBER && f != NIL && (deep == 0 || f != STRING)) put_which(t, o);
}
static void put_what(Text *t, id o, int deep) {
	if (!o) { put(t, "nil"); return; }
	Class c = class_of(o);
	if (!c) { put(t, "?"); return; }
	if (class_isMetaClass(c)) { put(t, "class %s", class_getName((Class)o)); return; }
	@try {
		switch (family(c)) {
			case STRING: put_text(t, o, deep ? 60 : 160); return;
			case NUMBER:
				if (CFGetTypeID((CFTypeRef)o) == CFBooleanGetTypeID()) put(t, "@%s", [o boolValue] ? "true" : "false");
				else if (CFNumberIsFloatType((CFNumberRef)o)) put(t, "@%.9g", [o doubleValue]);
				else put(t, "@%lld", [o longLongValue]);
				return;
			case ARRAY: case SET: {
				NSUInteger n = [o count], i = 0;
				put(t, "%s%lu(", family(c) == ARRAY ? "array" : "set", (unsigned long)n);
				if (family(c) == ARRAY && deep < 2) for (; i < MIN(n, 4); i++) { if (i) put(t, ", "); put_object(t, [o objectAtIndex:i], deep + 1); }
				put(t, n > i ? "...)" : ")"); return;
			}
			case DICTIONARY: {
				NSUInteger n = [o count]; put(t, "dictionary%lu(", (unsigned long)n);
				if (deep < 2) {
					NSMutableArray *keys = [NSMutableArray array];
					for (id k in o) if (class_of(k) && family(object_getClass(k)) == STRING) [keys addObject:k];
					[keys sortUsingSelector:@selector(compare:)]; NSUInteger i = 0;
					for (NSString *k in keys) { if (i++ == 8) break; if (i > 1) put(t, ", "); put_text(t, k, 60); put(t, ": "); put_object(t, [o objectForKey:k], deep + 1); }
				}
				put(t, ")"); return;
			}
			case DATA: { NSUInteger n = [o length]; const uint8_t *b = [o bytes]; put(t, "data%lu(", (unsigned long)n); for (NSUInteger i = 0; i < MIN(n, 8); i++) put(t, "%02x", b[i]); put(t, ")"); return; }
			case DATE: put(t, "date"); return;
			case URL: put(t, "url "); put_text(t, [o absoluteString], 160); return;
			case NIL: put(t, "null"); return;
			case ATTRIBUTED: put(t, "styled "); put_text(t, [o string], 80); return;
			case FAULT: put(t, "error "); put_text(t, [o domain], 60); put(t, " %ld", (long)[o code]); return;
			case EXCEPTION: put(t, "exception "); put_text(t, [o name], 60); put(t, " "); put_text(t, [o reason] ?: @"", 160); return;
			case NOTIFICATION: put(t, "notification "); put_text(t, [o name], 80); return;
			case INDEXES: { NSUInteger n = [o count]; put(t, "indexes%lu(", (unsigned long)n); NSUInteger i = [o firstIndex]; for (int k = 0; k < 6 && i != NSNotFound; k++, i = [o indexGreaterThanIndex:i]) put(t, k ? ",%lu" : "%lu", (unsigned long)i); put(t, ")"); return; }
			case VALUE: {
				const char *type = [o objCType]; NSUInteger size = 0; NSGetSizeAndAlignment(type, &size, NULL);
				if (size && size <= 128) { char b[128]; [o getValue:b]; put(t, "value "); put_value(t, type, b, 1); return; }
			}
		}
	} @catch (id e) { put(t, "!"); return; }
	put(t, "<%s>", class_getName(c));
}

// ---- type codes ----
static const char *bare(const char *s) { while (*s && strchr("rnNoORVA+j", *s)) s++; return s; }
static const char *after(const char *s) {  // where the next type begins
	s = bare(s);
	switch (*s) {
		case '^': return after(s + 1);
		case '@':
			if (s[1] == '?') { s += 2; if (*s == '<') { int d = 0; do { d += (*s == '<') - (*s == '>'); s++; } while (*s && d); } return s; }
			if (s[1] == '"') { s += 2; while (*s && *s != '"') s++; return *s ? s + 1 : s; }
			return s + 1;
		case '{': case '(': case '[': { int d = 0; do { d += (*s == '{' || *s == '(' || *s == '[') - (*s == '}' || *s == ')' || *s == ']'); s++; } while (*s && d); return s; }
		case 'b': s++; while (isdigit(*s)) s++; return s;
		case 0: return s;
	}
	return s + 1;
}
static const char *next_type(const char *s) { s = after(s); while (isdigit(*s) || *s == '-') s++; return s; }  // with the offsets that the runtime writes between them
static const char *inside_of(const char *s) {  // the first member of a structure
	s++; while (*s && *s != '=' && *s != '}' && *s != ')') s++;
	return *s == '=' ? s + 1 : s;
}
typedef struct { size_t size, align; int parts; char all; BOOL known; } Form;  // all: 'd' or 'f' if it holds nothing else, 'i' otherwise
static Form form(const char *s) {
	s = bare(s);
	switch (*s) {
		case 'c': case 'C': case 'B': return (Form){ 1, 1, 1, 'i', YES };
		case 's': case 'S': return (Form){ 2, 2, 1, 'i', YES };
		case 'i': case 'I': return (Form){ 4, 4, 1, 'i', YES };
		case 'l': case 'L': return (Form){ 4, 4, 1, 'i', YES };
		case 'f': return (Form){ 4, 4, 1, 'f', YES };
		case 'd': return (Form){ 8, 8, 1, 'd', YES };
		case 'q': case 'Q': case '@': case '#': case ':': case '*': case '^': return (Form){ 8, 8, 1, 'i', YES };
		case 'v': return (Form){ 0, 1, 0, 'i', YES };
		case '{': {
			Form f = { 0, 1, 0, 0, YES }; const char *m = inside_of(s);
			if (*m == '}') return (Form){ 0, 1, 0, 'i', NO };
			while (*m && *m != '}') {
				if (*m == '"') { m++; while (*m && *m != '"') m++; if (*m) m++; continue; }
				Form g = form(m); if (!g.known) f.known = NO;
				f.size = (f.size + g.align - 1) / g.align * g.align + g.size; f.align = MAX(f.align, g.align); f.parts += g.parts;
				f.all = !f.all || f.all == g.all ? g.all : 'i'; m = after(m);
			}
			f.size = (f.size + f.align - 1) / f.align * f.align; return f;
		}
		case '[': { int n = atoi(s + 1); s++; while (isdigit(*s)) s++; Form g = form(s); g.size *= n; g.parts *= n; return g; }
	}
	return (Form){ 8, 8, 1, 'i', NO };
}

// ---- where the values lie ----
typedef struct { Regs *r; int whole, fraction; size_t stack; } Cursor;
static const void *take(Cursor *c, const char *type, uint8_t *buffer) {
	Form f = form(type); Regs *r = c->r; size_t words = (f.size + 7) / 8;
	const uint8_t *from;
#if __arm64__
	BOOL fractions = (f.all == 'd' || f.all == 'f') && f.parts <= 4;
	if (fractions) {
		if (c->fraction + f.parts <= 8) {
			for (int i = 0; i < f.parts; i++) { size_t w = f.all == 'd' ? 8 : 4; memcpy(buffer + i * w, &r->q[2 * (c->fraction + i)], w); }
			c->fraction += f.parts; return buffer;
		}
		c->fraction = 8;
	} else if (f.size > 16) {
		uint64_t p = 0;
		if (c->whole < 8) p = r->x[c->whole++]; else { memcpy(&p, r->stack + (c->stack = (c->stack + 7) & ~7ul), 8); c->stack += 8; }
		return readable((void *)p, buffer, MIN(f.size, 128)) ? buffer : NULL;
	} else {
		if (c->whole + words <= 8) { memcpy(buffer, &r->x[c->whole], MAX(words, 1) * 8); c->whole += MAX(words, 1); return buffer; }
		c->whole = 8;
	}
	size_t align = f.parts > 1 ? 8 : f.align;  // Apple packs them
	c->stack = (c->stack + align - 1) / align * align; from = r->stack + c->stack; c->stack += f.size;
#else
	if (f.size <= 16) {
		uint8_t kinds[2] = { 0, 0 };  // each half: fractions only, or not
		if (f.all == 'd' || f.all == 'f') kinds[0] = kinds[1] = 1;
		int fr = 0, wh = 0; for (size_t i = 0; i < words; i++) kinds[i] ? fr++ : wh++;
		if (c->whole + wh <= 6 && c->fraction + fr <= 8) {
			for (size_t i = 0; i < words; i++) memcpy(buffer + 8 * i, kinds[i] ? (void *)&r->q[2 * c->fraction++] : (void *)&r->x[c->whole++], 8);
			return buffer;
		}
	}
	from = r->stack + c->stack; c->stack += MAX(words, 1) * 8;
#endif
	if (f.size > 128) return NULL;
	return readable(from, buffer, MAX(f.size, 1)) ? buffer : NULL;
}
static const void *answer(Regs *r, const char *type, uint8_t *buffer) {
	Form f = form(type);
#if __arm64__
	if ((f.all == 'd' || f.all == 'f') && f.parts <= 4) { size_t w = f.all == 'd' ? 8 : 4; for (int i = 0; i < f.parts; i++) memcpy(buffer + i * w, &r->q[2 * i], w); return buffer; }
	if (f.size <= 16) { memcpy(buffer, r->x, 16); return buffer; }
	return readable((void *)r->x8, buffer, MIN(f.size, 128)) ? buffer : NULL;
#else
	if (f.size > 16) return readable((void *)r->x[6], buffer, MIN(f.size, 128)) ? buffer : NULL;
	if (f.all == 'd' || f.all == 'f') { memcpy(buffer, &r->q[0], 8); memcpy(buffer + 8, &r->q[2], 8); return buffer; }
	memcpy(buffer, &r->x[6], 8); memcpy(buffer + 8, &r->x[2], 8); return buffer;
#endif
}

static const char *put_value(Text *t, const char *type, const void *at, int deep) {
	const char *s = bare(type);
	if (!at) { put(t, "?"); return after(s); }
	switch (*s) {
		case 'c': put(t, "%d", *(signed char *)at); break;
		case 'C': put(t, "%u", *(unsigned char *)at); break;
		case 'B': put(t, "%d", *(unsigned char *)at != 0); break;
		case 's': put(t, "%d", *(short *)at); break;
		case 'S': put(t, "%u", *(unsigned short *)at); break;
		case 'i': case 'l': put(t, "%d", *(int *)at); break;
		case 'I': case 'L': put(t, "%u", *(unsigned *)at); break;
		case 'q': put(t, "%lld", *(long long *)at); break;
		case 'Q': put(t, "%llu", *(unsigned long long *)at); break;
		case 'f': put(t, "%.6g", *(float *)at); break;
		case 'd': put(t, "%.9g", *(double *)at); break;
		case 'v': put(t, "void"); break;
		case ':': { SEL q = *(SEL *)at; put(t, "@%s", q ? sel_getName(q) : "nil"); break; }
		case '#': case '@':
			if (s[1] == '?') put(t, *(id *)at ? "block" : "nil"); else put_object(t, *(id *)at, deep);
			break;
		case '*': { char b[61]; const char *p = *(char **)at; if (!p) { put(t, "nil"); break; } put(t, "c\""); for (int i = 0; i < 60 && readable(p + i, b, 1) && *b; i++) put(t, *b >= 32 && *b < 127 && *b != '"' ? "%c" : "?", *b); put(t, "\""); break; }
		case '^':
			if (!*(void **)at) put(t, "nil");
			else if (!strncmp(s, "^{__CF", 6) || (!strncmp(s, "^{CG", 4) && !strstr(s, "Point") && !strstr(s, "Rect") && !strstr(s, "Size") && !strstr(s, "Affine"))) put_object(t, *(id *)at, deep);
			else put(t, "ptr");
			break;
		case '{': {
			const char *m = inside_of(s); size_t o = 0; put(t, "{");
			while (*m && *m != '}') {
				if (*m == '"') { m++; while (*m && *m != '"') m++; if (*m) m++; continue; }
				Form g = form(m); o = (o + g.align - 1) / g.align * g.align; if (o + g.size > 128) break;
				if (o) put(t, ","); put_value(t, m, (char *)at + o, deep + 1); o += g.size; m = after(m);
			}
			put(t, "}"); break;
		}
		default: put(t, "?");
	}
	return after(s);
}

static CFHashCode hash_text(const void *p) { CFHashCode h = 5381; for (const char *s = p; *s; s++) h = h * 33 + *s; return h; }
static Boolean same_text(const void *a, const void *b) { return !strcmp(a, b); }

#include "teach.h"

// ---- the doors ----
static void all_methods(void);
static const char *thread_name(char *b) {
	if (pthread_main_np()) return "M";
	intptr_t n = (intptr_t)pthread_getspecific(number);
	if (!n) { n = ++threads; pthread_setspecific(number, (void *)n); }
	snprintf(b, 16, "T%ld", (long)n); return b;
}
static void values(Text *t, Regs *r, const char *types, int skip, int first) {
	Cursor c = { r, first, 0, 0 }; const char *s = next_type(types); uint8_t b[160];
	for (int i = 0; *s && i < 14; i++, s = next_type(s)) {
		const void *v = take(&c, s, b);
		if (i < skip) continue;
		const char *k = bare(s);
		if (k[0] == '^' && *bare(k + 1) == '@' && v && *(void **)v && r->out_count < 4) { void *at = *(void **)v; r->outs[r->out_count] = at; id was = nil; readable(at, &was, 8); r->before[r->out_count++] = was; put(t, "\tout"); continue; }
		put(t, "\t"); put_value(t, s, v, 0);
	}
}

void *seam_enter(Regs *r) {
	Door *door = r->entry; void *to = NULL; int saved = errno;
	switch (r->kind) {
		case 0: to = door->to; break;
		case 1: to = seam_real_msgSend; break;
		case 2: to = seam_real_msgSendSuper2; break;
		case 3: to = seam_real_msgSend_stret; break;
		case 4: to = seam_real_msgSendSuper2_stret; break;
	}
	r->straight = 1; r->spare = 0; r->seq = 0; r->x8 = r->x[8]; r->out_count = 0; r->words = 64;
	if (out < 0 || pthread_getspecific(inside)) return to;
	pthread_setspecific(inside, (void *)1);
	char line[6000], who[16]; Text t = { line, line + sizeof line }; int image = image_of(r->place);
	if (r->kind == 0) {
		if (door->what == 1) {  // a method of the app: only what the system calls
			if (image >= 0) goto done;
			behind(&door->count);
			if (door->count++ >= seam_most) goto done;
			r->types = door->types; r->seq = ++sequence; r->straight = 0;
			BOOL hidden = NO;
#if __x86_64__
			Form f = form(r->types); hidden = f.size > 16;
#endif
			id me = (id)r->x[hidden]; put(&t, "c\t%llu\t%s\t-", r->seq, thread_name(who)); if (*door->name == '-') put_which(&t, me); put(&t, "\t%s", door->name);
			values(&t, r, r->types, 2, hidden); send(&t, line);
		} else {
			if (image < 0) goto done;
			if (door->what == 2 && !strcmp(door->name, "NSApplicationMain")) all_methods();
			Place *p = &seam_places[r->place >> (STUB == 8 ? 2 : 0) & (PLACES - 1)]; uint64_t none = 0;  // each place where it is called may speak; a function that is called without end falls silent as a whole
			if (p->place != r->place && !atomic_compare_exchange_strong(&p->place, &none, r->place) && none != r->place) goto done;
			if (behind(&p->count)) p->skipped = 0;
			if (p->count++ >= seam_most) { if (!(++p->skipped & 255)) door->count++; goto done; }
			r->types = door->types; r->seq = ++sequence; r->straight = 0;
			put(&t, "%c\t%llu\t%s\t%d+%llx\t%s", door->what == 2 ? 'f' : 'w', r->seq, thread_name(who), image, r->place - images[image].base, door->name);
			char *question = t.p;
			if (r->types) {
				BOOL hidden = NO;
#if __x86_64__
				Form f = form(r->types); hidden = f.size > 16;
#endif
				values(&t, r, r->types, 0, hidden);
			}
			char *end = t.p; send(&t, line);
			if (lessons && door->what == 2) {
				char place[600]; snprintf(place, sizeof place, "%s+%llx %s", *images[image].name ? images[image].name : "main", r->place - images[image].base, door->name); *end = 0;
				if (teach(r, to, place, question, strstr(door->name, "GetLength") || strstr(door->name, "GetCount") || strstr(door->name, "Index"), Nil, NO, door->name)) p->count = seam_most - each;
				r->straight = 2;
			}
		}
		goto done;
	}
	Place *p = &seam_places[r->place >> (STUB == 8 ? 2 : 0) & (PLACES - 1)]; uint64_t none = 0;
	if (p->place != r->place && !atomic_compare_exchange_strong(&p->place, &none, r->place) && none != r->place) goto done;
	if (behind(&p->count)) p->skipped = 0;
	if (image < 0) { p->count = seam_most; goto done; }
	BOOL hidden = r->kind > 2, super = r->kind == 2 || r->kind == 4; id me; Class c; SEL s = (SEL)r->x[1 + hidden];
	if (super) { struct objc_super *u = (void *)r->x[hidden]; me = u->receiver; c = class_getSuperclass(u->super_class); } else { me = (id)r->x[hidden]; c = me ? object_getClass(me) : nil; }
	if (!me) {
		if (p->count++ < seam_most) { put(&t, "m\t%llu\t%s\t%d+%llx\tnil\t%s", ++sequence, thread_name(who), image, r->place - images[image].base, sel_getName(s)); send(&t, line); }
		goto done;
	}
	Method m = class_getInstanceMethod(c, s); IMP imp = m ? method_getImplementation(m) : NULL;
	if (imp && (image_of((uintptr_t)imp) >= 0 || ((char *)imp >= seam_stubs && (char *)imp < seam_stubs + STUBS * STUB))) {  // the app talks to itself
		if (++p->skipped > 300) p->count = seam_most;
		goto done;
	}
	if (p->count++ >= seam_most) goto done;
	r->types = m ? method_getTypeEncoding(m) : NULL; r->seq = ++sequence; r->straight = 0;
#if __x86_64__
	{  // a list that ends with nil may be longer than what is handed on otherwise: DeSmuME gives a dictionary some hundred values, and died of our sixty-four (26 December 2026)
		static SEL lists[7]; if (!lists[0]) { lists[1] = @selector(dictionaryWithObjectsAndKeys:); lists[2] = @selector(initWithObjects:); lists[3] = @selector(arrayWithObjects:); lists[4] = @selector(setWithObjects:); lists[5] = @selector(orderedSetWithObjects:); lists[6] = @selector(initWithObjectsAndKeys:); lists[0] = lists[6]; }
		for (int k = 0; k < 7; k++) if (s == lists[k]) { const uint64_t *w = (const uint64_t *)r->stack; uint64_t n = 0; if (r->x[2] && r->x[3] && r->x[4] && r->x[5]) while (n < 4096 && w[n]) n++; if (n + 2 > r->words) r->words = (n + 3) & ~1ull; break; }
	}
#endif
	family(class_isMetaClass(c) ? (Class)me : c);
	put(&t, "m\t%llu\t%s\t%d+%llx\t%s%s%s", r->seq, thread_name(who), image, r->place - images[image].base, super ? "super " : "", class_isMetaClass(c) ? "+" : "", class_getName(class_isMetaClass(c) && !super ? (Class)me : c));
	if (!class_isMetaClass(c)) put_which(&t, me);
	put(&t, "\t%s", sel_getName(s));
	if (!strncmp(sel_getName(s), "alloc", 5)) r->spare = 1;  // what comes back has only a class yet
	char *question = t.p; BOOL of_a_value = !class_isMetaClass(c) && !super && family(c) > OTHER;
	if (of_a_value && !strncmp(sel_getName(s), "init", 4)) of_a_value = NO;  // it isn't one yet
	if (of_a_value) { put(&t, "\tself "); put_object(&t, me, 1); }  // asked of a value: which one belongs to the question
	if (r->types) values(&t, r, r->types, 2, hidden); else put(&t, "\tno such method");
	char *end = t.p; send(&t, line);
	if (lessons) {
		char place[600]; snprintf(place, sizeof place, "%s+%llx %s", *images[image].name ? images[image].name : "main", r->place - images[image].base, sel_getName(s)); *end = 0;
		if (teach(r, to, place, question, of_a_value, of_a_value ? Nil : class_isMetaClass(c) ? (Class)me : c, class_isMetaClass(c), sel_getName(s))) p->count = seam_most - each;
		r->straight = 2;
	}
done:
	pthread_setspecific(inside, NULL); errno = saved;
	return to;
}

void seam_exit(Regs *r) {
	if (!r->seq) return;
	int saved = errno; pthread_setspecific(inside, (void *)1);
	char line[4000]; Text t = { line, line + sizeof line }; uint8_t b[160];
	put(&t, "=\t%llu\t", r->seq);
	if (r->types) { const char *s = bare(r->types); if (r->spare && *s == '@') { id made = *(id *)answer(r, s, b); if (made) { put(&t, "a new %s", object_getClassName(made)); put_which(&t, made); } else put(&t, "nil"); } else put_value(&t, s, *s == 'v' ? b : answer(r, s, b), 0); }
	for (int i = 0; i < r->out_count; i++) { id o = nil; put(&t, "\t"); if (!readable(r->outs[i], &o, 8)) put(&t, "?"); else if ((void *)o == r->before[i]) put(&t, o ? "untouched" : "nil"); else put_object(&t, o, 0); }
	send(&t, line); pthread_setspecific(inside, NULL); errno = saved;
}

// ---- putting the doors in ----
static CFMutableDictionaryRef functions;  // name -> type code
static CFMutableDictionaryRef done;       // function name -> its door
static BOOL whole(const char *name) { return name[0] == '_' && name[1] == '$' && name[2] == 's' && name[3] != 's'; }  // Swift, but not its standard library

static void *door_for(const char *symbol) {
	const void *there;
	if (CFDictionaryGetValueIfPresent(done, symbol, &there)) return (void *)there;
	void *result = NULL, *real = dlsym(RTLD_DEFAULT, symbol + 1); const char *types = CFDictionaryGetValue(functions, symbol + 1);
	if (real && image_of((uintptr_t)real) < 0 && doors < STUBS && (types || (getenv("SEAM_SWIFT") && whole(symbol)))) {
		vm_address_t a = (vm_address_t)real; vm_size_t size; vm_region_basic_info_data_64_t info; mach_msg_type_number_t n = VM_REGION_BASIC_INFO_COUNT_64; mach_port_t object = 0;
		if (vm_region_64(mach_task_self(), &a, &size, VM_REGION_BASIC_INFO_64, (vm_region_info_t)&info, &n, &object) == KERN_SUCCESS && info.protection & VM_PROT_EXECUTE) {
			Door *d = &seam_doors[doors]; d->to = real; d->what = types ? 2 : 3; d->name = strdup(symbol + 1); d->types = types; result = seam_stubs + STUB * doors++;
		}
	}
	CFDictionarySetValue(done, strdup(symbol), result); return result;
}

static void pointers(const struct mach_header_64 *h, intptr_t slide) {
	const struct load_command *c = (void *)(h + 1); const struct segment_command_64 *link = NULL; const struct symtab_command *st = NULL; const struct dysymtab_command *dt = NULL;
	for (uint32_t i = 0; i < h->ncmds; i++, c = (void *)((char *)c + c->cmdsize)) {
		if (c->cmd == LC_SEGMENT_64 && !strcmp(((struct segment_command_64 *)c)->segname, SEG_LINKEDIT)) link = (void *)c;
		else if (c->cmd == LC_SYMTAB) st = (void *)c; else if (c->cmd == LC_DYSYMTAB) dt = (void *)c;
	}
	if (!link || !st || !dt || !dt->nindirectsyms) return;
	uintptr_t base = slide + link->vmaddr - link->fileoff; const struct nlist_64 *symbols = (void *)(base + st->symoff); const char *names = (void *)(base + st->stroff); const uint32_t *indirect = (void *)(base + dt->indirectsymoff);
	c = (void *)(h + 1);
	for (uint32_t i = 0; i < h->ncmds; i++, c = (void *)((char *)c + c->cmdsize)) {
		if (c->cmd != LC_SEGMENT_64) continue;
		const struct segment_command_64 *g = (void *)c; const struct section_64 *s = (void *)(g + 1); BOOL open = NO;
		for (uint32_t k = 0; k < g->nsects; k++, s++) {
			int kind = s->flags & SECTION_TYPE;
			if (kind != S_NON_LAZY_SYMBOL_POINTERS && kind != S_LAZY_SYMBOL_POINTERS) continue;
			void **at = (void *)(slide + s->addr);
			for (uint64_t n = 0; n < s->size / 8; n++) {
				uint32_t which = indirect[s->reserved1 + n];
				if (which & (INDIRECT_SYMBOL_ABS | INDIRECT_SYMBOL_LOCAL) || which >= st->nsyms) continue;
				const char *name = names + symbols[which].n_un.n_strx; void *new = NULL;
				if (!strcmp(name, "_objc_msgSend")) new = seam_msgSend; else if (!strcmp(name, "_objc_msgSendSuper2")) new = seam_msgSendSuper2;
#if __x86_64__
				else if (!strcmp(name, "_objc_msgSend_stret")) new = seam_msgSend_stret; else if (!strcmp(name, "_objc_msgSendSuper2_stret")) new = seam_msgSendSuper2_stret;
#endif
				else new = door_for(name);
				if (!new) continue;
				if (!open) { open = YES; vm_protect(mach_task_self(), slide + g->vmaddr, g->vmsize, FALSE, VM_PROT_READ | VM_PROT_WRITE | VM_PROT_COPY); }
				at[n] = new;
			}
		}
	}
}

__attribute__((visibility("default"))) void seam_part(const char *name) {
	if (out < 0) return;
	pthread_setspecific(inside, (void *)1);
	char line[1200], b[900]; Text t = { line, line + sizeof line }; int n = 0;
	for (const char *s = name; *s && n < 899; s++) b[n++] = *s == '\t' || *s == '\n' ? ' ' : *s;
	b[n] = 0; part_begins(b); seam_most += each; put(&t, "P\t%llu\t%s", ++sequence, b); send(&t, line);
	pthread_setspecific(inside, NULL);
}

static BOOL leave(const char *s) {
	static const char *const no[] = { ".cxx_destruct", ".cxx_construct", "dealloc", "retain", "release", "autorelease", "retainCount", "load", "initialize", "hash", "isEqual:", "class", "superclass", "self", "respondsToSelector:", "conformsToProtocol:", "isKindOfClass:",
		"methodSignatureForSelector:", "forwardInvocation:", "forwardingTargetForSelector:", "allowsWeakReference", "retainWeakReference", "_tryRetain", "_isDeallocating", "zone", "isProxy", "resolveInstanceMethod:", "resolveClassMethod:", NULL };
	for (int i = 0; no[i]; i++) if (!strcmp(s, no[i])) return YES;
	return NO;
}
static void methods(const char *path) {
	unsigned n = 0; const char **names = objc_copyClassNamesForImage(path, &n);
	for (unsigned i = 0; i < n; i++) {
		Class c = objc_getClass(names[i]); if (!c) continue;
		for (int meta = 0; meta < 2; meta++) {
			unsigned k = 0; Method *all = class_copyMethodList(meta ? object_getClass(c) : c, &k);
			for (unsigned j = 0; j < k && doors < STUBS; j++) {
				const char *s = sel_getName(method_getName(all[j])); IMP imp = method_getImplementation(all[j]);
				if (leave(s) || !method_getTypeEncoding(all[j]) || image_of((uintptr_t)imp) < 0) continue;
				Door *d = &seam_doors[doors]; char *name = NULL; asprintf(&name, "%c%s\t%s", meta ? '+' : '-', names[i], s);
				d->to = (void *)imp; d->what = 1; d->name = name; d->types = method_getTypeEncoding(all[j]);
				method_setImplementation(all[j], (IMP)(seam_stubs + STUB * doors++));
			}
			free(all);
		}
	}
	free(names);
}

// The app's own methods get their doors once all of it is loaded and its +load methods have run: a class whose methods are asked for earlier than that is made ready before its categories are there.
static BOOL loaded; static int methods_done;
static void all_methods(void) {
	loaded = YES;
	while (methods_done < image_count) { char path[PATH_MAX]; snprintf(path, sizeof path, "%s%s", bundle, images[methods_done++].name); methods(path); }
}

static void added(const struct mach_header *header, intptr_t slide) {
	if (out < 0) return;
	const struct mach_header_64 *h = (void *)header; Dl_info d;
	if (!dladdr(header, &d) || !d.dli_fname) return;
	char real[PATH_MAX]; if (!realpath(d.dli_fname, real)) strlcpy(real, d.dli_fname, sizeof real);
	if (strncmp(real, bundle, strlen(bundle))) return;
	for (int i = 0; i < image_count; i++) if (images[i].base == (uintptr_t)h) return;
	if (image_count == 256) return;
	pthread_setspecific(inside, (void *)1);
	Image *m = &images[image_count]; m->base = m->low = (uintptr_t)h; const struct load_command *c = (void *)(h + 1);
	for (uint32_t i = 0; i < h->ncmds; i++, c = (void *)((char *)c + c->cmdsize)) if (c->cmd == LC_SEGMENT_64) {
		const struct segment_command_64 *g = (void *)c; if (strcmp(g->segname, SEG_PAGEZERO) && strcmp(g->segname, SEG_LINKEDIT)) m->high = MAX(m->high, slide + g->vmaddr + g->vmsize);
	}
	strlcpy(m->name, real + strlen(bundle), sizeof m->name);
	char line[400]; Text t = { line, line + sizeof line }; put(&t, "I\t%d\t%s", image_count, m->name); send(&t, line);
	image_count++;
	pointers(h, slide); (void)d;
	if (loaded) dispatch_async(dispatch_get_main_queue(), ^{ pthread_setspecific(inside, (void *)1); all_methods(); pthread_setspecific(inside, NULL); });
	pthread_setspecific(inside, NULL);
}

#include "../mac-suite/suite/leave.h"
__attribute__((constructor)) static void begin(int count, char **arguments, char **environment) {
	const char *file = getenv("SEAM"); if (!file) return;
	leaveNoGap(environment, (const char *const[]){"DYLD_INSERT_LIBRARIES", NULL});  // the programs that this one starts are not meant
	char path[PATH_MAX], real[PATH_MAX]; uint32_t n = sizeof path;
	if (_NSGetExecutablePath(path, &n) || !realpath(path, real)) return;
	strlcpy(bundle, real, sizeof bundle); char *inner = strstr(bundle, ".app/"); if (inner) inner[5] = 0;
	out = open(file, O_WRONLY | O_CREAT | O_APPEND | O_CLOEXEC, 0666); if (out < 0) { fprintf(stderr, "seam: %s: %s\n", file, strerror(errno)); return; }
#if __x86_64__
	static const char again[] = "R\tintel\n";
#else
	static const char again[] = "R\tarm\n";
#endif
	if (write(out, again, sizeof(again) - 1) != sizeof(again) - 1) return;  // the app may be started again and go on in the same file
	pthread_key_create(&inside, NULL); pthread_key_create(&number, NULL);
	const char *most = getenv("SEAM_MOST"); if (most) seam_most = each = atoi(most);
	seam_doors = calloc(STUBS, sizeof(Door)); known = calloc(KNOWN, sizeof(Known));
	vm_address_t a = 0; vm_allocate(mach_task_self(), &a, PLACES * sizeof(Place), VM_FLAGS_ANYWHERE); seam_places = (Place *)a;
	void *(*sym)(void *, const char *) = dlsym;
	seam_real_msgSend = sym(RTLD_DEFAULT, "objc_msgSend"); seam_real_msgSendSuper2 = sym(RTLD_DEFAULT, "objc_msgSendSuper2");
	seam_real_msgSend_stret = sym(RTLD_DEFAULT, "objc_msgSend_stret"); seam_real_msgSendSuper2_stret = sym(RTLD_DEFAULT, "objc_msgSendSuper2_stret");
	CFDictionaryKeyCallBacks keys = { 0, NULL, NULL, NULL, same_text, hash_text };
	functions = CFDictionaryCreateMutable(NULL, 0, &keys, NULL); done = CFDictionaryCreateMutable(NULL, 0, &keys, NULL);
	const char *teacher = getenv("SEAM_TEACH"), *force_it = getenv("SEAM_FORCE"); if (teacher) { which = NO; learn_lessons(teacher); }
	if (force_it && *force_it == '0') forcing = NO;
	const char *list = getenv("SEAM_FUNCTIONS"); FILE *f = list ? fopen(list, "r") : NULL; char *row = NULL; size_t room = 0;
	while (f && getline(&row, &room, f) > 0) { row[strcspn(row, "\n")] = 0; char *tab = strchr(row, '\t'); if (!tab) continue; *tab = 0; CFDictionarySetValue(functions, strdup(row), strdup(tab + 1)); }
	if (f) fclose(f);
	free(row);
	_dyld_register_func_for_add_image(added);
	// for apps whose main function begins in another way
	CFRunLoopObserverRef o = CFRunLoopObserverCreateWithHandler(NULL, kCFRunLoopEntry, false, 0, ^(CFRunLoopObserverRef x, CFRunLoopActivity a) { pthread_setspecific(inside, (void *)1); all_methods(); pthread_setspecific(inside, NULL); });
	CFRunLoopAddObserver(CFRunLoopGetMain(), o, kCFRunLoopCommonModes); CFRelease(o);
}
