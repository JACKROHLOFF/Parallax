// A library that was loaded into a program takes the variables that brought it out of the environment, so that they don't go on into the programs that this one starts.
// unsetenv closes the gap in the list of variables, but the system's own strings (executable_path=...) begin right behind the NULL that ends the list, and programs in Go look for them there by themselves
// (runtime/os_darwin.go, sysargs). With a second NULL in between they find nothing and end with "cannot find executable path": AGI, xbar and Ollama did, and only when they were watched. So those strings move up too.
#include <crt_externs.h>
#include <stdlib.h>
static void leaveNoGap(char **environment, const char *const *names) {
    char **end = environment, **to = environment;
    while (*end) end++;
    for (; *names; names++) unsetenv(*names);
    if (*_NSGetEnviron() != environment) return;  // libc has made a list of its own, the one on the stack is as it was
    while (*to) to++;
    if (to == end) return;
    do *++to = *++end; while (*end);
}
