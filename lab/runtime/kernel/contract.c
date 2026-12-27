// contract.c: questions to the kernel boundary whose right answer is certain. The word before each group of checks names who says so:
//   POSIX    IEEE 1003.1         man X(n)  Apple's manual page          sys/... mach/...  Apple's public header
//   XNU f.c  XNU's published source, src/external/xnu/{bsd,osfmk}/... of the Darling tree (the line's reason, not its number)
// What only a Mac can tell is a note, never a check.
//   contract              every group, each in a child of its own: one that crashes or hangs costs its own checks only ("BAD group:NAME")
//   contract NAME...      these groups, in this process (for a debugger)       contract list     their names
// Build and run: ../guest.sh build contract.c && ../guest.sh run LAB/probes/contract
#include "../say.h"
#include <copyfile.h>
#include <dirent.h>
#include <fcntl.h>
#include <libproc.h>
#include <limits.h>
#include <mach/mach.h>
#include <mach/clock.h>
#include <mach/mach_vm.h>
#include <mach/thread_policy.h>
#include <netinet/in.h>
#include <netinet/tcp.h>
#include <poll.h>
#include <pthread.h>
#include <setjmp.h>
#include <signal.h>
#include <semaphore.h>
#include <spawn.h>
#include <sys/acl.h>
#include <sys/attr.h>
#include <sys/clonefile.h>
#include <sys/event.h>
#include <sys/file.h>
#include <sys/fsgetpath.h>
#include <sys/ioctl.h>
#include <sys/ipc.h>
#include <sys/mman.h>
#include <sys/mount.h>
#include <sys/msg.h>
#include <sys/proc_info.h>
#include <sys/random.h>
#include <sys/resource.h>
#include <sys/sem.h>
#include <sys/shm.h>
#include <sys/socket.h>
#include <sys/stat.h>
#include <sys/sysctl.h>
#include <sys/time.h>
#include <sys/ucred.h>
#include <sys/uio.h>
#include <sys/un.h>
#include <sys/utsname.h>
#include <sys/wait.h>
#include <sys/xattr.h>
#include <time.h>

extern char **environ;
extern int getpeereid(int, uid_t *, gid_t *);
extern int __ulock_wait(uint32_t op, void *addr, uint64_t value, uint32_t timeout_us);
extern int __ulock_wake(uint32_t op, void *addr, uint64_t value);
extern int change_fdguard_np(int fd, const uint64_t *guard, unsigned flags, const uint64_t *nguard, unsigned nflags, int *fdflags);
extern int pthread_threadid_np(pthread_t, uint64_t *);
extern kern_return_t mach_vm_purgable_control(vm_map_t, mach_vm_offset_t, vm_purgable_t, int *);
#ifndef O_NOFOLLOW_ANY
#define O_NOFOLLOW_ANY 0x20000000
#endif
#ifndef MACH_RCV_LARGE
#error mach/message.h
#endif

static char T[PATH_MAX], self[PATH_MAX];  // this run's folder; this program
static size_t PAGE;
static char *path(const char *name) { static char b[8][PATH_MAX]; static int i; i = (i + 1) & 7; snprintf(b[i], PATH_MAX, "%s/%s", T, name); return b[i]; }
static int file(const char *name, const char *text) { int fd = open(path(name), O_RDWR | O_CREAT | O_TRUNC, 0644); if (fd >= 0 && *text) write(fd, text, strlen(text)); return fd; }

#define EQ(name, got, want) do { long long g_ = (long long)(got), w_ = (long long)(want); CHECK(name, g_ == w_, "is %lld, right: %lld", g_, w_); } while (0)
#define FAILS(name, call, want) do { errno = 0; long r_ = (long)(call); int e_ = errno; CHECK(name, r_ == -1 && e_ == (want), "returned %ld, errno %d (%s), right: -1, errno %d (%s)", r_, e_, strerror(e_), (want), strerror(want)); } while (0)
#define WORKS(name, call) do { errno = 0; long r_ = (long)(call); int e_ = errno; CHECK(name, r_ != -1, "failed: errno %d (%s)", e_, strerror(e_)); } while (0)
#define KR(name, call, want) do { kern_return_t k_ = (call); CHECK(name, k_ == (want), "returned 0x%x (%s), right: 0x%x (%s)", k_, mach_error_string(k_), (want), mach_error_string(want)); } while (0)

static int child(void (*f)(void)) { fflush(stdout); pid_t p = fork(); if (!p) { alarm(10); f(); _exit(0); } int s = -1; while (waitpid(p, &s, 0) < 0 && errno == EINTR); return s; }  // f in a child: its wait status
static void nap(int ms) { struct timespec t = {ms / 1000, ms % 1000 * 1000000L}; while (nanosleep(&t, &t) && errno == EINTR); }

// a memory access that may end in a signal
static sigjmp_buf back;
static volatile sig_atomic_t came;
static void *volatile came_at;
static void caught(int s, siginfo_t *i, void *c) { came = s; came_at = i->si_addr; siglongjmp(back, 1); }
static int touch(volatile char *p, int write) {
    struct sigaction a = {.sa_sigaction = caught, .sa_flags = SA_SIGINFO}, b, s;
    sigaction(SIGBUS, &a, &b); sigaction(SIGSEGV, &a, &s);
    came = 0;
    if (!sigsetjmp(back, 1)) { if (write) *p = 1; else (void)*p; }
    sigaction(SIGBUS, &b, 0); sigaction(SIGSEGV, &s, 0);
    return came;
}

// ------------------------------------------------------------------------------------------------ files

static char *execthis; static void runit(void) { execl(execthis, "x", NULL); _exit(errno); }
static void g_errno(void) {
    int s; char longname[300]; memset(longname, 'a', 299); longname[299] = 0;
    close(file("plain", "text")); mkdir(path("dir"), 0755); mkdir(path("dir/inner"), 0755); symlink("loop", path("loop"));
    // POSIX and intro(2): the names and Darwin's numbers
    FAILS("errno/open-missing", open(path("none"), O_RDONLY), ENOENT);
    FAILS("errno/open-dir-for-writing", open(path("dir"), O_WRONLY), EISDIR);
    FAILS("errno/mkdir-exists", mkdir(path("dir"), 0755), EEXIST);
    FAILS("errno/rmdir-full", rmdir(path("dir")), ENOTEMPTY);
    FAILS("errno/unlink-dir", unlink(path("dir")), EPERM);  // man unlink(2); XNU vfs_syscalls.c
    FAILS("errno/readlink-of-file", readlink(path("plain"), longname, 10), EINVAL);
    memset(longname, 'a', 299);
    FAILS("errno/file-as-folder", open(path("plain/x"), O_RDONLY), ENOTDIR);
    FAILS("errno/link-loop", open(path("loop"), O_RDONLY), ELOOP);
    FAILS("errno/name-too-long", open(path(longname), O_RDONLY | O_CREAT, 0600), ENAMETOOLONG);
    FAILS("errno/close-bad", close(-1), EBADF);
    FAILS("errno/rename-into-itself", rename(path("dir"), path("dir/inner/x")), EINVAL);
    int d = open(path("dir"), O_RDONLY); char c;
    FAILS("errno/read-dir", read(d, &c, 1), EISDIR); close(d);
    int p[2]; pipe(p);
    FAILS("errno/lseek-pipe", lseek(p[0], 0, SEEK_CUR), ESPIPE);
    FAILS("errno/write-to-reading-end", write(p[0], "x", 1), EBADF);
    fcntl(p[0], F_SETFL, O_NONBLOCK);
    FAILS("errno/empty-pipe", read(p[0], &c, 1), 35);  // sys/errno.h: EAGAIN is 35
    int f = open(path("plain"), O_RDONLY);
    FAILS("errno/socket-call-on-file", listen(f, 1), 38);  // ENOTSOCK
    FAILS("errno/socket-family", socket(99, SOCK_STREAM, 0), EAFNOSUPPORT);  // man socket(2); XNU uipc_socket.c socreate
    FAILS("errno/kill-nobody", kill(99999, 0), ESRCH);
    FAILS("errno/kill-bad-signal", kill(getpid(), 99), EINVAL);
    FAILS("errno/exec-missing", execl(path("none"), "x", NULL), ENOENT);
    close(file("notprogram", "\1\2\3\4 no program")); chmod(path("notprogram"), 0755);
    FAILS("errno/exec-no-program", execl(path("notprogram"), "x", NULL), ENOEXEC);
    FAILS("errno/exec-without-x", execl(path("plain"), "x", NULL), EACCES);  // XNU kern_exec.c exec_check_permissions: no x bit at all, not even for root
    close(file("script", "#!/bin/sh\nexit 100\n")); chmod(path("script"), 0644); execthis = path("script"); s = child(runit) >> 8; CHECK("errno/exec-script-without-x", s == EACCES, "%s %d, right: errno 13 (EACCES)", s == 100 ? "it ran:" : "errno", s);
    close(file("text", "# words, and nothing says who reads them\nexit 100\n")); chmod(path("text"), 0755); execthis = path("text"); s = child(runit) >> 8; CHECK("errno/exec-text-without-#!", s == ENOEXEC, "%s %d, right: errno 8 (ENOEXEC)", s == 100 ? "the kernel ran it with /bin/sh:" : "errno", s);  // XNU kern_exec.c exec_shell_imgact
    FAILS("errno/read-null", read(f, (void *)8, 4), EFAULT);
    FAILS("errno/nanosleep", nanosleep(&(struct timespec){0, 1000000000}, NULL), EINVAL);
    FAILS("errno/dup2-bad", dup2(-1, 5), EBADF);
}

static void g_owner(void) {  // man chown(2)
    int f = file("mine", "x"); struct stat st;
    FAILS("owner/fchown-bad-fd", fchown(-1, getuid(), getgid()), EBADF);
    FAILS("owner/chown-missing", chown(path("none"), getuid(), getgid()), ENOENT);
    FAILS("owner/lchown-missing", lchown(path("none"), getuid(), getgid()), ENOENT);
    FAILS("owner/fchownat-missing", fchownat(AT_FDCWD, path("none"), getuid(), getgid(), 0), ENOENT);
    FAILS("owner/chown-null", chown((char *)8, getuid(), getgid()), EFAULT);
    WORKS("owner/fchown-to-myself", fchown(f, getuid(), getgid()));
    fstat(f, &st); EQ("owner/my-file-is-mine", st.st_uid, geteuid());
    int r = chown(path("mine"), 12345, -1), e = errno; stat(path("mine"), &st);
    CHECK("owner/chown-does-it-or-fails", r == 0 ? st.st_uid == 12345 : e == EPERM, "returned %d (errno %d), and the owner is %d, right: 12345, or -1 and EPERM", r, r ? e : 0, st.st_uid);
}

static void g_open(void) {
    char c[8] = ""; int a, b; struct stat st;
    // man open(2): O_SHLOCK, O_EXLOCK "atomically obtain a lock"; with O_NONBLOCK a lock that is held is EWOULDBLOCK. XNU vfs_syscalls.c open1()
    a = open(path("lock"), O_RDWR | O_CREAT | O_EXLOCK, 0644); b = open(path("lock"), O_RDWR);
    FAILS("open/EXLOCK-is-a-lock", flock(b, LOCK_EX | LOCK_NB), EWOULDBLOCK); close(b);
    FAILS("open/EXLOCK-twice", open(path("lock"), O_RDWR | O_EXLOCK | O_NONBLOCK), EWOULDBLOCK);
    FAILS("open/SHLOCK-after-EXLOCK", open(path("lock"), O_RDWR | O_SHLOCK | O_NONBLOCK), EWOULDBLOCK);
    close(a); WORKS("open/EXLOCK-ends-with-close", open(path("lock"), O_RDWR | O_EXLOCK | O_NONBLOCK));
    a = open(path("share"), O_RDWR | O_CREAT | O_SHLOCK, 0644); WORKS("open/SHLOCK-twice", b = open(path("share"), O_RDWR | O_SHLOCK | O_NONBLOCK));
    close(file("real", "0123456789")); symlink("real", path("link")); mkdir(path("d"), 0755); symlink("d", path("dlink")); close(file("d/in", "x"));
    FAILS("open/NOFOLLOW", open(path("link"), O_RDONLY | O_NOFOLLOW), ELOOP);
    a = open(path("link"), O_RDONLY | O_SYMLINK); fstat(a, &st);
    CHECK("open/SYMLINK-is-the-link", a >= 0 && S_ISLNK(st.st_mode), "fd %d, mode 0%o", a, st.st_mode);
    FAILS("open/NOFOLLOW_ANY", open(path("dlink/in"), O_RDONLY | O_NOFOLLOW_ANY), ELOOP);  // man open(2), macOS 11: "any component"
    FAILS("open/CREAT-EXCL", open(path("real"), O_RDWR | O_CREAT | O_EXCL, 0644), EEXIST);
    FAILS("open/DIRECTORY-on-file", open(path("real"), O_RDONLY | O_DIRECTORY), ENOTDIR);
    a = open(path("real"), O_RDWR | O_APPEND); pwrite(a, "", 0, 0); write(a, "Z", 1); EQ("open/APPEND", lseek(a, 0, SEEK_END), 11);
    a = open(path("real"), O_RDONLY | O_CLOEXEC); EQ("open/CLOEXEC", fcntl(a, F_GETFD), FD_CLOEXEC);
    a = open(path("real"), O_RDWR | O_TRUNC); fstat(a, &st); EQ("open/TRUNC", st.st_size, 0);
    umask(027); close(open(path("masked"), O_CREAT | O_WRONLY, 0666)); umask(022); stat(path("masked"), &st); EQ("open/umask", st.st_mode & 0777, 0640);  // POSIX
    WORKS("open/EVTONLY", a = open(path("real"), O_EVTONLY));
    b = dup(0); close(a); EQ("open/lowest-free-number", dup(0), a); close(b);  // POSIX
    note("open/CREAT-DIRECTORY", "%d (errno %d)", open(path("newdir"), O_CREAT | O_DIRECTORY, 0755), errno);
}

