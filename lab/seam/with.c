// with NAME=VALUE... PROGRAM ARGS: env(1) for one purpose: macOS takes DYLD_INSERT_LIBRARIES away when one of its own programs is started, env among them, and this isn't one.
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
int main(int n, char **a) {
	int i = 1;
	for (char *v; i < n && (v = strchr(a[i], '=')); i++) { *v = 0; setenv(a[i], v + 1, 1); }
	if (i == n) return 2;
	execv(a[i], a + i); perror(a[i]); return 127;
}
