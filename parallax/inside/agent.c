// agent: runs inside a macOS machine that Parallax made, and does what the computer around it asks for.
//
// There is no network in such a machine and no remote login: the questions come over vsock, the direct line between a virtual
// machine and its host. Started by launchd, once as root and once as the signed-in user (see prepare.sh).
//
//   agent vsock PORT      in the machine
//   agent unix PATH       a socket file instead: how the tests run this very program on Linux
//
// One connection is one script. It begins with a line of three numbers, then come the script and its standard input:
//   SECONDS SCRIPT-BYTES INPUT-BYTES \n SCRIPT INPUT
// Both lengths are said at the start, so nothing depends on how a half-closed connection looks at the other end. The answer
// comes in pieces, while the script runs: one letter, four bytes of length (the high one first), and that many bytes.
//   o  standard output      e  standard error      x  the end: "exit 0", "signal 11" or "timeout"
// A connection that breaks before the x says nothing about the script, and the other side has to treat it so.
#include <errno.h>
#include <poll.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <sys/time.h>
#include <sys/un.h>
#include <sys/wait.h>
#include <unistd.h>
#ifdef __APPLE__
#include <sys/vsock.h>
#else
#include <linux/vm_sockets.h>
#endif

enum { MOST_SCRIPT = 4 << 20, PIECE = 1 << 16 };

static double now(void) {
    struct timeval t;
    gettimeofday(&t, NULL);
    return t.tv_sec + t.tv_usec / 1e6;
}

static int give(int to, const void *from, size_t size) {
    const char *at = from;
    while (size > 0) {
        ssize_t n = write(to, at, size);
        if (n < 0 && errno == EINTR) continue;
        if (n <= 0) return -1;
        at += n;
        size -= n;
    }
    return 0;
}

static int take(int from, char *to, size_t size) {
    while (size > 0) {
        ssize_t n = read(from, to, size);
        if (n < 0 && errno == EINTR) continue;
        if (n <= 0) return -1;
        to += n;
        size -= n;
    }
    return 0;
}

static int say(int line, char kind, const void *what, size_t size) {
    unsigned char head[5] = {kind, size >> 24, size >> 16, size >> 8, size};
    return give(line, head, sizeof head) || give(line, what, size);
}

static void serve(int line) {
    char head[96], *piece = malloc(PIECE);
    size_t n = 0;
    while (n < sizeof head - 1 && take(line, head + n, 1) == 0 && head[n] != '\n') n++;
    head[n] = 0;
    double seconds;
    long long size, input;
    if (!piece || sscanf(head, "%lf %lld %lld", &seconds, &size, &input) != 3 || size <= 0 || size > MOST_SCRIPT || input < 0) return;
    char *script = calloc(1, size + 1);
    if (!script || take(line, script, size)) return;

    int in[2], out[2], err[2];
    if (pipe(in) || pipe(out) || pipe(err)) return;
    pid_t child = fork();
    if (child < 0) return;
    if (child == 0) {
        setpgid(0, 0);  // so that whatever it starts can be ended with it
        dup2(in[0], 0);
        dup2(out[1], 1);
        dup2(err[1], 2);
        for (int f = 3; f < 256; f++) close(f);
        signal(SIGPIPE, SIG_DFL);
        execl("/bin/sh", "sh", "-c", script, (char *)NULL);
        _exit(127);
    }
    setpgid(child, child);
    close(in[0]);
    close(out[1]);
    close(err[1]);

    // A script that doesn't read its input must not keep us from its output, so a process of its own carries the input in
    pid_t carrier = fork();
    if (carrier == 0) {
        close(out[0]);
        close(err[0]);
        while (input > 0) {
            size_t some = input < PIECE ? input : PIECE;
            if (take(line, piece, some)) _exit(1);
            give(in[1], piece, some);  // also when nobody reads any more: the rest has to leave the line
            input -= some;
        }
        _exit(0);
    }
    close(in[1]);

    struct pollfd from[2] = {{out[0], POLLIN, 0}, {err[0], POLLIN, 0}};
    double end = now() + seconds;
    int late = 0, broken = 0;
    while (from[0].fd >= 0 || from[1].fd >= 0) {
        double left = end - now();
        if (left <= 0) { late = 1; break; }
        int some = poll(from, 2, left > 1000 ? 1000000 : (int)(left * 1000) + 1);
        if (some < 0 && errno != EINTR) break;
        if (some <= 0) continue;
        for (int i = 0; i < 2; i++) {
            if (from[i].fd < 0 || !from[i].revents) continue;
            ssize_t got = read(from[i].fd, piece, PIECE);
            if (got < 0 && errno == EINTR) continue;
            if (got <= 0) from[i].fd = -1;
            else if (say(line, "oe"[i], piece, got)) { broken = 1; break; }
        }
        if (broken) break;
    }
    // It has closed its output. It may still be there.
    int status = 0;
    pid_t ended = 0;
    while (!late && !broken && (ended = waitpid(child, &status, WNOHANG)) == 0) {
        if (now() >= end) late = 1;
        usleep(2000);
    }
    killpg(child, SIGKILL);  // what it left behind, too
    if (ended != child) waitpid(child, &status, 0);
    if (carrier > 0) {
        kill(carrier, SIGKILL);
        waitpid(carrier, NULL, 0);
    }
    if (broken) return;
    char word[32];
    int size_of_word = late ? snprintf(word, sizeof word, "timeout")
        : WIFSIGNALED(status) ? snprintf(word, sizeof word, "signal %d", WTERMSIG(status)) : snprintf(word, sizeof word, "exit %d", WEXITSTATUS(status));
    say(line, 'x', word, size_of_word);
}

int main(int argc, char **argv) {
    if (argc != 3) return fprintf(stderr, "agent vsock PORT | agent unix PATH\n"), 2;
    int door;
    if (!strcmp(argv[1], "vsock")) {
        struct sockaddr_vm at;
        memset(&at, 0, sizeof at);
#ifdef __APPLE__
        at.svm_len = sizeof at;
#endif
        at.svm_family = AF_VSOCK;
        at.svm_port = (unsigned)atoi(argv[2]);
        at.svm_cid = VMADDR_CID_ANY;
        door = socket(AF_VSOCK, SOCK_STREAM, 0);
        if (door < 0 || bind(door, (struct sockaddr *)&at, sizeof at)) return perror("agent"), 1;
    } else {
        struct sockaddr_un at;
        memset(&at, 0, sizeof at);
        at.sun_family = AF_UNIX;
        if (strlen(argv[2]) >= sizeof at.sun_path) return fprintf(stderr, "agent: the path is too long\n"), 1;
        strcpy(at.sun_path, argv[2]);
        unlink(argv[2]);
        door = socket(AF_UNIX, SOCK_STREAM, 0);
        if (door < 0 || bind(door, (struct sockaddr *)&at, sizeof at)) return perror("agent"), 1;
    }
    if (listen(door, 64)) return perror("agent"), 1;
    signal(SIGPIPE, SIG_IGN);
    for (;;) {
        int line = accept(door, NULL, NULL);
        while (waitpid(-1, NULL, WNOHANG) > 0) {}
        if (line < 0) continue;
        pid_t one = fork();
        if (one == 0) {
            close(door);
            serve(line);
            shutdown(line, SHUT_RDWR);
            _exit(0);
        }
        close(line);
    }
}
