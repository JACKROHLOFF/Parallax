// Two threads take turns with one OpenGL context, the way a video player's drawing thread and main thread do: each
// makes it current when it likes and draws only between CGLLockContext and CGLUnlockContext. A new context every round,
// because it is the first meeting of the two threads that goes wrong: later on Darling knows that they share it.
// cgl-context-two-threads [SECONDS]
#import <Foundation/Foundation.h>
#import <OpenGL/OpenGL.h>
#import <OpenGL/gl.h>
#import <OpenGL/glext.h>
#include <pthread.h>
#include <signal.h>
#include <stdatomic.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

enum { TURNS = 12 };
static CGLPixelFormatObj format;
static CGLContextObj shared;
static atomic_long rounds, turns, incomplete, refused, arrived;
static atomic_bool over;

static void died(int number) {
    char text[120];
    snprintf(text, sizeof text, "signal %d in round %ld, after %ld turns\nWRONG\n", number, rounds, turns);
    write(STDOUT_FILENO, text, strlen(text));
    _exit(1);
}

// All three threads have to come here before any of them goes on.
static void meet(void) {
    long next = arrived++ / 3 * 3 + 3;
    while (arrived < next) sched_yield();
}

static void *take_turns(void *unused) {
    CGLContextObj own = NULL;
    CGLCreateContext(format, NULL, &own);
    for (;;) {
        meet();
        if (over) break;
        for (int turn = 0; turn < TURNS; turn++) {
            while (CGLSetCurrentContext(shared) != kCGLNoError) refused++;
            CGLLockContext(shared);
            GLuint framebuffer = 0;
            glGenFramebuffersEXT(1, &framebuffer);
            glBindFramebufferEXT(GL_FRAMEBUFFER_EXT, framebuffer);
            glBindFramebufferEXT(GL_FRAMEBUFFER_EXT, 0);
            if (glCheckFramebufferStatusEXT(GL_FRAMEBUFFER_EXT) != GL_FRAMEBUFFER_COMPLETE_EXT) incomplete++;
            glDeleteFramebuffersEXT(1, &framebuffer);
            CGLUnlockContext(shared);
            // Another context, or none, takes its place on this thread, without the lock.
            CGLSetCurrentContext(turn % 2 ? own : NULL);
            turns++;
        }
        CGLSetCurrentContext(NULL);
        meet();
    }
    CGLDestroyContext(own);
    return NULL;
}

int main(int argc, char **argv) {
    @autoreleasepool {
        double seconds = argc > 1 ? atof(argv[1]) : 6;
        signal(SIGSEGV, died);
        signal(SIGBUS, died);
        CGLPixelFormatAttribute attributes[] = { kCGLPFAAccelerated, kCGLPFAColorSize, 24, 0 };
        GLint count = 0;
        if (CGLChoosePixelFormat(attributes, &format, &count) != kCGLNoError) {
            printf("no OpenGL\n");
            return 2;
        }
        pthread_t threads[2];
        for (int i = 0; i < 2; i++) pthread_create(&threads[i], NULL, take_turns, NULL);
        CFAbsoluteTime end = CFAbsoluteTimeGetCurrent() + seconds;
        BOOL made = YES;
        while (made && CFAbsoluteTimeGetCurrent() < end) {
            made = CGLCreateContext(format, NULL, &shared) == kCGLNoError;
            if (!made) break;
            rounds++;
            meet();  // they begin
            meet();  // they are done
            CGLDestroyContext(shared);
        }
        over = true;
        meet();
        for (int i = 0; i < 2; i++) pthread_join(threads[i], NULL);
        BOOL good = made && rounds > 50 && !incomplete && !refused;
        printf("%ld rounds, %ld turns, %ld without a framebuffer, %ld refused%s\n%s\n", rounds, turns, incomplete, refused, made ? "" : ", no new context", good ? "GOOD" : "WRONG");
        return !good;
    }
}
