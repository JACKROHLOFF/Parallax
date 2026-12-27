// gpu_queues.c: gpu_queues COUNT SECONDS: create COUNT OpenGL contexts, say how long each took, hold them SECONDS, let go.
// Every context takes one queue of the graphics driver, and the whole computer has a few dozen: hold them only briefly.
#include <EGL/egl.h>
#include <EGL/eglext.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
#include <unistd.h>
static double now(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return t.tv_sec * 1e3 + t.tv_nsec / 1e6; }
int main(int argc, char **argv) {
    int want = argc > 1 ? atoi(argv[1]) : 1, hold = argc > 2 ? atoi(argv[2]) : 0, got = 0; double worst = 0;
    EGLDisplay d = eglGetPlatformDisplay(EGL_PLATFORM_SURFACELESS_MESA, EGL_DEFAULT_DISPLAY, 0); eglInitialize(d, 0, 0); eglBindAPI(EGL_OPENGL_API);
    EGLint a[] = { EGL_RENDERABLE_TYPE, EGL_OPENGL_BIT, EGL_SURFACE_TYPE, EGL_PBUFFER_BIT, EGL_NONE }, n; EGLConfig c; eglChooseConfig(d, a, &c, 1, &n);
    while (got < want) { double b = now(); if (!eglCreateContext(d, c, 0, 0)) break; double e = now() - b; if (e > worst) worst = e; got++; }
    printf("%d of %d contexts, the slowest took %.1f ms\n", got, want, worst); fflush(stdout); sleep(hold); return got != want;
}