static struct flock lk; static int lkfd, lkres[4];
static void lockchild(void) {
    int f = open(path("fl"), O_RDWR); struct flock l = {.l_type = F_WRLCK, .l_whence = SEEK_SET};
    int r = fcntl(f, F_SETLK, &l), e = errno; fcntl(f, F_GETLK, &l);
    int out[4] = {r, e, l.l_pid == getppid(), l.l_type}; write(lkfd, out, sizeof out);
}
static void g_fcntl(void) {  // man fcntl(2), sys/fcntl.h
    char b[PATH_MAX]; int f = file("f", "hello"), g; struct stat st;
    fcntl(f, F_SETFL, O_NONBLOCK | O_APPEND); EQ("fcntl/GETFL", fcntl(f, F_GETFL) & (O_ACCMODE | O_NONBLOCK | O_APPEND), O_RDWR | O_NONBLOCK | O_APPEND); fcntl(f, F_SETFL, 0);
    fcntl(f, F_SETFD, FD_CLOEXEC); EQ("fcntl/SETFD", fcntl(f, F_GETFD), FD_CLOEXEC);
    g = fcntl(f, F_DUPFD, 40); EQ("fcntl/DUPFD-from-40", g, 40); EQ("fcntl/DUPFD-clears-CLOEXEC", fcntl(g, F_GETFD), 0);
    g = fcntl(f, F_DUPFD_CLOEXEC, 0); EQ("fcntl/DUPFD_CLOEXEC", fcntl(g, F_GETFD), FD_CLOEXEC);
    *b = 0; fcntl(f, F_GETPATH, b); CHECK("fcntl/GETPATH", !strcmp(b, path("f")), "'%s', right: '%s'", b, path("f"));
    rename(path("f"), path("f2")); fcntl(f, F_GETPATH, b); CHECK("fcntl/GETPATH-after-rename", !strcmp(b, path("f2")), "'%s'", b);
    WORKS("fcntl/GETPATH_NOFIRMLINK", fcntl(f, 102 /* F_GETPATH_NOFIRMLINK */, b));
    fstore_t s = {F_ALLOCATEALL, F_PEOFPOSMODE, 0, 65536, 0};
    WORKS("fcntl/PREALLOCATE", fcntl(f, F_PREALLOCATE, &s)); fstat(f, &st);
    CHECK("fcntl/PREALLOCATE-result", s.fst_bytesalloc >= 65536 && st.st_size == 5, "allocated %lld, size %lld, right: 65536 or more, and 5", s.fst_bytesalloc, st.st_size);
    WORKS("fcntl/NOCACHE", fcntl(f, F_NOCACHE, 1)); WORKS("fcntl/FULLFSYNC", fcntl(f, F_FULLFSYNC)); WORKS("fcntl/BARRIERFSYNC", fcntl(f, F_BARRIERFSYNC));
    WORKS("fcntl/RDAHEAD", fcntl(f, F_RDAHEAD, 0)); struct radvisory ra = {0, 5}; WORKS("fcntl/RDADVISE", fcntl(f, F_RDADVISE, &ra));
    FAILS("fcntl/bad-fd", fcntl(-1, F_GETFL), EBADF);
    FAILS("fcntl/DUPFD-negative", fcntl(f, F_DUPFD, -1), EINVAL);
    // POSIX: a write lock against another process; EAGAIN (XNU kern_lockf.c); F_GETLK names the holder
    int p[2], got[4] = {9, 9, 9, 9}; pipe(p); lkfd = p[1]; g = file("fl", "0123"); struct flock l = {.l_type = F_WRLCK, .l_whence = SEEK_SET};
    WORKS("fcntl/SETLK", fcntl(g, F_SETLK, &l)); child(lockchild); read(p[0], got, sizeof got);
    CHECK("fcntl/SETLK-held", got[0] == -1 && got[1] == EAGAIN, "returned %d errno %d", got[0], got[1]); CHECK("fcntl/GETLK-holder", got[2] == 1 && got[3] == F_WRLCK, "pid right: %d, type %d", got[2], got[3]);
    close(dup(g)); child(lockchild); read(p[0], got, sizeof got); EQ("fcntl/any-close-drops-the-locks", got[0], 0);
    FAILS("fcntl/lock-needs-writing", fcntl(open(path("fl"), O_RDONLY), F_SETLK, &l), EBADF);
    note("fcntl/unknown-command", "%d errno %d", fcntl(f, 9999, 0), errno);
    note("fcntl/GLOBAL_NOCACHE", "%d errno %d", fcntl(f, F_GLOBAL_NOCACHE, 0), errno);
}

static void g_flags(void) {  // man chflags(2): what the bits do; XNU vfs_subr.c vnode_authorize_checkimmutable: EPERM
    int f = file("flag", "x"); struct stat st; close(f);
    WORKS("flags/HIDDEN", chflags(path("flag"), UF_HIDDEN)); stat(path("flag"), &st); EQ("flags/HIDDEN-kept", st.st_flags & UF_HIDDEN, UF_HIDDEN);
    symlink("flag", path("flaglink")); WORKS("flags/lchflags", lchflags(path("flaglink"), UF_HIDDEN)); lstat(path("flaglink"), &st); EQ("flags/lchflags-kept", st.st_flags & UF_HIDDEN, UF_HIDDEN);
    WORKS("flags/IMMUTABLE", chflags(path("flag"), UF_IMMUTABLE));
    FAILS("flags/IMMUTABLE-no-writing", open(path("flag"), O_WRONLY), EPERM);
    FAILS("flags/IMMUTABLE-no-renaming", rename(path("flag"), path("flag2")), EPERM); rename(path("flag2"), path("flag"));
    FAILS("flags/IMMUTABLE-no-deleting", unlink(path("flag")), EPERM);
    close(file("app", "x")); chflags(path("flag"), 0);
    WORKS("flags/APPEND", chflags(path("app"), UF_APPEND)); FAILS("flags/APPEND-no-overwriting", open(path("app"), O_WRONLY), EPERM); WORKS("flags/APPEND-appending", open(path("app"), O_WRONLY | O_APPEND));
    chflags(path("app"), 0); FAILS("flags/missing-file", chflags(path("none"), 0), ENOENT);
}

static void g_files(void) {
    char b[PATH_MAX]; struct stat st, s2; int f = file("one", "abc");
    fstat(f, &st); struct timespec now; clock_gettime(CLOCK_REALTIME, &now);
    CHECK("files/birthtime", llabs((long long)st.st_birthtimespec.tv_sec - now.tv_sec) < 5, "born at %ld, now %ld", (long)st.st_birthtimespec.tv_sec, (long)now.tv_sec);
    ftruncate(f, 10); *b = 9; pread(f, b, 1, 9); EQ("files/ftruncate-zeroes", *b, 0);  // POSIX
    struct timespec t2[2] = {{1000000000, 123456789}, {1100000000, 987654321}}; WORKS("files/futimens", futimens(f, t2)); fstat(f, &st);
    CHECK("files/futimens-nanoseconds", st.st_mtimespec.tv_sec == 1100000000 && st.st_mtimespec.tv_nsec == 987654321, "%ld.%09ld", (long)st.st_mtimespec.tv_sec, st.st_mtimespec.tv_nsec);
    note("files/birthtime-after-an-older-mtime", "%s", st.st_birthtimespec.tv_sec <= st.st_mtimespec.tv_sec ? "moved back too" : "stayed");
    // man rename(2): renamex_np
    close(file("two", "2")); FAILS("files/RENAME_EXCL", renamex_np(path("one"), path("two"), RENAME_EXCL), EEXIST);
    stat(path("one"), &st); WORKS("files/RENAME_SWAP", renamex_np(path("one"), path("two"), RENAME_SWAP)); stat(path("two"), &s2); EQ("files/RENAME_SWAP-swapped", s2.st_ino, st.st_ino);
    link(path("one"), path("hard")); stat(path("one"), &st); EQ("files/link-count", st.st_nlink, 2);
    // man setxattr(2), getxattr(2)
    WORKS("xattr/set", setxattr(path("one"), "org.x.a", "value", 5, 0, 0)); EQ("xattr/get", getxattr(path("one"), "org.x.a", b, 99, 0, 0), 5); EQ("xattr/size", getxattr(path("one"), "org.x.a", NULL, 0, 0, 0), 5);
    FAILS("xattr/missing", getxattr(path("one"), "org.x.b", b, 99, 0, 0), ENOATTR); FAILS("xattr/too-small", getxattr(path("one"), "org.x.a", b, 2, 0, 0), ERANGE);
    FAILS("xattr/CREATE", setxattr(path("one"), "org.x.a", "v", 1, 0, XATTR_CREATE), EEXIST); FAILS("xattr/REPLACE", setxattr(path("one"), "org.x.c", "v", 1, 0, XATTR_REPLACE), ENOATTR);
    EQ("xattr/list", listxattr(path("one"), b, 99, 0), 8); WORKS("xattr/remove", removexattr(path("one"), "org.x.a", 0));
    // man getattrlist(2)
    struct attrlist al = {ATTR_BIT_MAP_COUNT, 0, ATTR_CMN_NAME | ATTR_CMN_OBJTYPE}; struct { uint32_t len; attrreference_t name; fsobj_type_t type; char text[300]; } __attribute__((packed, aligned(4))) ab;
    WORKS("attr/getattrlist", getattrlist(path("one"), &al, &ab, sizeof ab, 0)); CHECK("attr/name", !strcmp((char *)&ab.name + ab.name.attr_dataoffset, "one"), "'%.40s'", (char *)&ab.name + ab.name.attr_dataoffset); EQ("attr/type", ab.type, 1 /* VREG */);
    al.commonattr = ATTR_CMN_CRTIME; struct timespec born = {900000000, 0}; WORKS("attr/set-birthtime", setattrlist(path("one"), &al, &born, sizeof born, 0)); stat(path("one"), &st); EQ("attr/birthtime-kept", st.st_birthtimespec.tv_sec, 900000000);
    struct statfs fs; statfs(path("one"), &fs); CHECK("files/statfs", fs.f_bsize > 0 && fs.f_blocks > 0 && *fs.f_fstypename, "bsize %u blocks %llu type '%s'", fs.f_bsize, fs.f_blocks, fs.f_fstypename);
    *b = 0; long n = fsgetpath(b, sizeof b, &fs.f_fsid, st.st_ino); CHECK("files/fsgetpath", n > 0 && strstr(b, "/one"), "%ld errno %d '%s'", n, n < 0 ? errno : 0, n > 0 ? b : "");  // man fsgetpath(2)
    // sys/unistd.h: SEEK_HOLE 3, SEEK_DATA 4: a file without holes has its hole at the end
    f = file("holes", "0123456789"); EQ("files/SEEK_HOLE", lseek(f, 0, SEEK_HOLE), 10); EQ("files/SEEK_DATA", lseek(f, 0, SEEK_DATA), 0); FAILS("files/SEEK_DATA-behind", lseek(f, 50, SEEK_DATA), ENXIO);
    int seen = 0; DIR *d = opendir(T); for (struct dirent *e; (e = readdir(d));) seen += !strcmp(e->d_name, "holes") && e->d_type == DT_REG && e->d_namlen == 5; closedir(d); EQ("files/readdir", seen, 1);
    note("files/case", "%s", access(path("HOLES"), F_OK) ? "matters" : "doesn't matter"); note("files/clonefile", "%d errno %d", clonefile(path("holes"), path("cloned"), 0), errno);
    EQ("files/NAME_MAX", pathconf(T, _PC_NAME_MAX), 255); EQ("files/PATH_MAX", pathconf(T, _PC_PATH_MAX), 1024);
}

static void g_acl(void) {  // man acl(3), acl_set(3): an ACL is set without touching the mode; man copyfile(3): COPYFILE_SECURITY, COPYFILE_STAT copy the mode
    struct stat st; close(file("acl", "x")); chmod(path("acl"), 0600);
    acl_t a = acl_from_text("!#acl 1\nuser:FFFFEEEE-DDDD-CCCC-BBBB-AAAA00000000:root:0:allow:read\n"), r;
    if (!a) { note("acl/from_text", "no acl_from_text: errno %d", errno); a = acl_init(1); }
    int k = acl_set_file(path("acl"), ACL_TYPE_EXTENDED, a), e = errno; stat(path("acl"), &st);
    EQ("acl/set_file-leaves-the-mode", st.st_mode & 07777, 0600);
    CHECK("acl/set_file", k == 0, "returned %d errno %d (%s)", k, e, strerror(e));
    r = acl_get_file(path("acl"), ACL_TYPE_EXTENDED); acl_entry_t en; CHECK("acl/get_file-reads-it-back", r && acl_get_entry(r, ACL_FIRST_ENTRY, &en) == 0, "no entry, errno %d", errno);
    int f = file("aclfd", "x"); fchmod(f, 0640); k = acl_set_fd(f, a); e = errno; r = acl_get_fd(f);
    CHECK("acl/set_fd-does-it-or-fails", k != 0 || (r && acl_get_entry(r, ACL_FIRST_ENTRY, &en) == 0), "returned 0, and there is no ACL"); fstat(f, &st); EQ("acl/set_fd-leaves-the-mode", st.st_mode & 07777, 0640);
    int s = file("cs", "x"), d = file("cd", ""); fchmod(s, 0751); lseek(s, 0, 0); WORKS("acl/fcopyfile", fcopyfile(s, d, NULL, COPYFILE_SECURITY | COPYFILE_DATA)); fstat(d, &st); EQ("acl/fcopyfile-mode", st.st_mode & 0777, 0751);
    // man chmodx_np / filesec_init(3): a mode that is set in a filesec is set on the file
    filesec_t fs = filesec_init(); mode_t m = 0711; filesec_set_property(fs, FILESEC_MODE, &m); WORKS("acl/fchmodx_np", fchmodx_np(f, fs)); fstat(f, &st); EQ("acl/fchmodx_np-mode", st.st_mode & 0777, 0711);
}

// ------------------------------------------------------------------------------------------------ memory

