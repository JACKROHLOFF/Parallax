// Who is at the other end of a local socket, as launchd asks it (ipc.c: getpeereid), and may an ordinary user talk to it
#include <stdio.h>
#include <string.h>
#include <errno.h>
#include <unistd.h>
#include <sys/socket.h>
#include <sys/un.h>
#include <sys/ucred.h>
int main(void) {
	int p[2]; uid_t u = 999; gid_t g = 999; struct xucred c; socklen_t n = sizeof c; pid_t pid = 0;
	printf("me: uid %d euid %d gid %d egid %d\n", getuid(), geteuid(), getgid(), getegid());
	socketpair(AF_UNIX, SOCK_STREAM, 0, p); int r = getpeereid(p[0], &u, &g); printf("pair: getpeereid %d errno %d uid %d gid %d\n", r, r ? errno : 0, u, g);
	struct sockaddr_un a = { .sun_family = AF_UNIX }; snprintf(a.sun_path, sizeof a.sun_path, "/tmp/peer.%d", getpid()); a.sun_len = SUN_LEN(&a);
	int l = socket(AF_UNIX, SOCK_STREAM, 0); bind(l, (void *)&a, sizeof a); listen(l, 1); int s = socket(AF_UNIX, SOCK_STREAM, 0); if (connect(s, (void *)&a, sizeof a)) perror("connect"); int q = accept(l, 0, 0); u = g = 999;
	r = getpeereid(q, &u, &g); printf("accepted: getpeereid %d errno %d uid %d gid %d\n", r, r ? errno : 0, u, g);
	r = getsockopt(q, SOL_LOCAL, LOCAL_PEERCRED, &c, &n); printf("LOCAL_PEERCRED %d errno %d uid %d groups %d\n", r, r ? errno : 0, c.cr_uid, c.cr_ngroups);
	n = 4; r = getsockopt(q, SOL_LOCAL, LOCAL_PEERPID, &pid, &n); printf("LOCAL_PEERPID %d errno %d mine %d\n", r, r ? errno : 0, pid == getpid()); unlink(a.sun_path); }
