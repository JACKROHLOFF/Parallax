/*
 * What a native run needs besides GNUstep's Foundation: blocks that are objects, associated objects, weak references and
 * a small libdispatch whose main queue runs in the main run loop. main() is here; the test's own is called run_test().
 */
#import "shim/prefix.h"
#include <dlfcn.h>
#include <pthread.h>
#include <semaphore.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

extern void *_NSConcreteStackBlock[], *_NSConcreteGlobalBlock[], *_NSConcreteMallocBlock[];

@interface NativeBlock : NSObject
@end
@implementation NativeBlock
- (id)copy { return (id)_Block_copy((void*)self); }
- (id)copyWithZone:(NSZone*)zone { return (id)_Block_copy((void*)self); }
- (id)retain { return (id)_Block_copy((void*)self); }
- (oneway void)release { _Block_release((void*)self); }
- (NSUInteger)retainCount { return 1; }
@end

/* ---- associated objects and weak references: one table, emptied when the object goes */
static pthread_mutex_t lock;
struct note { struct note* next; id object; const void* key; id value; id* weak; };
static struct note* notes[4096];
static struct note** place(id object) { return &notes[((uintptr_t)object >> 4) % 4096]; }

static IMP plain_dealloc;
static void watched_dealloc(id self, SEL _cmd)
{
	struct note **at, *gone = NULL, *n;
	pthread_mutex_lock(&lock);
	for (at = place(self); *at != NULL;)
	{
		n = *at;
		if (n->object != self) { at = &n->next; continue; }
		*at = n->next;
		if (n->weak != NULL) *n->weak = nil;
		n->next = gone;
		gone = n;
	}
	pthread_mutex_unlock(&lock);
	while ((n = gone) != NULL) { gone = n->next; if (n->weak == NULL) [n->value release]; free(n); }
	((void (*)(id, SEL))plain_dealloc)(self, _cmd);
}

void objc_setAssociatedObject(id object, const void* key, id value, objc_AssociationPolicy policy)
{
	struct note **at, *n;
	id old = nil;
	if (object == nil) return;
	value = (policy & 0xff) == 3 ? [value copy] : (policy & 0xff) == 1 ? [value retain] : value;
	pthread_mutex_lock(&lock);
	for (at = place(object); (n = *at) != NULL && !(n->object == object && n->weak == NULL && n->key == key); at = &n->next) {}
	if (n == NULL && value != nil) { n = calloc(1, sizeof *n); n->object = object; n->key = key; n->next = *place(object); *place(object) = n; n->value = value; }
	else if (n != NULL) { old = n->value; n->value = value; if (value == nil) { *at = n->next; free(n); } }
	pthread_mutex_unlock(&lock);
	[old release];
}
id objc_getAssociatedObject(id object, const void* key)
{
	struct note* n;
	id value = nil;
	pthread_mutex_lock(&lock);
	for (n = *place(object); n != NULL; n = n->next) if (n->object == object && n->weak == NULL && n->key == key) value = [[n->value retain] autorelease];
	pthread_mutex_unlock(&lock);
	return value;
}
id objc_storeWeak(id* location, id object)
{
	struct note **at, *n;
	pthread_mutex_lock(&lock);
	if (*location != nil)
		for (at = place(*location); (n = *at) != NULL; at = &n->next) if (n->weak == location) { *at = n->next; free(n); break; }
	*location = object;
	if (object != nil) { n = calloc(1, sizeof *n); n->object = object; n->weak = location; n->next = *place(object); *place(object) = n; }
	pthread_mutex_unlock(&lock);
	return object;
}
id objc_loadWeakRetained(id* location)
{
	id object;
	pthread_mutex_lock(&lock);
	object = [*location retain];
	pthread_mutex_unlock(&lock);
	return object;
}
id objc_loadWeak(id* location) { return [objc_loadWeakRetained(location) autorelease]; }

/* ---- libdispatch */
struct native_queue { int kind; /* 0 main, 1 everybody's, 2 one after the other */ pthread_mutex_t lock; pthread_cond_t more; struct job* jobs; };
struct job { struct job* next; dispatch_block_t block; dispatch_queue_t queue; uint64_t after; };
struct native_semaphore { sem_t s; };
static struct native_queue main_queue, everybody = { .kind = 1 };

