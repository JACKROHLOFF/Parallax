/* In Darling a stub class swallows a message that it doesn't know and answers nil. So it does here in a replay (replay.sh); in a test (run.sh) it refuses, so that the test finds it. */
#pragma once
#import <Foundation/Foundation.h>
#include <string.h>
#ifdef SVC_REPLAY
static inline NSMethodSignature *DarlingStubMethodSignature(SEL selector)
{
	char types[64] = "@@:";
	size_t length = 3;

	for (const char *c = sel_getName(selector); *c != 0 && length < 60; c++)
		if (*c == ':')
			types[length++] = '@';
	types[length] = 0;
	return [NSMethodSignature signatureWithObjCTypes:types];
}
static inline void DarlingStubForwardInvocation(id object, NSInvocation *invocation)
{
	id nothing = nil;

	[invocation setReturnValue:&nothing];
}
#else
#define DarlingStubMethodSignature(selector) ((NSMethodSignature *)nil)
#define DarlingStubForwardInvocation(object, invocation) [(object) doesNotRecognizeSelector:[(invocation) selector]]
#endif
