/*
 * The blocks runtime of native runs, written from the public block ABI (clang's Block-ABI-Apple document): Ubuntu's libBlocksRuntime doesn't retain what a block holds and has no way to make it.
 */
#import "shim/prefix.h"
#include <stdlib.h>
#include <string.h>

void *_NSConcreteStackBlock[32], *_NSConcreteGlobalBlock[32], *_NSConcreteMallocBlock[32];

enum { DEALLOCATING = 1, COUNT = 0xfffe, NEEDS_FREE = 1 << 24, HAS_HELPERS = 1 << 25, IS_GLOBAL = 1 << 28 };
enum { FIELD_OBJECT = 3, FIELD_BLOCK = 7, FIELD_BYREF = 8, FIELD_WEAK = 16, BYREF_CALLER = 128 };

struct descriptor { unsigned long reserved, size; void (*copy)(void*, const void*); void (*dispose)(const void*); };
struct block { void* isa; int flags; int reserved; void (*invoke)(void*, ...); struct descriptor* descriptor; };
struct byref { void* isa; struct byref* forwarding; int flags; unsigned size; void (*keep)(struct byref*, struct byref*); void (*destroy)(struct byref*); };

void* _Block_copy(const void* original)
{
	struct block *from = (struct block*)original, *to;
	if (from == NULL || (from->flags & IS_GLOBAL)) return from;
	if (from->flags & NEEDS_FREE) { __sync_fetch_and_add(&from->flags, 2); return from; }
	to = malloc(from->descriptor->size);
	memcpy(to, from, from->descriptor->size);
	to->isa = _NSConcreteMallocBlock;
	to->flags = (from->flags & ~(COUNT | DEALLOCATING)) | NEEDS_FREE | 2;
	if (to->flags & HAS_HELPERS) to->descriptor->copy(to, from);
	return to;
}
void _Block_release(const void* block)
{
	struct block* b = (struct block*)block;
	if (b == NULL || !(b->flags & NEEDS_FREE) || (__sync_fetch_and_sub(&b->flags, 2) & COUNT) != 2) return;
	if (b->flags & HAS_HELPERS) b->descriptor->dispose(b);
	free(b);
}
void _Block_object_assign(void* at, const void* object, const int flags)
{
	if ((flags & 0xf) == FIELD_BYREF)
	{
		struct byref *from = (struct byref*)object, *to = from->forwarding;
		if (to->flags & NEEDS_FREE) __sync_fetch_and_add(&to->flags, 2);
		else
		{
			to = malloc(from->size);
			memcpy(to, from, from->size);
			to->flags = (from->flags & ~(COUNT | DEALLOCATING)) | NEEDS_FREE | 4; /* the frame and the block */
			to->forwarding = to; from->forwarding = to;
			if (from->flags & HAS_HELPERS) from->keep(to, from);
		}
		*(void**)at = to;
	}
	else if (flags & (BYREF_CALLER | FIELD_WEAK)) *(const void**)at = object;
	else if ((flags & 0xf) == FIELD_BLOCK) *(void**)at = _Block_copy(object);
	else *(const void**)at = [(id)object retain];
}
void _Block_object_dispose(const void* object, const int flags)
{
	if ((flags & 0xf) == FIELD_BYREF)
	{
		struct byref* b = ((struct byref*)object)->forwarding;
		if (!(b->flags & NEEDS_FREE) || (__sync_fetch_and_sub(&b->flags, 2) & COUNT) != 2) return;
		if (b->flags & HAS_HELPERS) b->destroy(b);
		free(b);
	}
	else if (flags & (BYREF_CALLER | FIELD_WEAK)) return;
	else if ((flags & 0xf) == FIELD_BLOCK) _Block_release(object);
	else [(id)object release];
}