static char *shared; static void mm_share(void) { shared[0] = 77; }
static char *inh; static void mm_gone(void) { _exit(touch(inh, 0) ? 1 : 0); }
static void g_mmap(void) {
    char *p, b[16] = ""; int f = file("map", ""); ftruncate(f, PAGE * 2); int ro = open(path("map"), O_RDONLY);
#define MAPFAIL(name, want, ...) do { errno = 0; void *m_ = mmap(__VA_ARGS__); int e_ = errno; CHECK(name, m_ == MAP_FAILED && e_ == (want), "%p errno %d, right: MAP_FAILED, errno %d", m_, e_, want); } while (0)
    MAPFAIL("mmap/no-length", EINVAL, 0, 0, PROT_READ, MAP_ANON | MAP_PRIVATE, -1, 0);  // man mmap(2)
    MAPFAIL("mmap/offset", EINVAL, 0, PAGE, PROT_READ, MAP_PRIVATE, f, 12);
    MAPFAIL("mmap/neither-shared-nor-private", EINVAL, 0, PAGE, PROT_READ, 0, f, 0);  // XNU kern_mman.c
    MAPFAIL("mmap/write-a-read-only-file", EACCES, 0, PAGE, PROT_READ | PROT_WRITE, MAP_SHARED, ro, 0);
    MAPFAIL("mmap/bad-fd", EBADF, 0, PAGE, PROT_READ, MAP_PRIVATE, 199, 0);
    p = mmap(0, PAGE, PROT_READ | PROT_WRITE, MAP_PRIVATE, f, 0); p[0] = 'P'; pread(f, b, 1, 0); EQ("mmap/private-stays-private", *b, 0);
    char *s = mmap(0, PAGE, PROT_READ | PROT_WRITE, MAP_SHARED, f, 0); s[1] = 'S'; pread(f, b, 1, 1); EQ("mmap/shared-is-the-file", *b, 'S'); pwrite(f, "W", 1, 2); EQ("mmap/write-shows-in-shared", s[2], 'W');
    char *a = mmap(0, PAGE * 4, PROT_READ | PROT_WRITE, MAP_ANON | MAP_PRIVATE, -1, 0), *x = mmap(a + PAGE, PAGE, PROT_READ | PROT_WRITE, MAP_ANON | MAP_PRIVATE | MAP_FIXED, -1, 0); EQ("mmap/FIXED", x == a + PAGE, 1);
    shared = mmap(0, PAGE, PROT_READ | PROT_WRITE, MAP_ANON | MAP_SHARED, -1, 0); child(mm_share); EQ("mmap/anonymous-shared-with-child", shared[0], 77);
    // man madvise(2): DONTNEED "not expecting to access this address range soon"; XNU vm_map.c: VM_BEHAVIOR_DONTNEED deactivates pages and keeps their contents
    memset(a, 'D', PAGE * 4); WORKS("madvise/DONTNEED", madvise(a, PAGE * 4, MADV_DONTNEED)); EQ("madvise/DONTNEED-keeps-what-is-there", a[PAGE], 'D');
    memset(a, 'E', PAGE * 4); posix_madvise(a, PAGE * 4, POSIX_MADV_DONTNEED); EQ("madvise/posix-DONTNEED-keeps-it", a[10], 'E');  // POSIX: "shall have no effect on the semantics of access"
    p[0] = 'P'; madvise(p, PAGE, MADV_DONTNEED); EQ("madvise/DONTNEED-keeps-a-private-change", p[0], 'P');
    memset(a, 'F', PAGE * 4); madvise(a, PAGE * 4, MADV_WILLNEED); madvise(a, PAGE * 4, MADV_SEQUENTIAL); EQ("madvise/other-hints-keep-it", a[PAGE], 'F');
    FAILS("madvise/unknown", madvise(a, PAGE, 9999), EINVAL);  // XNU kern_mman.c madvise: default
    WORKS("madvise/FREE", madvise(a, PAGE, MADV_FREE)); WORKS("madvise/FREE_REUSABLE", madvise(a, PAGE, MADV_FREE_REUSABLE)); WORKS("madvise/FREE_REUSE", madvise(a, PAGE, MADV_FREE_REUSE)); a[0] = 'G'; EQ("madvise/REUSE-then-write", a[0], 'G');
    // XNU kern_mman.c msync_nocancel
    WORKS("msync/SYNC", msync(s, PAGE, MS_SYNC)); FAILS("msync/no-length", msync(s, 0, MS_SYNC), EINVAL); FAILS("msync/SYNC-and-ASYNC", msync(s, PAGE, MS_SYNC | MS_ASYNC), EINVAL); FAILS("msync/not-a-page", msync(s + 1, PAGE, MS_SYNC), EINVAL);
    char *gone = mmap(0, PAGE, PROT_READ, MAP_ANON | MAP_PRIVATE, -1, 0); munmap(gone, PAGE); FAILS("msync/unmapped", msync(gone, PAGE, MS_SYNC), ENOMEM);
    FAILS("munmap/not-a-page", munmap(a + 1, PAGE), EINVAL); FAILS("munmap/no-length", munmap(a, 0), EINVAL); FAILS("mprotect/not-a-page", mprotect(a + 1, PAGE, PROT_READ), EINVAL); FAILS("mprotect/unmapped", mprotect(gone, PAGE, PROT_READ), ENOMEM);
    // XNU bsd/uxkern/ux_exception.c: a page that is there and may not be touched is SIGBUS, no page at all is SIGSEGV
    mprotect(a, PAGE, PROT_READ); EQ("fault/write-to-read-only", touch(a, 1), SIGBUS); EQ("fault/its-address", (long)came_at, (long)a); mprotect(a, PAGE, PROT_NONE); EQ("fault/read-PROT_NONE", touch(a, 0), SIGBUS);
    EQ("fault/unmapped", touch(gone, 0), SIGSEGV); EQ("fault/null", touch(NULL, 0), SIGSEGV);
    char *e = mmap(0, PAGE * 2, PROT_READ, MAP_SHARED, f, 0); ftruncate(f, 0); EQ("fault/behind-the-end-of-the-file", touch(e, 0), SIGBUS);
    unsigned char v[1] = {0}; a[PAGE] = 1; mincore(a + PAGE, PAGE, (void *)v); EQ("mincore/resident", v[0] & MINCORE_INCORE, MINCORE_INCORE);
    WORKS("mlock", mlock(a + PAGE, PAGE)); WORKS("munlock", munlock(a + PAGE, PAGE)); EQ("page/size", sysconf(_SC_PAGESIZE), vm_page_size);
    // man minherit(2)
    inh = a + PAGE; WORKS("minherit/NONE", minherit(inh, PAGE, VM_INHERIT_NONE)); EQ("minherit/NONE-not-in-the-child", child(mm_gone), 1 << 8);
    shared = a + 2 * PAGE; shared[0] = 0; WORKS("minherit/SHARE", minherit(shared, PAGE, VM_INHERIT_SHARE)); child(mm_share); EQ("minherit/SHARE-shares", shared[0], 77);
}

static void g_vm(void) {  // mach/mach_vm.h, mach/vm_map.h, mach/vm_statistics.h; XNU osfmk/vm
    task_t t = mach_task_self(); mach_vm_address_t a = 0, b = 0, c; vm_prot_t cur, max; int st;
    KR("vm/allocate", mach_vm_allocate(t, &a, PAGE * 4, VM_FLAGS_ANYWHERE), 0); EQ("vm/allocate-zeroed", *(char *)a, 0);
    b = a; KR("vm/allocate-taken", mach_vm_allocate(t, &b, PAGE, VM_FLAGS_FIXED), KERN_NO_SPACE); KR("vm/allocate-OVERWRITE", mach_vm_allocate(t, &b, PAGE, VM_FLAGS_FIXED | VM_FLAGS_OVERWRITE), 0);
    // walk the regions: ascending, without overlap, ours among them with its protection
    mach_vm_protect(t, a + PAGE, PAGE, 0, VM_PROT_READ); int n = 0, found = 0, bad_ = 0; mach_vm_address_t at = 0, last = 0;
    for (;; n++) { mach_vm_size_t sz = 0; vm_region_basic_info_data_64_t i; mach_msg_type_number_t cn = VM_REGION_BASIC_INFO_COUNT_64; mach_port_t o; if (mach_vm_region(t, &at, &sz, VM_REGION_BASIC_INFO_64, (vm_region_info_t)&i, &cn, &o)) break; bad_ += at < last || !sz; if (at <= a + PAGE && a + PAGE < at + sz) found = i.protection; at += sz; last = at; if (n > 100000) break; }
    CHECK("vm/region-walk", n > 10 && n < 100000 && !bad_, "%d regions, %d out of order", n, bad_); EQ("vm/region-protection", found, VM_PROT_READ);
    at = 0; natural_t depth = 0; n = 0; for (; n < 100000; n++) { mach_vm_size_t sz; vm_region_submap_info_data_64_t i; mach_msg_type_number_t cn = VM_REGION_SUBMAP_INFO_COUNT_64; if (mach_vm_region_recurse(t, &at, &sz, &depth, (vm_region_recurse_info_t)&i, &cn)) break; if (i.is_submap) { depth++; continue; } at += sz; } CHECK("vm/region-recurse-walk", n > 10 && n < 100000, "%d", n);
    mach_vm_protect(t, a, PAGE * 4, 0, 3); strcpy((char *)a, "source"); KR("vm/copy", mach_vm_copy(t, a, PAGE, a + 2 * PAGE), 0); strcpy((char *)a, "change"); CHECK("vm/copy-is-independent", !strcmp((char *)a + 2 * PAGE, "source"), "'%s'", (char *)a + 2 * PAGE);
    b = 0; KR("vm/remap-copy", mach_vm_remap(t, &b, PAGE, 0, VM_FLAGS_ANYWHERE, t, a, TRUE, &cur, &max, VM_INHERIT_NONE), 0); if (b) { *(char *)a = 'X'; EQ("vm/remap-copy-is-independent", *(char *)b, 'c'); }
    b = 0; KR("vm/remap-share", mach_vm_remap(t, &b, PAGE, 0, VM_FLAGS_ANYWHERE, t, a, FALSE, &cur, &max, VM_INHERIT_NONE), 0); if (b) { *(char *)a = 'Y'; EQ("vm/remap-share-shares", *(char *)b, 'Y'); *(char *)b = 'Z'; EQ("vm/remap-share-both-ways", *(char *)a, 'Z'); }
    vm_offset_t r; mach_msg_type_number_t rn; KR("vm/read", mach_vm_read(t, a, PAGE, &r, &rn), 0); EQ("vm/read-data", *(char *)r, *(char *)a); mach_vm_size_t on; char o[4]; KR("vm/read_overwrite", mach_vm_read_overwrite(t, a, 4, (mach_vm_address_t)o, &on), 0); EQ("vm/read_overwrite-size", on, 4);
    KR("vm/write", mach_vm_write(t, a, (vm_offset_t)"new", 4), 0); CHECK("vm/write-data", !strcmp((char *)a, "new"), "'%.8s'", (char *)a);
    memory_object_size_t ms = PAGE; mach_port_t me = 0; KR("vm/memory-entry", mach_make_memory_entry_64(t, &ms, a + 3 * PAGE, MAP_MEM_VM_SHARE | 3, &me, 0), 0); b = 0; KR("vm/map-entry", mach_vm_map(t, &b, PAGE, 0, VM_FLAGS_ANYWHERE, me, 0, FALSE, 3, 3, VM_INHERIT_NONE), 0); if (b) { *(char *)(a + 3 * PAGE) = 'M'; EQ("vm/map-entry-shares", *(char *)b, 'M'); }
    b = 0; KR("vm/map-aligned", mach_vm_map(t, &b, PAGE, 0xfffff, VM_FLAGS_ANYWHERE, 0, 0, FALSE, 3, 7, VM_INHERIT_COPY), 0); EQ("vm/map-aligned-to-1MB", b & 0xfffff, 0);
    // mach/vm_purgable.h: SET_STATE hands out the old state; only memory allocated with VM_FLAGS_PURGABLE can be purgeable (XNU vm_map.c vm_map_purgable_control)
    c = 0; KR("purgeable/allocate", mach_vm_allocate(t, &c, PAGE, VM_FLAGS_ANYWHERE | VM_FLAGS_PURGABLE), 0); st = VM_PURGABLE_VOLATILE; KR("purgeable/set-volatile", mach_vm_purgable_control(t, c, VM_PURGABLE_SET_STATE, &st), 0); EQ("purgeable/old-state", st, VM_PURGABLE_NONVOLATILE);
    st = 99; mach_vm_purgable_control(t, c, VM_PURGABLE_GET_STATE, &st); CHECK("purgeable/get-state", (st & 3) == VM_PURGABLE_VOLATILE || (st & 3) == VM_PURGABLE_EMPTY, "state %d, right: volatile (1) or empty (2)", st);
    st = VM_PURGABLE_NONVOLATILE; KR("purgeable/not-purgeable-memory", mach_vm_purgable_control(t, a, VM_PURGABLE_SET_STATE, &st), KERN_INVALID_ARGUMENT);
    KR("vm/inherit-NONE", mach_vm_inherit(t, a, PAGE, VM_INHERIT_NONE), 0); KR("vm/behavior", mach_vm_behavior_set(t, a, PAGE, VM_BEHAVIOR_RANDOM), 0); KR("vm/behavior-unknown", mach_vm_behavior_set(t, a, PAGE, 999), KERN_INVALID_ARGUMENT);
    KR("vm/deallocate", mach_vm_deallocate(t, a, PAGE), 0); EQ("vm/deallocated", touch((char *)a, 0), SIGSEGV); KR("vm/deallocate-overflow", mach_vm_deallocate(t, a, ~0ull), KERN_INVALID_ARGUMENT);
    // Darling leaves maximum protections out on purpose unless DARLING_ENFORCE_MAX_PROTECTION is set (mman.c): a note
    mach_vm_protect(t, a + PAGE, PAGE, TRUE, VM_PROT_READ); note("vm/raise-above-the-maximum", "0x%x (a Mac: 0x2)", mach_vm_protect(t, a + PAGE, PAGE, FALSE, 3));
}

// ------------------------------------------------------------------------------------------------ pipes and sockets

static volatile sig_atomic_t hits; static void hit(int s) { hits++; }
static void g_pipe(void) {
    int p[2], n = -1; char c, b[9000]; signal(SIGPIPE, hit); pipe(p); write(p[1], "12345", 5); ioctl(p[0], FIONREAD, &n); EQ("pipe/FIONREAD", n, 5);
    struct stat st; fstat(p[0], &st); EQ("pipe/st_size", st.st_size, 5);  // XNU sys_pipe.c pipe_stat: st_size = PIPE_SIZE(...)cnt
    close(p[1]); read(p[0], b, 9); EQ("pipe/end", read(p[0], b, 9), 0);
    pipe(p); close(p[0]); hits = 0; FAILS("pipe/no-reader", write(p[1], "x", 1), EPIPE); EQ("pipe/SIGPIPE", hits, 1);  // POSIX
    WORKS("pipe/SETNOSIGPIPE", fcntl(p[1], F_SETNOSIGPIPE, 1)); hits = 0; FAILS("pipe/NOSIGPIPE", write(p[1], "x", 1), EPIPE); EQ("pipe/NOSIGPIPE-no-signal", hits, 0); EQ("pipe/GETNOSIGPIPE", fcntl(p[1], F_GETNOSIGPIPE), 1);
    pipe(p); fcntl(p[1], F_SETFL, O_NONBLOCK); long all = 0, r; memset(b, 0, sizeof b); while ((r = write(p[1], b, 512)) > 0) all += r; note("pipe/holds", "%ld", all); FAILS("pipe/full", write(p[1], b, 1), EAGAIN);
    struct pollfd pf = {p[0], POLLIN}; EQ("pipe/poll", poll(&pf, 1, 0), 1);
    fd_set fs; FD_ZERO(&fs); FD_SET(p[0], &fs); EQ("pipe/select", select(p[0] + 1, &fs, 0, 0, &(struct timeval){0}), 1);
}

