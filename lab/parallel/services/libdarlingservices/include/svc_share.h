/*
This file is part of Darling.

Copyright (C) 2026 Darling Developers

Darling is free software: you can redistribute it and/or modify
it under the terms of the GNU General Public License as published by
the Free Software Foundation, either version 3 of the License, or
(at your option) any later version.

Darling is distributed in the hope that it will be useful,
but WITHOUT ANY WARRANTY; without even the implied warranty of
MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
GNU General Public License for more details.

You should have received a copy of the GNU General Public License
along with Darling.  If not, see <http://www.gnu.org/licenses/>.
*/
/*
 * Handing things to the desktop through its portal: a new mail in the person's own mail program, and a file or an address
 * in an application that they choose. The person sees and sends everything themselves.
 */
#ifndef DARLING_SVC_SHARE_H_
#define DARLING_SVC_SHARE_H_

#ifdef __cplusplus
extern "C" {
#endif

struct svc_mail {
	const char* const* to;           /* may all be NULL or empty */
	int to_count;
	const char* subject;
	const char* body;
	const int* attachments;          /* descriptors open for reading; copied, the caller keeps its own */
	int attachment_count;
};

enum svc_share_result {
	SVC_SHARE_DONE = 0,              /* the desktop has it */
	SVC_SHARE_CANCELLED = 1,
	SVC_SHARE_FAILED = 2,
	SVC_SHARE_NO_PORTAL = -1,        /* no session bus, or no such portal: another way may still work */
};
/* Called exactly once, on the bus thread. */
typedef void (*svc_share_fn)(void* context, enum svc_share_result result);

/* What the desktop can do. Asked once, then known. */
int svc_share_can_mail(void);
int svc_share_can_open(void);

void svc_share_mail(const struct svc_mail* mail, svc_share_fn done, void* context);
/* choose: always ask with which application, also when there is a usual one. */
void svc_share_file(int descriptor, int choose, svc_share_fn done, void* context);
void svc_share_address(const char* uri, int choose, svc_share_fn done, void* context);

/* The same mail as a mailto: address (RFC 6068), for a desktop without the mail portal; attachments can't go into one. free(). */
char* svc_share_mailto(const struct svc_mail* mail);

#ifdef __cplusplus
}
#endif
#endif