/* The main queue: jobs in their order, run from the main run loop. GNUstep runs a performSelectorOnMainThread: that the main thread itself makes at once, so that only wakes. */
@interface NativeMain : NSObject
+ (void)wake;
+ (void)drain;
+ (void)later:(NSArray*)blockAndSeconds;
+ (void)late:(dispatch_block_t)block;
@end
static NSArray* all_modes(void) { return [NSArray arrayWithObjects:NSDefaultRunLoopMode, NSRunLoopCommonModes, nil]; }
@implementation NativeMain
+ (void)wake { [self performSelector:@selector(drain) withObject:nil afterDelay:0 inModes:all_modes()]; }
+ (void)drain
{
	struct job *j, *all;
	pthread_mutex_lock(&main_queue.lock);
	all = main_queue.jobs; main_queue.jobs = NULL;
	pthread_mutex_unlock(&main_queue.lock);
	while ((j = all) != NULL) { all = j->next; @autoreleasepool { j->block(); [(id)j->block release]; } free(j); }
}
+ (void)later:(NSArray*)x { [self performSelector:@selector(late:) withObject:[x objectAtIndex:0] afterDelay:[[x objectAtIndex:1] doubleValue] inModes:all_modes()]; }
+ (void)late:(dispatch_block_t)block { block(); }
@end

static uint64_t now(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return t.tv_sec * NSEC_PER_SEC + t.tv_nsec; }
dispatch_queue_t dispatch_get_main_queue(void) { return &main_queue; }
dispatch_queue_t dispatch_get_global_queue(long priority, unsigned long flags) { return &everybody; }
static void* serve(void* context)
{
	dispatch_queue_t q = context;
	for (;;)
	{
		struct job* j;
		pthread_mutex_lock(&q->lock);
		while (q->jobs == NULL) pthread_cond_wait(&q->more, &q->lock);
		j = q->jobs; q->jobs = j->next;
		pthread_mutex_unlock(&q->lock);
		@autoreleasepool { j->block(); [(id)j->block release]; }
		free(j);
	}
	return NULL;
}
static void* single(void* context)
{
	struct job* j = context;
	struct timespec t = { j->after / NSEC_PER_SEC, j->after % NSEC_PER_SEC };
	if (j->after != 0) nanosleep(&t, NULL);
	@autoreleasepool { if (j->queue->kind == 1) j->block(); else dispatch_async(j->queue, j->block); [(id)j->block release]; }
	free(j);
	return NULL;
}
static void thread(void* (*body)(void*), void* context)
{
	pthread_t t;
	pthread_create(&t, NULL, body, context);
	pthread_detach(t);
}
dispatch_queue_t dispatch_queue_create(const char* label, dispatch_queue_attr_t kind)
{
	dispatch_queue_t q = calloc(1, sizeof *q);
	if (kind != NULL) return &everybody;
	q->kind = 2;
	pthread_mutex_init(&q->lock, NULL);
	pthread_cond_init(&q->more, NULL);
	thread(serve, q);
	return q;
}
static void put(dispatch_queue_t queue, dispatch_block_t block, uint64_t wait)
{
	struct job *j, **at;
	if (queue == &main_queue)
	{
		@autoreleasepool {
			if (wait != 0) { [NativeMain performSelectorOnMainThread:@selector(later:) withObject:[NSArray arrayWithObjects:[[(id)block copy] autorelease], [NSNumber numberWithDouble:wait / 1e9], nil] waitUntilDone:NO]; return; }
			j = calloc(1, sizeof *j);
			j->block = (dispatch_block_t)[(id)block copy];
			pthread_mutex_lock(&main_queue.lock);
			for (at = &main_queue.jobs; *at != NULL; at = &(*at)->next) {}
			*at = j;
			pthread_mutex_unlock(&main_queue.lock);
			[NativeMain performSelectorOnMainThread:@selector(wake) withObject:nil waitUntilDone:NO];
		}
		return;
	}
	j = calloc(1, sizeof *j);
	j->block = (dispatch_block_t)[(id)block copy];
	j->queue = queue;
	j->after = wait;
	if (queue->kind == 1 || wait != 0) { thread(single, j); return; }
	pthread_mutex_lock(&queue->lock);
	for (at = &queue->jobs; *at != NULL; at = &(*at)->next) {}
	*at = j;
	pthread_cond_signal(&queue->more);
	pthread_mutex_unlock(&queue->lock);
}
void dispatch_async(dispatch_queue_t queue, dispatch_block_t block) { put(queue, block, 0); }
dispatch_time_t dispatch_time(dispatch_time_t base, int64_t delta) { return base == DISPATCH_TIME_FOREVER ? base : (base ? base : now()) + delta; }
void dispatch_after(dispatch_time_t when, dispatch_queue_t queue, dispatch_block_t block) { uint64_t n = now(); put(queue, block, when > n ? when - n : 1); }
void dispatch_sync(dispatch_queue_t queue, dispatch_block_t block)
{
	sem_t done, *d = &done;
	if (queue->kind == 1) { block(); return; }
	sem_init(&done, 0, 0);
	dispatch_async(queue, ^{ block(); sem_post(d); });
	while (sem_wait(&done) != 0) {}
}
void dispatch_once(dispatch_once_t* once, dispatch_block_t block)
{
	static pthread_mutex_t gate = PTHREAD_RECURSIVE_MUTEX_INITIALIZER_NP;
	pthread_mutex_lock(&gate);
	if (*once == 0) { block(); *once = -1; }
	pthread_mutex_unlock(&gate);
}
dispatch_semaphore_t dispatch_semaphore_create(long value) { dispatch_semaphore_t s = calloc(1, sizeof *s); sem_init(&s->s, 0, value); return s; }
long dispatch_semaphore_signal(dispatch_semaphore_t s) { sem_post(&s->s); return 0; }
long dispatch_semaphore_wait(dispatch_semaphore_t s, dispatch_time_t until)
{
	struct timespec t;
	if (until == DISPATCH_TIME_FOREVER) { while (sem_wait(&s->s) != 0) {} return 0; }
	uint64_t n = now(), left = until > n ? until - n : 0;
	clock_gettime(CLOCK_REALTIME, &t);
	t.tv_sec += left / NSEC_PER_SEC; t.tv_nsec += left % NSEC_PER_SEC;
	if (t.tv_nsec >= (long)NSEC_PER_SEC) { t.tv_sec++; t.tv_nsec -= NSEC_PER_SEC; }
	return sem_timedwait(&s->s, &t);
}
void dispatch_retain(void* object) {}
void dispatch_release(void* object) {}