static int tcp(int *client, int *listener) {  // a pair over 127.0.0.1
    int l = socket(AF_INET, SOCK_STREAM, 0), c = socket(AF_INET, SOCK_STREAM, 0); struct sockaddr_in a = {.sin_len = sizeof a, .sin_family = AF_INET, .sin_addr.s_addr = htonl(INADDR_LOOPBACK)}; socklen_t n = sizeof a;
    bind(l, (void *)&a, n); listen(l, 5); getsockname(l, (void *)&a, &n); if (connect(c, (void *)&a, n)) return -1; *client = c; *listener = l; return accept(l, 0, 0);
}
static int opt(int s, int level, int name) { int v = -99; socklen_t n = sizeof v; return getsockopt(s, level, name, &v, &n) ? -1000 - errno : v; }
static void peer501(void) { int s[2]; uid_t u = 9999; gid_t g; if (setuid(501)) _exit(2); socketpair(AF_UNIX, SOCK_STREAM, 0, s); getpeereid(s[0], &u, &g); _exit(u == 501 ? 1 : u == 0 ? 100 : 101); }  // 100: "root"
static void g_socket(void) {
    int s[2], c, l, a, v, one = 1; char b[64]; struct sockaddr_in sa; socklen_t n;
    signal(SIGPIPE, hit); socketpair(AF_UNIX, SOCK_STREAM, 0, s);
    write(s[1], "abc", 3); ioctl(s[0], FIONREAD, &v); EQ("socket/FIONREAD", v, 3); EQ("socket/SO_NREAD", opt(s[0], SOL_SOCKET, SO_NREAD), 3);  // man getsockopt(2): SO_NREAD "number of bytes to be read"
    EQ("socket/MSG_PEEK", recv(s[0], b, 9, MSG_PEEK), 3); EQ("socket/after-MSG_PEEK", recv(s[0], b, 9, 0), 3); FAILS("socket/MSG_DONTWAIT", recv(s[0], b, 9, MSG_DONTWAIT), EAGAIN);
    // sys/un.h, man unix(4): LOCAL_PEERCRED, LOCAL_PEERPID; man getpeereid(3)
    struct xucred x; memset(&x, 0x5a, sizeof x); n = sizeof x; WORKS("socket/PEERCRED", getsockopt(s[0], SOL_LOCAL, LOCAL_PEERCRED, &x, &n)); EQ("socket/PEERCRED-uid", x.cr_uid, geteuid()); CHECK("socket/PEERCRED-groups", x.cr_ngroups >= 1 && x.cr_groups[0] == getegid(), "%d groups, the first %d, right: one or more, %d", x.cr_ngroups, x.cr_groups[0], getegid());
    uid_t u = 9999; gid_t g = 9999; WORKS("socket/getpeereid", getpeereid(s[0], &u, &g)); EQ("socket/getpeereid-uid", u, geteuid()); EQ("socket/getpeereid-gid", g, getegid());
    EQ("socket/PEERPID", opt(s[0], SOL_LOCAL, LOCAL_PEERPID), getpid());
    setsockopt(s[0], SOL_SOCKET, SO_NOSIGPIPE, &one, sizeof one); EQ("socket/NOSIGPIPE-kept", opt(s[0], SOL_SOCKET, SO_NOSIGPIPE) != 0, 1); close(s[1]); hits = 0; FAILS("socket/NOSIGPIPE", write(s[0], "x", 1), EPIPE); EQ("socket/NOSIGPIPE-no-signal", hits, 0);
    socketpair(AF_UNIX, SOCK_STREAM, 0, s); close(s[1]); hits = 0; FAILS("socket/EPIPE", send(s[0], "x", 1, 0), EPIPE); EQ("socket/SIGPIPE", hits, 1);
    // SCM_RIGHTS: man unix(4)
    socketpair(AF_UNIX, SOCK_DGRAM, 0, s); int f = file("passed", "inside"); char cb[CMSG_SPACE(4)] = {0}; struct iovec io = {"m", 1}; struct msghdr m = {.msg_iov = &io, .msg_iovlen = 1, .msg_control = cb, .msg_controllen = sizeof cb}; struct cmsghdr *h = CMSG_FIRSTHDR(&m); h->cmsg_len = CMSG_LEN(4); h->cmsg_level = SOL_SOCKET; h->cmsg_type = SCM_RIGHTS; memcpy(CMSG_DATA(h), &f, 4);
    WORKS("socket/SCM_RIGHTS", sendmsg(s[0], &m, 0)); memset(cb, 0, sizeof cb); io.iov_base = b; m.msg_controllen = sizeof cb; recvmsg(s[1], &m, 0); h = CMSG_FIRSTHDR(&m); v = -1; if (h) memcpy(&v, CMSG_DATA(h), 4); memset(b, 0, 9); pread(v, b, 6, 0); CHECK("socket/SCM_RIGHTS-the-file", h && h->cmsg_type == SCM_RIGHTS && !strcmp(b, "inside"), "'%s'", b);
    a = tcp(&c, &l); if (a < 0) { bad("socket/tcp", "no connection over 127.0.0.1: errno %d", errno); return; }
    n = sizeof sa; getsockname(c, (void *)&sa, &n); EQ("socket/sin_len", sa.sin_len, 16); EQ("socket/sin_family", sa.sin_family, AF_INET);
    // XNU uipc_socket.c: SO_RCVBUF, SO_SNDBUF hand out sb_hiwat, which is what was set
    v = 65536; setsockopt(c, SOL_SOCKET, SO_RCVBUF, &v, sizeof v); EQ("socket/RCVBUF-reads-back", opt(c, SOL_SOCKET, SO_RCVBUF), 65536); setsockopt(c, SOL_SOCKET, SO_SNDBUF, &v, sizeof v); EQ("socket/SNDBUF-reads-back", opt(c, SOL_SOCKET, SO_SNDBUF), 65536);
    EQ("socket/TYPE", opt(c, SOL_SOCKET, SO_TYPE), SOCK_STREAM); EQ("socket/ERROR", opt(c, SOL_SOCKET, SO_ERROR), 0); setsockopt(c, IPPROTO_TCP, TCP_NODELAY, &one, sizeof one); CHECK("socket/TCP_NODELAY", opt(c, IPPROTO_TCP, TCP_NODELAY) > 0, "%d", opt(c, IPPROTO_TCP, TCP_NODELAY));
    v = 77; WORKS("socket/TCP_KEEPALIVE", setsockopt(c, IPPROTO_TCP, TCP_KEEPALIVE, &v, sizeof v)); EQ("socket/TCP_KEEPALIVE-kept", opt(c, IPPROTO_TCP, TCP_KEEPALIVE), 77);
    // man tcp(4)
    WORKS("socket/TCP_NOPUSH", setsockopt(c, IPPROTO_TCP, TCP_NOPUSH, &one, sizeof one)); v = 0; setsockopt(c, IPPROTO_TCP, TCP_NOPUSH, &v, sizeof v); v = 16384; WORKS("socket/TCP_NOTSENT_LOWAT", setsockopt(c, IPPROTO_TCP, TCP_NOTSENT_LOWAT, &v, sizeof v)); v = 10; WORKS("socket/TCP_CONNECTIONTIMEOUT", setsockopt(c, IPPROTO_TCP, TCP_CONNECTIONTIMEOUT, &v, sizeof v));
    struct tcp_connection_info ti; n = sizeof ti; WORKS("socket/TCP_CONNECTION_INFO", getsockopt(c, IPPROTO_TCP, TCP_CONNECTION_INFO, &ti, &n));
    struct linger lg = {1, 5}; setsockopt(c, SOL_SOCKET, SO_LINGER_SEC, &lg, sizeof lg); n = sizeof lg; memset(&lg, 0, n); getsockopt(c, SOL_SOCKET, SO_LINGER_SEC, &lg, &n); EQ("socket/LINGER_SEC", lg.l_linger, 5);
    struct timeval tv = {0, 50000}; setsockopt(c, SOL_SOCKET, SO_RCVTIMEO, &tv, sizeof tv); double t0 = seconds(); FAILS("socket/RCVTIMEO", recv(c, b, 1, 0), EAGAIN); CHECK("socket/RCVTIMEO-time", seconds() - t0 > .04 && seconds() - t0 < 1, "%.3f s", seconds() - t0);
    FAILS("socket/connect-twice", connect(c, (void *)&sa, sizeof sa), EISCONN);
    close(a); usleep(20000); EQ("socket/peer-closed", recv(c, b, 1, 0), 0);
    // XNU uipc_syscalls.c accept: fp->f_flag = fflag, the new socket has the listener's flags
    int c2 = socket(AF_INET, SOCK_STREAM, 0); n = sizeof sa; getsockname(l, (void *)&sa, &n); fcntl(l, F_SETFL, O_NONBLOCK); FAILS("socket/accept-nobody", accept(l, 0, 0), EAGAIN); connect(c2, (void *)&sa, n); a = accept(l, 0, 0); EQ("socket/accept-inherits-NONBLOCK", fcntl(a, F_GETFL) & O_NONBLOCK, O_NONBLOCK);
    close(l); int c3 = socket(AF_INET, SOCK_STREAM, 0); FAILS("socket/refused", connect(c3, (void *)&sa, sizeof sa), 61);  // ECONNREFUSED
    // man sendfile(2): Darwin's own arguments; the length comes back
    f = file("send", "0123456789"); off_t len = 4; WORKS("socket/sendfile", sendfile(f, c2, 3, &len, 0, 0)); EQ("socket/sendfile-length", len, 4); recv(a, b, 4, MSG_WAITALL); CHECK("socket/sendfile-data", !memcmp(b, "3456", 4), "'%.4s'", b);
    FAILS("socket/unknown-option", setsockopt(c2, SOL_SOCKET, 0x7777, &one, sizeof one), ENOPROTOOPT);  // POSIX
    int s6 = socket(AF_INET6, SOCK_STREAM, 0); if (s6 < 0) note("socket/IPv6", "none here: errno %d", errno); else EQ("socket/IPV6_V6ONLY-default", opt(s6, IPPROTO_IPV6, IPV6_V6ONLY), 0);  // man ip6(4)
    if (geteuid() == 0) { v = child(peer501); CHECK("socket/PEERCRED-of-another-user", v == 1 << 8, "a peer with uid 501 is reported as %s", v == 100 << 8 ? "root (uid 0)" : "somebody else"); } else note("socket/PEERCRED-of-another-user", "needs root");
}

// ------------------------------------------------------------------------------------------------ kqueue

static int kq; static struct kevent ev;
static int add(uintptr_t id, int filter, int flags, unsigned ff, intptr_t data) { struct kevent k; EV_SET(&k, id, filter, flags, ff, data, (void *)0x1234); return kevent(kq, &k, 1, 0, 0, 0); }
static int next(int ms) { memset(&ev, 0, sizeof ev); return kevent(kq, 0, 0, &ev, 1, &(struct timespec){ms / 1000, ms % 1000 * 1000000L}); }
static void kq_inherit(void) { _exit(next(0) == -1 && errno == EBADF ? 1 : 0); }
static void g_kqueue(void) {  // man kqueue(2), sys/event.h
    kq = kqueue(); int p[2], f; pipe(p);
    EQ("kq/nothing", next(0), 0); double t0 = seconds(); next(60); CHECK("kq/timeout", seconds() - t0 > .055 && seconds() - t0 < .5, "%.3f s", seconds() - t0);
    FAILS("kq/delete-missing", add(p[0], EVFILT_READ, EV_DELETE, 0, 0), ENOENT); FAILS("kq/bad-fd", add(199, EVFILT_READ, EV_ADD, 0, 0), EBADF); FAILS("kq/bad-filter", add(1, -99, EV_ADD, 0, 0), EINVAL);
    add(p[0], EVFILT_READ, EV_ADD, 0, 0); write(p[1], "abcde", 5); EQ("kq/READ", next(500), 1); EQ("kq/READ-data", ev.data, 5); EQ("kq/udata", (long)ev.udata, 0x1234); EQ("kq/level", next(0), 1);
    add(p[0], EVFILT_READ, EV_DELETE, 0, 0); add(p[0], EVFILT_READ, EV_ADD | EV_CLEAR, 0, 0); next(100); EQ("kq/CLEAR", next(0), 0); add(p[0], EVFILT_READ, EV_DELETE, 0, 0);
    char b[9]; read(p[0], b, 5); add(p[0], EVFILT_READ, EV_ADD, NOTE_LOWAT, 4); write(p[1], "a", 1); EQ("kq/LOWAT-below", next(50), 0); write(p[1], "bcd", 3); EQ("kq/LOWAT-reached", next(200), 1);
    close(p[1]); next(200); EQ("kq/EOF", ev.flags & EV_EOF, EV_EOF); close(p[0]); EQ("kq/close-removes", next(0), 0);
    struct kevent k; EV_SET(&k, 7, EVFILT_USER, EV_ADD | EV_RECEIPT, 0, 0, 0); struct kevent out; EQ("kq/RECEIPT", kevent(kq, &k, 1, &out, 1, 0), 1); CHECK("kq/RECEIPT-content", (out.flags & EV_ERROR) && out.data == 0, "flags %x data %ld", out.flags, (long)out.data); add(7, EVFILT_USER, EV_DELETE, 0, 0);
    add(1, EVFILT_USER, EV_ADD | EV_CLEAR, 0, 0); EQ("kq/USER-quiet", next(0), 0); add(1, EVFILT_USER, 0, NOTE_TRIGGER | NOTE_FFCOPY | 0x55, 0); EQ("kq/USER", next(200), 1); EQ("kq/USER-fflags", ev.fflags & NOTE_FFLAGSMASK, 0x55); EQ("kq/USER-once", next(0), 0);
    add(2, EVFILT_USER, EV_ADD | EV_ONESHOT, 0, 0); add(2, EVFILT_USER, 0, NOTE_TRIGGER, 0); next(200); FAILS("kq/ONESHOT-is-gone", add(2, EVFILT_USER, EV_DELETE, 0, 0), ENOENT);
    add(3, EVFILT_USER, EV_ADD | EV_DISPATCH, 0, 0); add(3, EVFILT_USER, 0, NOTE_TRIGGER, 0); next(200); add(3, EVFILT_USER, 0, NOTE_TRIGGER, 0); EQ("kq/DISPATCH-disables", next(20), 0); add(3, EVFILT_USER, EV_ENABLE, 0, 0); EQ("kq/ENABLE-after-a-trigger", next(200), 1); add(3, EVFILT_USER, EV_ENABLE, NOTE_TRIGGER, 0); EQ("kq/ENABLE-with-a-trigger", next(200), 1);  // XNU kern_event.c filt_usertouch, knote_enable
    add(3, EVFILT_USER, EV_DELETE, 0, 0);
    // timers
    t0 = seconds(); add(1, EVFILT_TIMER, EV_ADD | EV_ONESHOT, 0, 40); EQ("kq/TIMER", next(1000), 1); CHECK("kq/TIMER-ms", seconds() - t0 > .035 && seconds() - t0 < .5, "%.3f s", seconds() - t0); EQ("kq/TIMER-data", ev.data, 1);
    t0 = seconds(); add(1, EVFILT_TIMER, EV_ADD | EV_ONESHOT, NOTE_USECONDS, 30000); next(1000); CHECK("kq/TIMER-us", seconds() - t0 > .025 && seconds() - t0 < .5, "%.3f s", seconds() - t0);
    add(1, EVFILT_TIMER, EV_ADD, 0, 5); nap(60); next(100); CHECK("kq/TIMER-counts", ev.data >= 5 && ev.data <= 40, "%ld times in 60 ms, 5 ms each", (long)ev.data); add(1, EVFILT_TIMER, EV_DELETE, 0, 0);
    struct timeval now; gettimeofday(&now, 0); t0 = seconds(); add(1, EVFILT_TIMER, EV_ADD | EV_ONESHOT, NOTE_ABSOLUTE | NOTE_SECONDS, now.tv_sec - 5); EQ("kq/TIMER-in-the-past", next(300), 1);
    // signals: counted even when ignored
    signal(SIGUSR1, SIG_IGN); add(SIGUSR1, EVFILT_SIGNAL, EV_ADD, 0, 0); kill(getpid(), SIGUSR1); kill(getpid(), SIGUSR1); nap(20); EQ("kq/SIGNAL", next(300), 1); EQ("kq/SIGNAL-ident", ev.ident, SIGUSR1); add(SIGUSR1, EVFILT_SIGNAL, EV_DELETE, 0, 0);
    EQ("kq/not-inherited", child(kq_inherit), 1 << 8);  // "The queue is not inherited by a child created with fork(2)"
    struct pollfd pf = {kq, POLLIN}; EQ("kq/poll-quiet", poll(&pf, 1, 0), 0); add(9, EVFILT_USER, EV_ADD, NOTE_TRIGGER, 0); add(9, EVFILT_USER, 0, NOTE_TRIGGER, 0); EQ("kq/poll-ready", poll(&pf, 1, 200), 1); add(9, EVFILT_USER, EV_DELETE, 0, 0);
}
static void g_kqvnode(void) {
    kq = kqueue(); int f = file("watch", "12345"), all = NOTE_DELETE | NOTE_WRITE | NOTE_EXTEND | NOTE_ATTRIB | NOTE_LINK | NOTE_RENAME | NOTE_FUNLOCK; int e = open(path("watch"), O_EVTONLY);
    WORKS("vnode/add", add(e, EVFILT_VNODE, EV_ADD | EV_CLEAR, all, 0)); EQ("vnode/quiet", next(20), 0);
    pwrite(f, "x", 1, 0); next(500); EQ("vnode/WRITE", ev.fflags & NOTE_WRITE, NOTE_WRITE); pwrite(f, "x", 1, 50); next(500); EQ("vnode/EXTEND", ev.fflags & NOTE_EXTEND, NOTE_EXTEND);
    fchmod(f, 0600); next(500); EQ("vnode/ATTRIB", ev.fflags & NOTE_ATTRIB, NOTE_ATTRIB); link(path("watch"), path("w2")); next(500); EQ("vnode/LINK", ev.fflags & NOTE_LINK, NOTE_LINK); rename(path("watch"), path("w3")); next(500); EQ("vnode/RENAME", ev.fflags & NOTE_RENAME, NOTE_RENAME);
    while (next(20) == 1); flock(f, LOCK_EX); while (next(20) == 1); flock(f, LOCK_UN); next(300); EQ("vnode/FUNLOCK", ev.fflags & NOTE_FUNLOCK, NOTE_FUNLOCK);  // sys/event.h: "vnode was unlocked by flock(2)"
    unlink(path("w2")); unlink(path("w3")); int got = 0; while (next(200) == 1) got |= ev.fflags; EQ("vnode/DELETE", got & NOTE_DELETE, NOTE_DELETE);
    int d = open(T, O_EVTONLY); add(d, EVFILT_VNODE, EV_ADD | EV_CLEAR, NOTE_WRITE, 0); close(file("newone", "")); EQ("vnode/folder-WRITE", next(500), 1);
}
static void g_kqproc(void) {
    kq = kqueue(); int go[2]; char c; FAILS("proc/nobody", add(99999, EVFILT_PROC, EV_ADD, NOTE_EXIT, 0), ESRCH); pipe(go); fflush(stdout);
    pid_t p = fork(); if (!p) { read(go[0], &c, 1); _exit(7); }
    WORKS("proc/add", add(p, EVFILT_PROC, EV_ADD, NOTE_EXIT | NOTE_EXITSTATUS, 0)); write(go[1], "x", 1); EQ("proc/EXIT", next(3000), 1); EQ("proc/EXIT-note", ev.fflags & NOTE_EXIT, NOTE_EXIT); EQ("proc/EXITSTATUS-note", ev.fflags & NOTE_EXITSTATUS, NOTE_EXITSTATUS); EQ("proc/EXITSTATUS", WEXITSTATUS(ev.data), 7); waitpid(p, 0, 0); EQ("proc/EXIT-once", next(20), 0);
    fflush(stdout); p = fork(); if (!p) { read(go[0], &c, 1); if (!fork()) _exit(0); wait(0); read(go[0], &c, 1); execl("/bin/sh", "sh", "-c", "exit 3", NULL); _exit(9); }
    add(p, EVFILT_PROC, EV_ADD | EV_CLEAR, NOTE_FORK | NOTE_EXEC | NOTE_EXIT, 0); write(go[1], "x", 1); next(3000); EQ("proc/FORK", ev.fflags & NOTE_FORK, NOTE_FORK); write(go[1], "x", 1); next(3000); EQ("proc/EXEC", ev.fflags & NOTE_EXEC, NOTE_EXEC); int got = 0; for (int i = 0; i < 3 && !(got & NOTE_EXIT); i++) { next(3000); got |= ev.fflags; } EQ("proc/EXIT-after-exec", got & NOTE_EXIT, NOTE_EXIT); waitpid(p, 0, 0);
    fflush(stdout); p = fork(); if (!p) { signal(SIGUSR2, SIG_IGN); write(go[1], "r", 1); for (;;) pause(); } read(go[0], &c, 1);
    add(p, EVFILT_PROC, EV_ADD, NOTE_SIGNAL, 0); kill(p, SIGUSR2); int r = next(300); CHECK("proc/SIGNAL", r == 1 && ev.fflags & NOTE_SIGNAL, "%d events, fflags %x", r, ev.fflags);  // XNU kern_event.c filt_proc
    kill(p, SIGKILL); waitpid(p, 0, 0);
}

