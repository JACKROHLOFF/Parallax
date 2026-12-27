/* svc_share.c against a mock portal (check_share.py) that writes down what it is asked. */
#include "svc_share.h"
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

static int failures, checks;
#define CHECK(c) do { checks++; if (!(c)) { printf("FAIL %s:%d %s\n", __FILE__, __LINE__, #c); failures++; } } while (0)
#define WAIT(c) do { int w; for (w = 0; w < 300 && !(c); w++) usleep(10000); CHECK(c); } while (0)
static volatile int count, code;
static void done(void* context, enum svc_share_result result) { CHECK(context == (void*) &count); code = result; count++; }

int main(void)
{
	const char* to[] = { "a@example.org", "b+c@example.org" };
	int files[2], n = 0;
	char name[] = "/tmp/shareXXXXXX", *uri;
	struct svc_mail mail = { .to = to, .to_count = 2, .subject = "Caf\xc3\xa9 & more", .body = "line one\nline two\r\nthree?", .attachments = files, .attachment_count = 2 };
	struct svc_mail none = { 0 };

	files[0] = mkstemp(name);
	unlink(name);
	CHECK(write(files[0], "attached", 8) == 8 && lseek(files[0], 0, SEEK_SET) == 0);
	files[1] = open("/etc/hostname", O_RDONLY);
	CHECK(svc_share_can_mail() && svc_share_can_open());
	svc_share_mail(&mail, done, (void*) &count);
	close(files[1]);  /* ours to close at once */
	n++;
	WAIT(count == n && code == SVC_SHARE_DONE);
	svc_share_mail(&none, done, (void*) &count);
	n++;
	WAIT(count == n && code == SVC_SHARE_CANCELLED);
	svc_share_file(files[0], 1, done, (void*) &count);
	n++;
	WAIT(count == n && code == SVC_SHARE_DONE);
	svc_share_file(-1, 0, done, (void*) &count);
	n++;
	WAIT(count == n && code == SVC_SHARE_FAILED);
	svc_share_address("https://example.org/?a=b", 0, done, (void*) &count);
	n++;
	WAIT(count == n && code == SVC_SHARE_DONE);
	svc_share_address("gone:", 0, done, (void*) &count);
	n++;
	WAIT(count == n && code == SVC_SHARE_NO_PORTAL);
	svc_share_address("fails:", 0, done, (void*) &count);
	n++;
	WAIT(count == n && code == SVC_SHARE_FAILED);

	uri = svc_share_mailto(&mail);
	CHECK(uri && !strcmp(uri, "mailto:a@example.org,b+c@example.org?subject=Caf%C3%A9%20%26%20more&body=line%20one%0D%0Aline%20two%0D%0Athree%3F"));
	free(uri);
	uri = svc_share_mailto(&none);
	CHECK(uri && !strcmp(uri, "mailto:"));
	free(uri);
	printf("%d checks, %d failed\n", checks, failures);
	return failures != 0;
}