/* GNUstep keeps NSRunLoopCommonModes as one more mode instead of all the common ones */
static IMP plain_perform;
static void perform_on_main(id self, SEL _cmd, SEL what, id with, BOOL wait, NSArray* modes)
{
	if ([modes containsObject:NSRunLoopCommonModes]) modes = all_modes();
	((void (*)(id, SEL, SEL, id, BOOL, NSArray*))plain_perform)(self, _cmd, what, with, wait, modes);
}

/* ---- */
extern int run_test(int argc, char** argv);
/* A block is "@?" in a method's types, which GNUstep's signatures don't know. These stand in front of the runtime's own: the program's symbols come first. */
#define NEXT(name) static __typeof__(name)* next; if (next == NULL) next = (__typeof__(name)*) dlsym(RTLD_NEXT, #name)
extern const char* objc_skip_typespec(const char* type);
extern int objc_sizeof_type(const char* type);
extern int objc_alignof_type(const char* type);

const char* objc_skip_typespec(const char* type)
{
	NEXT(objc_skip_typespec);
	return type[0] == '@' && type[1] == '?' ? type + 2 : type[0] == '?' ? type + 1 : next(type);
}

int objc_sizeof_type(const char* type)
{
	NEXT(objc_sizeof_type);
	return *type == '?' ? (int) sizeof(void*) : next(type);
}

int objc_alignof_type(const char* type)
{
	NEXT(objc_alignof_type);
	return *type == '?' ? (int) sizeof(void*) : next(type);
}

int main(int argc, char** argv)
{
	pthread_mutexattr_t again;
	pthread_mutexattr_init(&again);
	pthread_mutexattr_settype(&again, PTHREAD_MUTEX_RECURSIVE);
	pthread_mutex_init(&lock, &again);
	[NativeBlock class];
	void* block = (void*)objc_getClass("NativeBlock");
	memcpy(_NSConcreteStackBlock, block, 20 * sizeof(void*));
	memcpy(_NSConcreteGlobalBlock, block, 20 * sizeof(void*));
	memcpy(_NSConcreteMallocBlock, block, 20 * sizeof(void*));
	Method m = class_getInstanceMethod([NSObject class], @selector(dealloc));
	plain_dealloc = method_getImplementation(m);
	method_setImplementation(m, (IMP)watched_dealloc);
	m = class_getInstanceMethod([NSObject class], @selector(performSelectorOnMainThread:withObject:waitUntilDone:modes:));
	plain_perform = method_getImplementation(m);
	method_setImplementation(m, (IMP)perform_on_main);
	setvbuf(stdout, NULL, _IOLBF, 0);
	return run_test(argc, argv);
}

// GNUstep's date components are equal to nothing but themselves
@implementation NSDateComponents (NativeEqual)
- (BOOL)isEqual:(id)object
{
    NSDateComponents *other = object;

    return object == self || ([object isKindOfClass:[NSDateComponents class]] && [self era] == [other era] && [self year] == [other year] && [self month] == [other month] && [self day] == [other day]
                              && [self hour] == [other hour] && [self minute] == [other minute] && [self second] == [other second] && [self weekday] == [other weekday]);
}
- (NSUInteger)hash
{
    return [self year] * 400 + [self month] * 31 + [self day];
}
+ (BOOL)supportsSecureCoding
{
    return YES;
}
@end

// The one of the newer ways of archiving that GNUstep lacks
@implementation NSKeyedUnarchiver (NativeCoding)
- (instancetype)initForReadingFromData:(NSData *)data error:(NSError **)error
{
    return [self initForReadingWithData:data];
}
@end