// ------------------------------------------------------------------------------------------------ signals, processes, limits

static siginfo_t info; static void *altsp; static int altflags;
static void withinfo(int s, siginfo_t *i, void *u) { info = *i; hits++; stack_t k; sigaltstack(0, &k); altflags = k.ss_flags; altsp = (void *)&k; }
static void *sleeper(void *x) { hits = 0; pause(); return (void *)(long)hits; }
static void g_signal(void) {
    struct sigaction a = {.sa_sigaction = withinfo, .sa_flags = SA_SIGINFO | SA_ONSTACK}, o; sigset_t s, old, pend; static char alt[65536];
    FAILS("signal/altstack-small", sigaltstack(&(stack_t){alt, 100, 0}, 0), ENOMEM); FAILS("signal/altstack-flags", sigaltstack(&(stack_t){alt, sizeof alt, 0x55}, 0), EINVAL);  // man sigaltstack(2)
    WORKS("signal/altstack", sigaltstack(&(stack_t){alt, sizeof alt, 0}, 0)); sigaction(SIGUSR1, &a, 0); hits = 0; kill(getpid(), SIGUSR1); EQ("signal/delivered-before-kill-returns", hits, 1);  // POSIX
    EQ("signal/si_signo", info.si_signo, 30); EQ("signal/si_pid", info.si_pid, getpid()); EQ("signal/si_uid", info.si_uid, getuid()); note("signal/si_code", "0x%x", info.si_code);
    CHECK("signal/on-the-other-stack", (char *)altsp >= alt && (char *)altsp < alt + sizeof alt, "%p, the stack is at %p", altsp, alt); EQ("signal/SS_ONSTACK", altflags & SS_ONSTACK, SS_ONSTACK);
    sigaction(SIGUSR1, 0, &o); EQ("signal/sigaction-reads-back", o.sa_sigaction == withinfo && (o.sa_flags & (SA_SIGINFO | SA_ONSTACK)) == (SA_SIGINFO | SA_ONSTACK), 1);
    FAILS("signal/SIGKILL-stays", sigaction(SIGKILL, &a, 0), EINVAL); FAILS("signal/number", sigaction(99, &a, 0), EINVAL);
    sigemptyset(&s); sigaddset(&s, SIGUSR1); sigprocmask(SIG_BLOCK, &s, &old); hits = 0; kill(getpid(), SIGUSR1); EQ("signal/blocked", hits, 0); sigpending(&pend); EQ("signal/pending", sigismember(&pend, SIGUSR1), 1); sigprocmask(SIG_SETMASK, &old, 0); EQ("signal/unblocked", hits, 1);
    sigprocmask(SIG_BLOCK, &s, 0); kill(getpid(), SIGUSR1); int n = 0; EQ("signal/sigwait", sigwait(&s, &n), 0); EQ("signal/sigwait-number", n, SIGUSR1); sigprocmask(SIG_SETMASK, &old, 0);
    a.sa_flags = SA_SIGINFO | SA_RESETHAND; sigaction(SIGUSR2, &a, 0); raise(SIGUSR2); sigaction(SIGUSR2, 0, &o); EQ("signal/RESETHAND", o.sa_handler == SIG_DFL, 1);
    raise(SIGINFO); raise(SIGURG); raise(SIGWINCH); raise(SIGIO); ok_("signal/ignored-by-default");  // man signal(3): discarded
    signal(SIGALRM, hit); siginterrupt(SIGALRM, 1); struct itimerval it = {{0, 0}, {0, 30000}}, io; setitimer(ITIMER_REAL, &it, 0); getitimer(ITIMER_REAL, &io); CHECK("signal/getitimer", io.it_value.tv_usec > 0 && io.it_value.tv_usec <= 30000, "%d", io.it_value.tv_usec);
    struct timespec rem = {0}; errno = 0; int r = nanosleep(&(struct timespec){1, 0}, &rem), e = errno; CHECK("signal/nanosleep-interrupted", r == -1 && e == EINTR && (rem.tv_nsec > 0 || rem.tv_sec > 0), "%d errno %d rest %ld.%09ld", r, e, rem.tv_sec, rem.tv_nsec);
    int p[2]; pipe(p); char c; setitimer(ITIMER_REAL, &it, 0); FAILS("signal/read-interrupted", read(p[0], &c, 1), EINTR);
    alarm(100); EQ("signal/alarm-rest", alarm(0) > 98, 1); setitimer(ITIMER_REAL, &it, 0); sigemptyset(&s); FAILS("signal/sigsuspend", sigsuspend(&s), EINTR);
    signal(SIGUSR2, hit); siginterrupt(SIGUSR2, 1); pthread_t t; pthread_create(&t, 0, sleeper, 0); nap(50); pthread_kill(t, SIGUSR2); void *got = 0; pthread_join(t, &got); EQ("signal/pthread_kill", (long)got, 1);
}

static void x7(void) { _exit(7); } static void xusr1(void) { signal(SIGUSR1, SIG_DFL); raise(SIGUSR1); } static void xabort(void) { struct rlimit l = {0, 0}; setrlimit(RLIMIT_CORE, &l); abort(); }
static void x64mb(void) { volatile char *p = malloc(64 << 20); for (int i = 0; i < 64 << 20; i += 4096) p[i] = 1; _exit(0); }
static pid_t start(void (*f)(void)) { fflush(stdout); pid_t p = fork(); if (!p) { alarm(10); f(); _exit(0); } return p; }
static void forever(void) { for (;;) pause(); }
static void g_wait(void) {  // POSIX wait(), waitid(); sys/signal.h for the numbers
    int s; siginfo_t i; struct rusage ru; s = child(x7); CHECK("wait/exit", WIFEXITED(s) && WEXITSTATUS(s) == 7, "0x%x", s); s = child(xusr1); CHECK("wait/killed-by-USR1", WIFSIGNALED(s) && WTERMSIG(s) == 30, "0x%x", s); s = child(xabort); CHECK("wait/abort", WIFSIGNALED(s) && WTERMSIG(s) == 6, "0x%x", s);
    pid_t p = start(x7); memset(&i, 0, sizeof i); WORKS("wait/waitid-NOWAIT", waitid(P_PID, p, &i, WEXITED | WNOWAIT)); CHECK("wait/waitid", i.si_pid == p && i.si_code == CLD_EXITED && i.si_status == 7 && i.si_signo == SIGCHLD, "pid %d code %d status %d signo %d", i.si_pid, i.si_code, i.si_status, i.si_signo); EQ("wait/still-there", waitpid(p, &s, 0), p); FAILS("wait/nobody", waitpid(p, &s, 0), ECHILD);
    p = start(xusr1); memset(&i, 0, sizeof i); waitid(P_PID, p, &i, WEXITED); CHECK("wait/waitid-killed", i.si_code == CLD_KILLED && i.si_status == SIGUSR1, "code %d status %d, right: %d, %d", i.si_code, i.si_status, CLD_KILLED, SIGUSR1);  // XNU kern_exit.c: WTERMSIG
    p = start(forever); EQ("wait/NOHANG", waitpid(p, &s, WNOHANG), 0); kill(p, SIGSTOP); waitpid(p, &s, WUNTRACED); CHECK("wait/stopped", WIFSTOPPED(s) && WSTOPSIG(s) == 17, "0x%x", s); kill(p, SIGCONT); EQ("wait/continued", waitpid(p, &s, WCONTINUED), p); CHECK("wait/WIFCONTINUED", WIFCONTINUED(s), "0x%x", s);
    kill(p, SIGSTOP); memset(&i, 0, sizeof i); waitid(P_PID, p, &i, WSTOPPED); CHECK("wait/waitid-stopped", i.si_code == CLD_STOPPED && i.si_status == SIGSTOP, "code %d status %d", i.si_code, i.si_status); kill(p, SIGKILL); waitpid(p, &s, 0); EQ("wait/SIGKILL", WTERMSIG(s), 9);
    p = start(x64mb); wait4(p, &s, 0, &ru); CHECK("wait/ru_maxrss-in-bytes", ru.ru_maxrss >= 64 << 20, "%ld after 64 MB were used, right: 67108864 or more", ru.ru_maxrss);  // man getrusage(2): "in bytes"
    signal(SIGCHLD, SIG_IGN); p = start(x7); FAILS("wait/SIGCHLD-ignored", waitpid(p, &s, 0), ECHILD); signal(SIGCHLD, SIG_DFL);  // POSIX
}

static void g_limits(void) {
    struct rlimit l, o; struct rusage ru; char b[300];
    getrlimit(RLIMIT_NOFILE, &o); l = o; l.rlim_cur = 64; WORKS("limit/NOFILE", setrlimit(RLIMIT_NOFILE, &l)); int n = 0, fd = -1; while (n < 100 && (fd = dup(0)) >= 0) n++; CHECK("limit/EMFILE", fd < 0 && errno == EMFILE, "%d more, errno %d", n, errno); EQ("limit/getdtablesize", getdtablesize(), 64); for (int i = 3; i < 64; i++) close(i); setrlimit(RLIMIT_NOFILE, &o);
    l.rlim_cur = 10; l.rlim_max = 5; FAILS("limit/soft-above-hard", setrlimit(RLIMIT_CORE, &l), EINVAL); FAILS("limit/unknown", getrlimit(99, &l), EINVAL);
    getrlimit(RLIMIT_FSIZE, &o); l = o; l.rlim_cur = 1000; fflush(stdout); setrlimit(RLIMIT_FSIZE, &l); signal(SIGXFSZ, hit); hits = 0; fd = file("big", ""); memset(b, 0, 300); lseek(fd, 1000, 0); long wr = write(fd, b, 300); int we = errno, wh = hits; setrlimit(RLIMIT_FSIZE, &o); CHECK("limit/FSIZE", wr == -1 && we == EFBIG && wh == 1, "returned %ld errno %d, %d signals", wr, we, wh);
    volatile char *p = malloc(64 << 20); for (int i = 0; i < 64 << 20; i += 4096) p[i] = 1; getrusage(RUSAGE_SELF, &ru); CHECK("limit/ru_maxrss-in-bytes", ru.ru_maxrss >= 64 << 20, "%ld with 64 MB in use, right: 67108864 or more", ru.ru_maxrss);  // man getrusage(2)
    double t0 = seconds(); while (seconds() - t0 < .15); getrusage(RUSAGE_SELF, &ru); CHECK("limit/ru_utime", ru.ru_utime.tv_sec * 1e6 + ru.ru_utime.tv_usec > 80000, "%ld us after 150 ms of work", (long)ru.ru_utime.tv_usec);
    // man getpriority(2): -20 to 20, 0 is the default
    errno = 0; int was = getpriority(PRIO_PROCESS, 0); CHECK("nice/default", was == 0 && !errno, "%d errno %d, right: 0", was, errno); WORKS("nice/set", setpriority(PRIO_PROCESS, 0, 5)); EQ("nice/reads-back", getpriority(PRIO_PROCESS, 0), 5); EQ("nice/nice(2)", nice(2), 7); FAILS("nice/nobody", getpriority(PRIO_PROCESS, 99999), ESRCH);
    WORKS("nice/DARWIN_THREAD", getpriority(PRIO_DARWIN_THREAD, 0)); WORKS("nice/DARWIN_PROCESS", setpriority(PRIO_DARWIN_PROCESS, 0, PRIO_DARWIN_BG)); WORKS("nice/DARWIN_BG-thread", setpriority(PRIO_DARWIN_THREAD, 0, PRIO_DARWIN_BG));  // sys/resource.h; man setpriority(2)
    WORKS("random/256", getentropy(b, 256)); int r = getentropy(b, 257); CHECK("random/257", r == -1, "returned %d, right: -1 (man getentropy(2): 256 at most)", r);
    setenv("USER", "nobody-of-this-name", 1); char *who = getlogin(); CHECK("login/not-from-the-environment", !who || strcmp(who, "nobody-of-this-name"), "getlogin() is $USER: '%s'", who);  // man getlogin(2)
    int f = file("guard", "x"); uint64_t g1 = 0x1111, g2 = 0x2222, g3 = 0x3333; WORKS("guard/set", change_fdguard_np(f, 0, 0, &g1, 3, 0)); FAILS("guard/wrong-guard", change_fdguard_np(f, &g2, 3, &g3, 3, 0), EPERM);  // XNU kern_guarded.c
}

