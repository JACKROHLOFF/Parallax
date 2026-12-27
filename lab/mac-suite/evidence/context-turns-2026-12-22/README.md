# VLC died where two threads first shared an OpenGL context, 22 December 2026

VLC stood still with a black film in about one start in four when other programs held 14 of the graphics chip's work queues. It had crashed: its main thread read address 0x4 in Mesa's `_mesa_bind_framebuffers()`, called by `glBindFramebuffer(GL_FRAMEBUFFER, 0)` in `-[CAOpenGLLayer display]`. VLC's own crash reporter (Breakpad) then crashed too, so the app never ended.

**Cause.** `eglMakeCurrent()` in Mesa 26.3 marks a context as free before it has detached it from its drawable. If another thread takes the context in between, it loses the drawable it was just given. Darling passes contexts between threads that way, because macOS lets several threads use one context and EGL doesn't.

**Without Darling:** `race.c`, two Linux threads that take turns with one context. `race 0 4` crashes after 0.02 to 0.05 s, on the graphics chip and with the software renderer. `race 1 4`, with a lock around the call, makes 1.3 to 1.6 million turns without a fault.

**In Darling:** `contextturns` in `lab/tests` (the same file is `tests/cgl-context-two-threads.m` in the patch `context-turns`).

| | Rounds in 6 s | Crash | Turns that drew nothing | Refused |
|---|---|---|---|---|
| 548b0140 | 2 | yes | | |
| with a lock around `eglMakeCurrent()` | 5169 | no | 1004 of 124056 | 1721 |
| and threads that ask each other for the context | all | no | 0 | 0 |

VLC, 14 queues held, both at the same time: 548b0140 with the new QuartzCore stopped at the 6th start; with this patch 12 of 12 starts played.
