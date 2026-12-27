// race LOCK SECONDS: two threads take turns with one EGL context. EGL refuses a context that another thread has; is one it doesn't refuse whole?
#include <EGL/egl.h>
#include <EGL/eglext.h>
#include <pthread.h>
#include <stdatomic.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
#include <unistd.h>
typedef void (*Bind)(unsigned, unsigned); typedef void (*Gen)(int, unsigned *); typedef unsigned (*Check)(unsigned);
static EGLDisplay d; static EGLContext c; static EGLSurface s; static Bind bind; static Check check; static int lock; static double seconds; static unsigned fbo; static atomic_long turns, wrong;
static pthread_mutex_t m = PTHREAD_MUTEX_INITIALIZER; static struct timespec t0;
static double now(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return t.tv_sec - t0.tv_sec + (t.tv_nsec - t0.tv_nsec) / 1e9; }
static int make(EGLSurface w, EGLContext x) { if (lock) pthread_mutex_lock(&m); int r = eglMakeCurrent(d, w, w, x); if (lock) pthread_mutex_unlock(&m); return r; }
static void died(int n) { char b[120]; int k = snprintf(b, sizeof b, "CRASH: signal %d after %.2f s and %ld turns\n", n, now(), turns); write(1, b, k); _exit(1); }
static void *work(void *a) { eglBindAPI(EGL_OPENGL_API); while (now() < seconds) { if (!make(s, c)) continue; bind(0x8D40, fbo); bind(0x8D40, 0); if (check(0x8D40) != 0x8CD5) wrong++; turns++; make(EGL_NO_SURFACE, EGL_NO_CONTEXT); } return 0; }
int main(int n, char **v) { lock = atoi(v[1]); seconds = atof(v[2]); signal(SIGSEGV, died); clock_gettime(CLOCK_MONOTONIC, &t0);
	d = eglGetPlatformDisplay(EGL_PLATFORM_SURFACELESS_MESA, EGL_DEFAULT_DISPLAY, 0); eglInitialize(d, 0, 0); eglBindAPI(EGL_OPENGL_API);
	EGLint a[] = {EGL_SURFACE_TYPE, EGL_PBUFFER_BIT, EGL_RENDERABLE_TYPE, EGL_OPENGL_BIT, EGL_NONE}, p[] = {EGL_WIDTH, 1, EGL_HEIGHT, 1, EGL_NONE}, k; EGLConfig f; eglChooseConfig(d, a, &f, 1, &k);
	c = eglCreateContext(d, f, 0, 0); s = eglCreatePbufferSurface(d, f, p); bind = (Bind) eglGetProcAddress("glBindFramebuffer"); check = (Check) eglGetProcAddress("glCheckFramebufferStatus");
	if (!c || !s || !eglMakeCurrent(d, s, s, c)) { puts("no context"); return 2; } ((Gen) eglGetProcAddress("glGenFramebuffers"))(1, &fbo); eglMakeCurrent(d, 0, 0, 0);
	pthread_t t[2]; for (int i = 0; i < 2; i++) pthread_create(t + i, 0, work, 0); for (int i = 0; i < 2; i++) pthread_join(t[i], 0); printf("fine: %ld turns, %ld with a wrong framebuffer\n", turns, wrong); return 0; }