static void g_spawn(void) {  // man posix_spawn(2) and its attributes; this program is started again as "contract spawned WHAT"
    pid_t p; int s; char *no[] = {"x", 0}; EQ("spawn/missing", posix_spawn(&p, path("none"), 0, 0, no, environ), ENOENT);
    char *a[] = {self, "spawned", "what", 0}; posix_spawnattr_t at; posix_spawn_file_actions_t fa; int out[2]; char b[600] = ""; pipe(out); posix_spawnattr_init(&at); posix_spawn_file_actions_init(&fa);
    sigset_t m, d; sigemptyset(&m); sigaddset(&m, SIGUSR2); sigemptyset(&d); sigaddset(&d, SIGUSR1); signal(SIGUSR1, SIG_IGN); posix_spawnattr_setsigmask(&at, &m); posix_spawnattr_setsigdefault(&at, &d); posix_spawnattr_setpgroup(&at, 0); posix_spawnattr_setflags(&at, POSIX_SPAWN_SETSIGMASK | POSIX_SPAWN_SETSIGDEF | POSIX_SPAWN_SETPGROUP | POSIX_SPAWN_CLOEXEC_DEFAULT);
    int leak = open(path("."), O_RDONLY); fcntl(leak, F_DUPFD, 50); posix_spawn_file_actions_adddup2(&fa, out[1], 1); posix_spawn_file_actions_addopen(&fa, 0, "/dev/null", O_RDONLY, 0); posix_spawn_file_actions_adddup2(&fa, 2, 2); mkdir(path("cwd"), 0755); posix_spawn_file_actions_addchdir_np(&fa, path("cwd"));
    int r = posix_spawn(&p, self, &fa, &at, a, environ); close(out[1]); EQ("spawn/start", r, 0); if (r) return; size_t n = 0; for (ssize_t k; n < sizeof b - 1 && (k = read(out[0], b + n, sizeof b - 1 - n)) > 0;) n += k; waitpid(p, &s, 0); EQ("spawn/status", s, 5 << 8);
    CHECK("spawn/SETPGROUP", strstr(b, "leader=1"), "%s", b); CHECK("spawn/SETSIGMASK", strstr(b, "blocked=1"), "%s", b); CHECK("spawn/SETSIGDEF", strstr(b, "default=1"), "%s", b); CHECK("spawn/CLOEXEC_DEFAULT", strstr(b, "fd50=0"), "%s", b); CHECK("spawn/chdir", strstr(b, "/cwd"), "%s", b);
    a[2] = "quick"; posix_spawnattr_setflags(&at, POSIX_SPAWN_START_SUSPENDED); posix_spawn(&p, self, 0, &at, a, environ); nap(300); EQ("spawn/START_SUSPENDED", waitpid(p, &s, WNOHANG), 0); kill(p, SIGCONT); EQ("spawn/SIGCONT-starts-it", waitpid(p, &s, 0), p); EQ("spawn/then-it-ends", s, 5 << 8);
    posix_spawnattr_setflags(&at, POSIX_SPAWN_SETSID); posix_spawn(&p, self, 0, &at, a, environ); waitpid(p, &s, 0); EQ("spawn/SETSID", s, 6 << 8);
}
static int spawned(const char *what) {
    if (!strcmp(what, "quick")) return getsid(0) == getpid() ? 6 : 5;
    sigset_t m; sigprocmask(0, 0, &m); struct sigaction a; sigaction(SIGUSR1, 0, &a); char d[PATH_MAX] = ""; getcwd(d, sizeof d);
    printf("leader=%d blocked=%d default=%d fd50=%d cwd=%s", getpgrp() == getpid(), sigismember(&m, SIGUSR2), a.sa_handler == SIG_DFL, fcntl(50, F_GETFD) >= 0, d); fflush(stdout); return 5;
}

static int shmid; static void shmchild(void) { char *p = shmat(shmid, 0, 0); if (p != (void *)-1) strcpy(p, "from the child"); }
static void g_sysv(void) {  // POSIX XSI; man shmget(2), semget(2), msgget(2)
    errno = 0; shmid = shmget(IPC_PRIVATE, 8192, IPC_CREAT | 0600); CHECK("sysv/shmget", shmid >= 0, "%d errno %d (%s)", shmid, errno, strerror(errno));
    if (shmid >= 0) { char *p = shmat(shmid, 0, 0); CHECK("sysv/shmat", p != (void *)-1, "errno %d", errno); child(shmchild); CHECK("sysv/shared", p != (void *)-1 && !strcmp(p, "from the child"), "'%.20s'", p); struct shmid_ds d; WORKS("sysv/shmctl", shmctl(shmid, IPC_STAT, &d)); EQ("sysv/shm_segsz", d.shm_segsz, 8192); WORKS("sysv/shmdt", shmdt(p)); shmctl(shmid, IPC_RMID, 0); }
    int s = semget(IPC_PRIVATE, 2, IPC_CREAT | 0600); CHECK("sysv/semget", s >= 0, "errno %d", errno); union semun u = {.val = 3}; WORKS("sysv/SETVAL", semctl(s, 1, SETVAL, u)); EQ("sysv/GETVAL", semctl(s, 1, GETVAL), 3); struct sembuf o = {1, -2, 0}; WORKS("sysv/semop", semop(s, &o, 1)); EQ("sysv/after-semop", semctl(s, 1, GETVAL), 1); o.sem_flg = IPC_NOWAIT; FAILS("sysv/NOWAIT", semop(s, &o, 1), EAGAIN); semctl(s, 0, IPC_RMID);
    errno = 0; int q = msgget(IPC_PRIVATE, IPC_CREAT | 0600); CHECK("sysv/msgget", q >= 0, "%d errno %d (%s)", q, errno, strerror(errno)); if (q >= 0) msgctl(q, IPC_RMID, 0);
    // POSIX: shm_open, sem_open
    char name[40]; snprintf(name, 40, "/ct%d", getpid()); int f = shm_open(name, O_RDWR | O_CREAT | O_EXCL, 0600); CHECK("posix/shm_open", f >= 0, "errno %d", errno); WORKS("posix/ftruncate", ftruncate(f, PAGE)); char *p = mmap(0, PAGE, 3, MAP_SHARED, f, 0), *r = mmap(0, PAGE, 3, MAP_SHARED, shm_open(name, O_RDWR), 0); if (p != MAP_FAILED && r != MAP_FAILED) { p[5] = 9; EQ("posix/shm-shared", r[5], 9); } FAILS("posix/shm-EXCL", shm_open(name, O_RDWR | O_CREAT | O_EXCL, 0600), EEXIST); WORKS("posix/shm_unlink", shm_unlink(name)); FAILS("posix/shm-gone", shm_open(name, O_RDWR), ENOENT);
    sem_t *e = sem_open(name, O_CREAT | O_EXCL, 0600, 1); CHECK("posix/sem_open", e != SEM_FAILED, "errno %d", errno); if (e != SEM_FAILED) { WORKS("posix/sem_wait", sem_wait(e)); FAILS("posix/sem_trywait", sem_trywait(e), EAGAIN); sem_post(e); WORKS("posix/sem_trywait-after-post", sem_trywait(e)); sem_unlink(name); }
}

// ------------------------------------------------------------------------------------------------ what the system says about itself

static void setncpu(void) { int v = 1; _exit(sysctlbyname("hw.ncpu", 0, 0, &v, 4) ? errno : 0); }
static void g_sysctl(void) {  // man sysctl(3), sys/sysctl.h; XNU kern_mib.c, kern_sysctl.c
#define NUM(n) ({ uint64_t v_ = 0; size_t l_ = 8; errno = 0; sysctlbyname(n, &v_, &l_, 0, 0) ? -errno : (long long)v_; })
    char b[4096]; size_t n; int v; struct utsname u; uname(&u); long long mem = NUM("hw.memsize"), cpus = NUM("hw.ncpu");
    CHECK("sysctl/hw.ncpu", cpus > 0 && cpus == sysconf(_SC_NPROCESSORS_CONF), "%lld", cpus); CHECK("sysctl/hw.memsize", mem > 1 << 28, "%lld", mem); EQ("sysctl/hw.pagesize", NUM("hw.pagesize"), vm_page_size); EQ("sysctl/hw.logicalcpu", NUM("hw.logicalcpu"), NUM("hw.activecpu")); CHECK("sysctl/hw.physicalcpu", NUM("hw.physicalcpu") > 0 && NUM("hw.physicalcpu") <= NUM("hw.logicalcpu"), "%lld", NUM("hw.physicalcpu"));
    EQ("sysctl/hw.byteorder", NUM("hw.byteorder"), 1234); v = 0; n = 4; sysctl((int[]){CTL_HW, HW_BYTEORDER}, 2, &v, &n, 0, 0); EQ("sysctl/HW_BYTEORDER", v, 1234); CHECK("sysctl/hw.tbfrequency", NUM("hw.tbfrequency") > 0, "%lld", NUM("hw.tbfrequency")); CHECK("sysctl/hw.usermem", NUM("hw.usermem") > 0, "%lld", NUM("hw.usermem")); CHECK("sysctl/hw.cachelinesize", NUM("hw.cachelinesize") == 64 || NUM("hw.cachelinesize") == 128, "%lld", NUM("hw.cachelinesize"));
    n = sizeof b; sysctlbyname("kern.ostype", b, &n, 0, 0); CHECK("sysctl/kern.ostype", !strcmp(b, "Darwin") && n == 7, "'%s' %zu", b, n); n = sizeof b; sysctl((int[]){CTL_KERN, KERN_OSRELEASE}, 2, b, &n, 0, 0); CHECK("sysctl/KERN_OSRELEASE", !strcmp(b, u.release), "'%s', uname: '%s'", b, u.release);
    struct timeval bt = {0}; n = sizeof bt; sysctlbyname("kern.boottime", &bt, &n, 0, 0); CHECK("sysctl/kern.boottime", bt.tv_sec > 0 && bt.tv_sec <= time(0), "%ld", (long)bt.tv_sec);
    struct clockinfo ci = {0}; n = sizeof ci; sysctl((int[]){CTL_KERN, KERN_CLOCKRATE}, 2, &ci, &n, 0, 0); EQ("sysctl/KERN_CLOCKRATE-hz", ci.hz, 100); EQ("sysctl/kern.ngroups", NUM("kern.ngroups"), 16); CHECK("sysctl/kern.posix1version", NUM("kern.posix1version") >= 200112, "%lld", NUM("kern.posix1version")); CHECK("sysctl/kern.ipc.somaxconn", NUM("kern.ipc.somaxconn") >= 128, "%lld", NUM("kern.ipc.somaxconn")); CHECK("sysctl/kern.ipc.maxsockbuf", NUM("kern.ipc.maxsockbuf") > 0, "%lld", NUM("kern.ipc.maxsockbuf"));
    EQ("sysctl/kern.argmax", NUM("kern.argmax"), 1048576); CHECK("sysctl/kern.maxfiles", NUM("kern.maxfiles") > 1000, "%lld", NUM("kern.maxfiles"));
    n = sizeof b; FAILS("sysctl/unknown", sysctlbyname("kern.nothing_like_it", b, &n, 0, 0), ENOENT); n = 2; FAILS("sysctl/too-small", sysctlbyname("kern.ostype", b, &n, 0, 0), ENOMEM); n = 0; sysctlbyname("kern.ostype", 0, &n, 0, 0); EQ("sysctl/size", n, 7); v = child(setncpu); CHECK("sysctl/read-only", v == EPERM << 8, "setting hw.ncpu: %s %d, right: errno 1 (EPERM)", WIFSIGNALED(v) ? "the program dies of signal" : "errno", WIFSIGNALED(v) ? WTERMSIG(v) : WEXITSTATUS(v));
    struct kinfo_proc kp; n = sizeof kp; memset(&kp, 0, n); sysctl((int[]){CTL_KERN, KERN_PROC, KERN_PROC_PID, getpid()}, 4, &kp, &n, 0, 0); CHECK("sysctl/KERN_PROC_PID", kp.kp_proc.p_pid == getpid() && kp.kp_eproc.e_ppid == getppid() && strlen(kp.kp_proc.p_comm) && strstr(self, kp.kp_proc.p_comm), "pid %d ppid %d '%s'", kp.kp_proc.p_pid, kp.kp_eproc.e_ppid, kp.kp_proc.p_comm); EQ("sysctl/KERN_PROC-uid", kp.kp_eproc.e_ucred.cr_uid, geteuid());
    static char args[1 << 20]; n = sizeof args; WORKS("sysctl/PROCARGS2", sysctl((int[]){CTL_KERN, KERN_PROCARGS2, getpid()}, 3, args, &n, 0, 0)); CHECK("sysctl/PROCARGS2-argc", *(int *)args >= 1 && strstr(args + 4, strrchr(self, '/') + 1), "argc %d '%.60s'", *(int *)args, args + 4);
    struct xsw_usage sw; n = sizeof sw; WORKS("sysctl/vm.swapusage", sysctlbyname("vm.swapusage", &sw, &n, 0, 0)); int mib[8]; n = 8; WORKS("sysctl/nametomib", sysctlnametomib("hw.memsize", mib, &n)); uint64_t m2 = 0; size_t l2 = 8; sysctl(mib, n, &m2, &l2, 0, 0); EQ("sysctl/mib-gives-the-same", m2, mem);
#define SAY(n) note("sysctl/" n, "%lld", NUM(n))
    SAY("machdep.tsc.frequency"); SAY("hw.cpufrequency"); SAY("vm.page_free_count"); SAY("kern.hv_vmm_present"); SAY("hw.nperflevels"); SAY("sysctl.proc_translated"); SAY("kern.sleeptime"); SAY("vm.memory_pressure");
}

