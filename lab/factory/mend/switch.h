// For the lab only: repairs that mend.py has written into a source can be switched while a program runs, so that one build serves for any number of experiments.
// MEND_OFF=3,17 (or all): all repairs but these. MEND_ON=3,17: only these. Which number is which: LAB/mend/FRAMEWORK/switches.json
#ifndef MEND_SWITCH
#define MEND_SWITCH
#include <stdlib.h>
#include <string.h>
#define MEND_MOST 4096
__attribute__((unused)) static int mend_on(int n) {
    static unsigned char state[MEND_MOST]; static int ready;
    if (!ready) {
        const char *off = getenv("MEND_OFF"), *on = getenv("MEND_ON"), *list = on ? on : off;
        unsigned char others = on ? 0 : off && !strcmp(off, "all") ? 0 : 1;
        memset(state, others, sizeof state);
        while (list && *list) { char *end; long k = strtol(list, &end, 10); if (end == list) break; if (k >= 0 && k < MEND_MOST) state[k] = !others; list = *end == ',' ? end + 1 : end; }
        ready = 1;
    }
    return n < 0 || n >= MEND_MOST ? 1 : state[n];
}
#endif