static volatile int spin; static void *spinner(void *x) { while (spin); return 0; } static void *waiter(void *x) { while (spin) usleep(200000); return 0; }
static void g_task(void) {  // mach/task_info.h, mach/thread_info.h, mach/thread_policy.h; XNU osfmk/kern/task.c, thread.c, thread_policy.c, host.c
    task_t t = mach_task_self(); mach_task_basic_info_data_t i, j; mach_msg_type_number_t n = MACH_TASK_BASIC_INFO_COUNT; memset(&i, 0, sizeof i); KR("task/BASIC", task_info(t, MACH_TASK_BASIC_INFO, (task_info_t)&i, &n), 0);
    volatile char *p = malloc(32 << 20); for (int k = 0; k < 32 << 20; k += 4096) p[k] = 1; n = MACH_TASK_BASIC_INFO_COUNT; memset(&j, 0, sizeof j); task_info(t, MACH_TASK_BASIC_INFO, (task_info_t)&j, &n); CHECK("task/resident-grows", j.resident_size >= i.resident_size + (24 << 20), "from %llu to %llu with 32 MB more", i.resident_size, j.resident_size); CHECK("task/resident_max", j.resident_size_max >= j.resident_size, "resident_size_max %llu, resident_size %llu", j.resident_size_max, j.resident_size); EQ("task/policy", j.policy, POLICY_TIMESHARE); EQ("task/suspend_count", j.suspend_count, 0); CHECK("task/virtual", j.virtual_size >= j.resident_size, "%llu", j.virtual_size);
    task_vm_info_data_t v; memset(&v, 0, sizeof v); n = TASK_VM_INFO_COUNT; KR("task/VM", task_info(t, TASK_VM_INFO, (task_info_t)&v, &n), 0); CHECK("task/footprint", v.phys_footprint >= 32 << 20 && v.phys_footprint < 4ull << 30, "%llu", v.phys_footprint); CHECK("task/VM-addresses", v.max_address > v.min_address, "min 0x%llx max 0x%llx", v.min_address, v.max_address); CHECK("task/VM-region_count", v.region_count > 0, "%d", v.region_count);
    n = 1; KR("task/short-buffer", task_info(t, MACH_TASK_BASIC_INFO, (task_info_t)&j, &n), KERN_INVALID_ARGUMENT); n = 100; int big[100]; KR("task/unknown", task_info(t, 9999, big, &n), KERN_INVALID_ARGUMENT); task_absolutetime_info_data_t ab; n = TASK_ABSOLUTETIME_INFO_COUNT; KR("task/ABSOLUTETIME", task_info(t, TASK_ABSOLUTETIME_INFO, (task_info_t)&ab, &n), 0);
    task_events_info_data_t te; n = TASK_EVENTS_INFO_COUNT; KR("task/EVENTS", task_info(t, TASK_EVENTS_INFO, (task_info_t)&te, &n), 0); CHECK("task/EVENTS-faults", te.faults > 0, "%d", te.faults);
    // threads
    thread_act_array_t th; mach_msg_type_number_t c0, c1; task_threads(t, &th, &c0); spin = 1; pthread_t a, b; pthread_create(&a, 0, spinner, 0); pthread_create(&b, 0, waiter, 0); nap(300); task_threads(t, &th, &c1); EQ("thread/count", c1, c0 + 2);
    thread_t ta = pthread_mach_thread_np(a), tb = pthread_mach_thread_np(b); thread_basic_info_data_t bi; n = THREAD_BASIC_INFO_COUNT; KR("thread/BASIC", thread_info(ta, THREAD_BASIC_INFO, (thread_info_t)&bi, &n), 0); CHECK("thread/user_time", bi.user_time.seconds * 1e6 + bi.user_time.microseconds > 50000, "%d.%06d s after 300 ms of work", bi.user_time.seconds, bi.user_time.microseconds); EQ("thread/busy-is-running", bi.run_state, TH_STATE_RUNNING); CHECK("thread/cpu_usage", bi.cpu_usage > 0, "%d for a busy thread, right: more than 0 (%d is all of a processor)", bi.cpu_usage, TH_USAGE_SCALE); EQ("thread/policy", bi.policy, POLICY_TIMESHARE);
    n = THREAD_BASIC_INFO_COUNT; thread_info(tb, THREAD_BASIC_INFO, (thread_info_t)&bi, &n); EQ("thread/sleeper-is-waiting", bi.run_state, TH_STATE_WAITING); thread_identifier_info_data_t id; n = THREAD_IDENTIFIER_INFO_COUNT; thread_info(ta, THREAD_IDENTIFIER_INFO, (thread_info_t)&id, &n); uint64_t tid; pthread_threadid_np(a, &tid); EQ("thread/id", id.thread_id, tid);
    KR("thread/suspend", thread_suspend(ta), 0); n = THREAD_BASIC_INFO_COUNT; thread_info(ta, THREAD_BASIC_INFO, (thread_info_t)&bi, &n); EQ("thread/suspend_count", bi.suspend_count, 1); KR("thread/resume", thread_resume(ta), 0); KR("thread/resume-again", thread_resume(ta), KERN_FAILURE);
    // what is set can be read back, and what doesn't exist can't be set
    thread_precedence_policy_data_t pp = {13}; boolean_t def = 0; KR("policy/PRECEDENCE", thread_policy_set(ta, THREAD_PRECEDENCE_POLICY, (thread_policy_t)&pp, THREAD_PRECEDENCE_POLICY_COUNT), 0); pp.importance = 99; n = THREAD_PRECEDENCE_POLICY_COUNT; thread_policy_get(ta, THREAD_PRECEDENCE_POLICY, (thread_policy_t)&pp, &n, &def); EQ("policy/PRECEDENCE-reads-back", pp.importance, 13);
    mach_timebase_info_data_t tb_; mach_timebase_info(&tb_); uint32_t ms = 1000000ull * tb_.denom / tb_.numer; thread_time_constraint_policy_data_t tc = {ms * 10, ms * 2, ms * 5, 1}, tg = {0}; KR("policy/REALTIME", thread_policy_set(tb, THREAD_TIME_CONSTRAINT_POLICY, (thread_policy_t)&tc, THREAD_TIME_CONSTRAINT_POLICY_COUNT), 0); n = THREAD_TIME_CONSTRAINT_POLICY_COUNT; def = 0; thread_policy_get(tb, THREAD_TIME_CONSTRAINT_POLICY, (thread_policy_t)&tg, &n, &def); CHECK("policy/REALTIME-reads-back", !def && tg.computation == tc.computation && tg.constraint == tc.constraint && tg.period == tc.period, "default %d, period %u computation %u constraint %u, right: %u %u %u", def, tg.period, tg.computation, tg.constraint, tc.period, tc.computation, tc.constraint);
    KR("policy/unknown", thread_policy_set(ta, 9999, (thread_policy_t)&pp, 1), KERN_INVALID_ARGUMENT); tc.computation = 0; tc.constraint = 0; KR("policy/REALTIME-nonsense", thread_policy_set(tb, THREAD_TIME_CONSTRAINT_POLICY, (thread_policy_t)&tc, THREAD_TIME_CONSTRAINT_POLICY_COUNT), KERN_INVALID_ARGUMENT);
    struct sched_param sp = {45}; int po = 0; EQ("policy/pthread_setschedparam", pthread_setschedparam(a, SCHED_RR, &sp), 0); sp.sched_priority = 0; pthread_getschedparam(a, &po, &sp); CHECK("policy/pthread_getschedparam", po == SCHED_RR && sp.sched_priority == 45, "policy %d priority %d", po, sp.sched_priority);
    pthread_setname_np("a name that has more than fifteen characters"); thread_extended_info_data_t x; memset(&x, 0, sizeof x); n = THREAD_EXTENDED_INFO_COUNT; KR("thread/EXTENDED", thread_info(mach_thread_self(), THREAD_EXTENDED_INFO, (thread_info_t)&x, &n), 0); CHECK("thread/long-name", !strcmp(x.pth_name, "a name that has more than fifteen characters"), "'%s'", x.pth_name); spin = 0; pthread_join(a, 0); pthread_join(b, 0);
    // the machine
    vm_statistics64_data_t vs; n = HOST_VM_INFO64_COUNT; KR("host/VM", host_statistics64(mach_host_self(), HOST_VM_INFO64, (host_info64_t)&vs, &n), 0); CHECK("host/faults", vs.faults > 0 && vs.zero_fill_count > 0, "faults %llu, zero-filled %llu since the start", vs.faults, vs.zero_fill_count); CHECK("host/inactive", vs.inactive_count > 0, "0 inactive pages (%u active, %u free)", vs.active_count, vs.free_count); host_basic_info_data_t hb; n = HOST_BASIC_INFO_COUNT; host_info(mach_host_self(), HOST_BASIC_INFO, (host_info_t)&hb, &n); EQ("host/max_mem", hb.max_mem, NUM("hw.memsize"));
    host_cpu_load_info_data_t cl; n = HOST_CPU_LOAD_INFO_COUNT; KR("host/CPU", host_statistics(mach_host_self(), HOST_CPU_LOAD_INFO, (host_info_t)&cl, &n), 0); CHECK("host/CPU-ticks", cl.cpu_ticks[0] && cl.cpu_ticks[2], "user %u idle %u", cl.cpu_ticks[0], cl.cpu_ticks[2]);
    // libproc.h, sys/proc_info.h
    char pa[PROC_PIDPATHINFO_MAXSIZE] = ""; proc_pidpath(getpid(), pa, sizeof pa); CHECK("proc/pidpath", !strcmp(pa, self), "'%s', right: '%s'", pa, self); struct proc_taskinfo pt; EQ("proc/TASKINFO", proc_pidinfo(getpid(), PROC_PIDTASKINFO, 0, &pt, sizeof pt), sizeof pt); CHECK("proc/TASKINFO-resident", pt.pti_resident_size > 32 << 20 && pt.pti_threadnum >= 1, "%llu bytes, %d threads", pt.pti_resident_size, pt.pti_threadnum);
    struct rusage_info_v2 ri; memset(&ri, 0, sizeof ri); WORKS("proc/pid_rusage", proc_pid_rusage(getpid(), RUSAGE_INFO_V2, (rusage_info_t *)&ri)); CHECK("proc/pid_rusage-footprint", ri.ri_phys_footprint > 32 << 20, "%llu", ri.ri_phys_footprint); struct proc_bsdinfo pb; EQ("proc/BSDINFO", proc_pidinfo(getpid(), PROC_PIDTBSDINFO, 0, &pb, sizeof pb), sizeof pb); EQ("proc/BSDINFO-ppid", pb.pbi_ppid, getppid());
}

// ------------------------------------------------------------------------------------------------ Mach messages

typedef struct { mach_msg_header_t h; int body[8]; mach_msg_max_trailer_t t; char more[256]; } msg_t;
static mach_port_t rport(void) { mach_port_t p = 0; mach_port_allocate(mach_task_self(), MACH_PORT_RIGHT_RECEIVE, &p); mach_port_insert_right(mach_task_self(), p, p, MACH_MSG_TYPE_MAKE_SEND); return p; }
static mach_msg_return_t snd(mach_port_t p, int how, int id, int ms) { msg_t m = {0}; m.h.msgh_bits = MACH_MSGH_BITS(how, 0); m.h.msgh_size = sizeof m.h + 32; m.h.msgh_remote_port = p; m.h.msgh_id = id; m.body[0] = id * 2; return mach_msg(&m.h, MACH_SEND_MSG | (ms >= 0 ? MACH_SEND_TIMEOUT : 0), m.h.msgh_size, 0, 0, ms < 0 ? 0 : ms, 0); }
static msg_t in; static mach_msg_return_t rcv(mach_port_t p, int ms) { memset(&in, 0, sizeof in); return mach_msg(&in.h, MACH_RCV_MSG | MACH_RCV_TIMEOUT, 0, sizeof in, p, ms, 0); }
static int refs(mach_port_t p, mach_port_right_t r) { mach_port_urefs_t n = 0; return mach_port_get_refs(mach_task_self(), p, r, &n) ? -1 : (int)n; }
static void g_ports(void) {  // mach/message.h, mach/port.h, mach/notify.h, mach/mach_port.defs; XNU osfmk/ipc
    task_t t = mach_task_self(); mach_port_t p = rport(), q = rport(), old = 0, x; mach_port_type_t ty = 0; mach_port_status_t st; mach_msg_type_number_t n;
    KR("msg/send", snd(p, MACH_MSG_TYPE_COPY_SEND, 21, 100), 0); n = MACH_PORT_RECEIVE_STATUS_COUNT; mach_port_get_attributes(t, p, MACH_PORT_RECEIVE_STATUS, (mach_port_info_t)&st, &n); EQ("port/msgcount", st.mps_msgcount, 1); EQ("port/qlimit", st.mps_qlimit, MACH_PORT_QLIMIT_DEFAULT); KR("msg/receive", rcv(p, 100), 0); CHECK("msg/content", in.h.msgh_id == 21 && in.body[0] == 42 && in.h.msgh_size == sizeof in.h + 32 && in.h.msgh_local_port == p, "id %d body %d size %d", in.h.msgh_id, in.body[0], in.h.msgh_size);
    double t0 = seconds(); KR("msg/receive-timeout", rcv(p, 50), MACH_RCV_TIMED_OUT); CHECK("msg/timeout-time", seconds() - t0 > .045 && seconds() - t0 < .5, "%.3f s", seconds() - t0); KR("msg/receive-bad-name", rcv(0xdead03, 0), MACH_RCV_INVALID_NAME);
    KR("msg/send-bad-name", snd(0xdead03, MACH_MSG_TYPE_COPY_SEND, 1, 10), MACH_SEND_INVALID_DEST); { msg_t m = {0}; m.h.msgh_bits = MACH_MSGH_BITS(MACH_MSG_TYPE_COPY_SEND, 0); m.h.msgh_remote_port = p; KR("msg/too-short", mach_msg(&m.h, MACH_SEND_MSG, 8, 0, 0, 0, 0), MACH_SEND_MSG_TOO_SMALL); m.h.msgh_bits = 0; KR("msg/no-disposition", mach_msg(&m.h, MACH_SEND_MSG, 24, 0, 0, 0, 0), MACH_SEND_INVALID_HEADER); }
    // a full queue
    mach_port_limits_t lim = {1}; KR("port/set-qlimit", mach_port_set_attributes(t, q, MACH_PORT_LIMITS_INFO, (mach_port_info_t)&lim, MACH_PORT_LIMITS_INFO_COUNT), 0); snd(q, MACH_MSG_TYPE_COPY_SEND, 1, 10); KR("msg/queue-full", snd(q, MACH_MSG_TYPE_COPY_SEND, 2, 30), MACH_SEND_TIMED_OUT);
    { struct { mach_msg_header_t h; } tiny; KR("msg/RCV_LARGE", mach_msg(&tiny.h, MACH_RCV_MSG | MACH_RCV_LARGE | MACH_RCV_TIMEOUT, 0, sizeof tiny, q, 0, 0), MACH_RCV_TOO_LARGE); EQ("msg/RCV_LARGE-size", tiny.h.msgh_size, sizeof(mach_msg_header_t) + 32); KR("msg/RCV_LARGE-kept-it", rcv(q, 0), 0); snd(q, MACH_MSG_TYPE_COPY_SEND, 1, 10); mach_msg(&tiny.h, MACH_RCV_MSG | MACH_RCV_TIMEOUT, 0, sizeof tiny, q, 0, 0); KR("msg/too-large-is-lost", rcv(q, 0), MACH_RCV_TIMED_OUT); }
    // rights
    EQ("port/send-refs", refs(p, MACH_PORT_RIGHT_SEND), 1); mach_port_mod_refs(t, p, MACH_PORT_RIGHT_SEND, 2); EQ("port/mod_refs", refs(p, MACH_PORT_RIGHT_SEND), 3); KR("port/mod_refs-below-0", mach_port_mod_refs(t, p, MACH_PORT_RIGHT_SEND, -9), KERN_INVALID_VALUE); mach_port_deallocate(t, p); EQ("port/deallocate", refs(p, MACH_PORT_RIGHT_SEND), 2); mach_port_type(t, p, &ty); EQ("port/type", ty & (MACH_PORT_TYPE_SEND | MACH_PORT_TYPE_RECEIVE), MACH_PORT_TYPE_SEND | MACH_PORT_TYPE_RECEIVE); KR("port/bad-name", mach_port_deallocate(t, 0xdead03), KERN_INVALID_NAME); KR("port/bad-right", mach_port_allocate(t, 77, &x), KERN_INVALID_VALUE);
    // send-once: one message, then the name is gone; dropped unused, the receiver is told
    mach_msg_type_name_t nt; KR("once/extract", mach_port_extract_right(t, p, MACH_MSG_TYPE_MAKE_SEND_ONCE, &x, &nt), 0); mach_port_type(t, x, &ty); EQ("once/type", ty & MACH_PORT_TYPE_SEND_ONCE, MACH_PORT_TYPE_SEND_ONCE); KR("once/send", snd(x, MACH_MSG_TYPE_MOVE_SEND_ONCE, 5, 10), 0); KR("once/used-up", mach_port_type(t, x, &ty), KERN_INVALID_NAME); rcv(p, 10); mach_port_extract_right(t, p, MACH_MSG_TYPE_MAKE_SEND_ONCE, &x, &nt); mach_port_deallocate(t, x); rcv(p, 100); EQ("once/dropped", in.h.msgh_id, MACH_NOTIFY_SEND_ONCE);
    // no more senders
    mach_port_t s = 0, np = rport(); mach_port_allocate(t, MACH_PORT_RIGHT_RECEIVE, &s); mach_port_insert_right(t, s, s, MACH_MSG_TYPE_MAKE_SEND); KR("notify/no-senders", mach_port_request_notification(t, s, MACH_NOTIFY_NO_SENDERS, 1, np, MACH_MSG_TYPE_MAKE_SEND_ONCE, &old), 0); KR("notify/not-yet", rcv(np, 10), MACH_RCV_TIMED_OUT); mach_port_deallocate(t, s); rcv(np, 500); EQ("notify/no-senders-came", in.h.msgh_id, MACH_NOTIFY_NO_SENDERS);
    // a dead name
    mach_port_insert_right(t, s, s, MACH_MSG_TYPE_MAKE_SEND); KR("notify/dead-name", mach_port_request_notification(t, s, MACH_NOTIFY_DEAD_NAME, 0, np, MACH_MSG_TYPE_MAKE_SEND_ONCE, &old), 0); mach_port_mod_refs(t, s, MACH_PORT_RIGHT_RECEIVE, -1); rcv(np, 500); EQ("notify/dead-name-came", in.h.msgh_id, MACH_NOTIFY_DEAD_NAME); EQ("notify/dead-name-which", ((mach_dead_name_notification_t *)&in)->not_port, s); mach_port_type(t, s, &ty); EQ("port/dead-name", ty & MACH_PORT_TYPE_DEAD_NAME, MACH_PORT_TYPE_DEAD_NAME); KR("msg/send-to-the-dead", snd(s, MACH_MSG_TYPE_COPY_SEND, 1, 10), MACH_SEND_INVALID_DEST);
    // sets
    mach_port_t set = 0; mach_port_allocate(t, MACH_PORT_RIGHT_PORT_SET, &set); KR("set/insert", mach_port_insert_member(t, p, set), 0); KR("set/insert-twice", mach_port_insert_member(t, p, set), KERN_ALREADY_IN_SET); mach_port_insert_member(t, np, set); snd(np, MACH_MSG_TYPE_COPY_SEND, 8, 10); KR("set/receive", rcv(set, 100), 0); EQ("set/which", in.h.msgh_local_port, np); KR("set/extract", mach_port_extract_member(t, p, set), 0); KR("set/extract-twice", mach_port_extract_member(t, p, set), KERN_NOT_IN_SET);
    // memory and rights in a message
    struct { mach_msg_header_t h; mach_msg_body_t b; mach_msg_ool_descriptor_t o; mach_msg_port_descriptor_t r; mach_msg_max_trailer_t tr; } c; memset(&c, 0, sizeof c); size_t len = PAGE * 3 + 7; char *data = malloc(len); memset(data, 'o', len); c.h.msgh_bits = MACH_MSGH_BITS(MACH_MSG_TYPE_COPY_SEND, 0) | MACH_MSGH_BITS_COMPLEX; c.h.msgh_size = sizeof c - sizeof c.tr; c.h.msgh_remote_port = p; c.b.msgh_descriptor_count = 2; c.o = (mach_msg_ool_descriptor_t){.address = data, .size = len, .deallocate = 0, .copy = MACH_MSG_VIRTUAL_COPY, .type = MACH_MSG_OOL_DESCRIPTOR}; c.r = (mach_msg_port_descriptor_t){.name = np, .disposition = MACH_MSG_TYPE_COPY_SEND, .type = MACH_MSG_PORT_DESCRIPTOR};
    int before = refs(np, MACH_PORT_RIGHT_SEND); KR("complex/send", mach_msg(&c.h, MACH_SEND_MSG, c.h.msgh_size, 0, 0, 0, 0), 0); data[0] = 'X'; memset(&c, 0, sizeof c); KR("complex/receive", mach_msg(&c.h, MACH_RCV_MSG | MACH_RCV_TIMEOUT, 0, sizeof c, p, 100, 0), 0); CHECK("complex/memory", c.o.size == len && c.o.address != data && ((char *)c.o.address)[0] == 'o' && ((char *)c.o.address)[len - 1] == 'o', "size %u", c.o.size); EQ("complex/right", c.r.name, np); EQ("complex/right-counted", refs(np, MACH_PORT_RIGHT_SEND), before + 1);
    mach_port_name_array_t names; mach_port_type_array_t types; mach_msg_type_number_t n1 = 0, n2 = 0; KR("port/names", mach_port_names(t, &names, &n1, &types, &n2), 0); int has = 0; for (unsigned k = 0; k < n1; k++) has += names[k] == p; CHECK("port/names-has-mine", has == 1 && n1 == n2, "%d of %u", has, n1);
}

static semaphore_t sem1; static volatile int woke; static void *semwait(void *x) { if (semaphore_wait(sem1) == 0) __sync_fetch_and_add(&woke, 1); return 0; }
static void g_sync(void) {  // mach/semaphore.h; XNU sync_sema.c, sys_ulock.c
    task_t t = mach_task_self(); mach_timespec_t ts = {0, 40000000}; KR("sema/create", semaphore_create(t, &sem1, SYNC_POLICY_FIFO, 0), 0); double t0 = seconds(); KR("sema/timeout", semaphore_timedwait(sem1, ts), KERN_OPERATION_TIMED_OUT); CHECK("sema/timeout-time", seconds() - t0 > .035 && seconds() - t0 < .5, "%.3f", seconds() - t0); semaphore_signal(sem1); KR("sema/signal", semaphore_timedwait(sem1, ts), 0);
    pthread_t a, b; pthread_create(&a, 0, semwait, 0); pthread_create(&b, 0, semwait, 0); nap(60); semaphore_signal_all(sem1); nap(60); EQ("sema/signal_all", woke, 2); if (woke < 2) { semaphore_signal(sem1); semaphore_signal(sem1); } pthread_join(a, 0); pthread_join(b, 0);
    woke = 0; pthread_create(&a, 0, semwait, 0); nap(60); KR("sema/signal_thread", semaphore_signal_thread(sem1, pthread_mach_thread_np(a)), 0); nap(60); EQ("sema/signal_thread-woke-it", woke, 1); if (!woke) semaphore_signal(sem1); pthread_join(a, 0);
    KR("sema/destroy", semaphore_destroy(t, sem1), 0); KR("sema/create-negative", semaphore_create(t, &sem1, SYNC_POLICY_FIFO, -1), KERN_INVALID_ARGUMENT);
    uint32_t w = 5; EQ("ulock/other-value", __ulock_wait(1, &w, 6, 0) >= 0, 1); FAILS("ulock/timeout", __ulock_wait(1, &w, 5, 30000), ETIMEDOUT); FAILS("ulock/nobody-waits", __ulock_wake(1, &w, 0), ENOENT); FAILS("ulock/unknown-operation", __ulock_wait(99, &w, 5, 0), EINVAL);
    pthread_mutex_t m = PTHREAD_MUTEX_INITIALIZER; pthread_cond_t c = PTHREAD_COND_INITIALIZER; pthread_mutex_lock(&m); EQ("pthread/cond-timeout", pthread_cond_timedwait_relative_np(&c, &m, &(struct timespec){0, 20000000}), ETIMEDOUT); pthread_mutexattr_t ma; pthread_mutexattr_init(&ma); pthread_mutexattr_settype(&ma, PTHREAD_MUTEX_ERRORCHECK); pthread_mutex_t me; pthread_mutex_init(&me, &ma); pthread_mutex_lock(&me); EQ("pthread/errorcheck", pthread_mutex_lock(&me), EDEADLK); EQ("pthread/trylock", pthread_mutex_trylock(&m), EBUSY);
}

static void g_time(void) {  // man clock_gettime(3), mach/mach_time.h
    mach_timebase_info_data_t tb; mach_timebase_info(&tb); CHECK("time/timebase", tb.numer && tb.denom, "%u/%u", tb.numer, tb.denom); struct timeval w0, w1; uint64_t m0 = mach_absolute_time(), c0 = mach_continuous_time(); gettimeofday(&w0, 0); usleep(100000); uint64_t m1 = mach_absolute_time(), c1 = mach_continuous_time(); gettimeofday(&w1, 0);
    double wall = (w1.tv_sec - w0.tv_sec) + (w1.tv_usec - w0.tv_usec) / 1e6, mach = (double)(m1 - m0) * tb.numer / tb.denom / 1e9, cont = (double)(c1 - c0) * tb.numer / tb.denom / 1e9; CHECK("time/usleep", wall >= .1 && wall < .6, "%.4f s for 0.1", wall); CHECK("time/absolute-against-wall", mach > wall - .01 && mach < wall + .01, "%.4f, wall %.4f", mach, wall); CHECK("time/continuous-against-wall", cont > wall - .01 && cont < wall + .01, "%.4f", cont); CHECK("time/continuous-is-ahead", c1 >= m1, "continuous %llu, absolute %llu", c1, m1);
    uint64_t up = clock_gettime_nsec_np(CLOCK_UPTIME_RAW), ab = (double)mach_absolute_time() * tb.numer / tb.denom; CHECK("time/UPTIME_RAW-is-absolute", llabs((long long)(up - ab)) < 50000000, "%lld ns apart", (long long)(up - ab)); struct timespec r, g; clock_gettime(CLOCK_REALTIME, &r); gettimeofday(&w0, 0); CHECK("time/REALTIME", llabs((long long)r.tv_sec - w0.tv_sec) <= 1, "%ld %ld", (long)r.tv_sec, (long)w0.tv_sec); WORKS("time/getres", clock_getres(CLOCK_MONOTONIC, &g)); FAILS("time/unknown-clock", clock_gettime(77, &g), EINVAL);
    double t0 = seconds(); mach_wait_until(mach_absolute_time() + 50000000ull * tb.denom / tb.numer); CHECK("time/mach_wait_until", seconds() - t0 > .049 && seconds() - t0 < .5, "%.4f", seconds() - t0); uint64_t cpu = clock_gettime_nsec_np(CLOCK_THREAD_CPUTIME_ID); usleep(50000); cpu = clock_gettime_nsec_np(CLOCK_THREAD_CPUTIME_ID) - cpu; CHECK("time/sleep-costs-no-cpu", cpu < 20000000, "%llu ns", cpu);
    clock_serv_t cs; mach_timespec_t mt, wake; host_get_clock_service(mach_host_self(), SYSTEM_CLOCK, &cs); KR("time/clock_get_time", clock_get_time(cs, &mt), 0); CHECK("time/SYSTEM_CLOCK", llabs((long long)mt.tv_sec - (long long)(mach_absolute_time() * (double)tb.numer / tb.denom / 1e9)) <= 1, "%u", mt.tv_sec); t0 = seconds(); KR("time/clock_sleep", clock_sleep(cs, TIME_RELATIVE, (mach_timespec_t){0, 30000000}, &wake), 0); CHECK("time/clock_sleep-time", seconds() - t0 > .025, "%.4f s for 0.03", seconds() - t0);  // mach/clock.h; XNU clock_oldops.c
}

static const struct { const char *name; void (*f)(void); } groups[] = {{"errno", g_errno}, {"owner", g_owner}, {"open", g_open}, {"fcntl", g_fcntl}, {"flags", g_flags}, {"files", g_files}, {"acl", g_acl}, {"mmap", g_mmap}, {"vm", g_vm}, {"pipe", g_pipe}, {"socket", g_socket}, {"kqueue", g_kqueue}, {"kqvnode", g_kqvnode}, {"kqproc", g_kqproc},
    {"signal", g_signal}, {"wait", g_wait}, {"limits", g_limits}, {"spawn", g_spawn}, {"sysv", g_sysv}, {"sysctl", g_sysctl}, {"task", g_task}, {"ports", g_ports}, {"sync", g_sync}, {"time", g_time}};
enum { GROUPS = sizeof groups / sizeof *groups };

int main(int argc, char **argv) {
    if (argc > 2 && !strcmp(argv[1], "spawned")) return spawned(argv[2]);
    if (argc > 1 && !strcmp(argv[1], "list")) { for (int i = 0; i < GROUPS; i++) puts(groups[i].name); return 0; }
    PAGE = getpagesize(); char t[] = "/tmp/contract.XXXXXX"; if (!mkdtemp(t) || !realpath(t, T)) { bad("setup", "no folder in /tmp: errno %d", errno); return 1; }
    if (!realpath(argv[0], self)) strcpy(self, argv[0]);
    chdir(T); setvbuf(stdout, 0, _IOLBF, 0);
    if (argc > 1) { for (int k = 1; k < argc; k++) for (int i = 0; i < GROUPS; i++) if (!strcmp(argv[k], groups[i].name)) groups[i].f(); END(); return 0; }
    for (int i = 0; i < GROUPS; i++) {
        fflush(stdout); pid_t p = fork(); if (!p) { groups[i].f(); fflush(stdout); _exit(0); }
        int s = 0, r = 0; double t0 = seconds(); while ((r = waitpid(p, &s, WNOHANG)) == 0 && seconds() - t0 < 40) usleep(5000);
        char name[40]; snprintf(name, 40, "group:%s", groups[i].name);
        if (r == 0) { bad(name, "still running after 40 s: stopped, the rest of its checks are missing"); kill(p, SIGKILL); waitpid(p, &s, 0); }
        else if (r < 0) bad(name, "waitpid: errno %d", errno); else if (WIFSIGNALED(s)) bad(name, "died of signal %d (%s): the rest of its checks are missing", WTERMSIG(s), strsignal(WTERMSIG(s))); else if (WEXITSTATUS(s)) bad(name, "exit code %d", WEXITSTATUS(s)); else ok_(name);
    }
    char rm[PATH_MAX + 40]; snprintf(rm, sizeof rm, "chflags -R 0 '%s' 2>/dev/null; rm -rf '%s'", T, T); if (!strncmp(T, "/private/tmp/contract.", 22) || !strncmp(T, "/tmp/contract.", 14)) system(rm);
    END(); return 0;
}
