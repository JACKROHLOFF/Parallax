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
#include "svc_share.h"
#include "svc_portal.h"

#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

static unsigned mail_version, open_version;
static pthread_once_t looked = PTHREAD_ONCE_INIT;

static void look(void)
{
	mail_version = svc_portal_version(SVC_PORTAL_EMAIL_INTERFACE);
	open_version = svc_portal_version(SVC_PORTAL_OPEN_INTERFACE);
}

int svc_share_can_mail(void)
{
	pthread_once(&looked, look);
	return mail_version >= 1;
}

int svc_share_can_open(void)
{
	pthread_once(&looked, look);
	return open_version >= 1;
}

struct request { svc_share_fn done; void* context; int* descriptors; int count; };

static void finished(void* context, int response, const struct svc_value* results, const struct svc_fault* fault)
{
	struct request* r = context;
	enum svc_share_result result = response == 0 ? SVC_SHARE_DONE : response == 1 ? SVC_SHARE_CANCELLED : SVC_SHARE_FAILED;
	int i;

	(void) results;
	if (response < 0 && fault != NULL && (strcmp(fault->name, SVC_ERROR_DISCONNECTED) == 0 || strstr(fault->name, "ServiceUnknown") != NULL
		|| strstr(fault->name, "UnknownMethod") != NULL || strstr(fault->name, "UnknownInterface") != NULL || strstr(fault->name, "NameHasNoOwner") != NULL))
		result = SVC_SHARE_NO_PORTAL;
	for (i = 0; i < r->count; i++)
		close(r->descriptors[i]);
	if (r->done != NULL)
		r->done(r->context, result);
	free(r->descriptors);
	free(r);
}

static struct request* new_request(svc_share_fn done, void* context, const int* descriptors, int count)
{
	struct request* r = calloc(1, sizeof(*r));
	int i, copy;

	if (r == NULL)
		return NULL;
	r->done = done;
	r->context = context;
	r->descriptors = calloc((size_t) count + 1, sizeof(int));
	for (i = 0; r->descriptors != NULL && i < count; i++)  /* the call is made later, on another thread */
		if ((copy = dup(descriptors[i])) >= 0)
			r->descriptors[r->count++] = copy;
	return r;
}

/* One part of a request that can't be sent, such as a text that is no UTF-8, is left out; the rest goes. */
static struct svc_value* start(const char* second, int descriptor)
{
	struct svc_value* arguments = svc_struct();

	svc_add(arguments, svc_text('s', ""));  /* no parent window: ours are not the portal's kind of handle */
	if (second != NULL)
		svc_add(arguments, svc_text('s', second));
	else if (descriptor >= 0)
		svc_add(arguments, svc_int('h', descriptor));
	return arguments;
}

void svc_share_mail(const struct svc_mail* mail, svc_share_fn done, void* context)
{
	struct request* r = new_request(done, context, mail->attachments, mail->attachment_count);
	struct svc_value *options = svc_array("{sv}"), *files;
	int i, n = 0;

	if (r == NULL)
	{
		svc_value_free(options);
		done(context, SVC_SHARE_FAILED);
		return;
	}
	svc_share_can_mail();
	if (mail->to_count > 0 && mail_version < 3)
		svc_put(options, "address", svc_text('s', mail->to[0]));
	else if (mail->to_count > 0)
		svc_put(options, "addresses", svc_strings('s', mail->to, mail->to_count));
	if (mail->subject != NULL && mail->subject[0] != 0)
		svc_put(options, "subject", svc_text('s', mail->subject));
	if (mail->body != NULL && mail->body[0] != 0)
		svc_put(options, "body", svc_text('s', mail->body));
	if (r->count > 0)
	{
		files = svc_array("h");
		for (i = 0; i < r->count; i++)
			n += svc_add(files, svc_int('h', r->descriptors[i])) == 0;
		if (n > 0)
			svc_put(options, "attachment_fds", files);
		else
			svc_value_free(files);
	}
	svc_portal_request(SVC_PORTAL_EMAIL_INTERFACE, "ComposeEmail", start(NULL, -1), options, finished, r);
}

static void open_with(const char* member, const char* uri, int descriptor, int choose, svc_share_fn done, void* context)
{
	struct request* r = new_request(done, context, &descriptor, descriptor >= 0);
	struct svc_value* options = svc_array("{sv}");

	if (r == NULL || (uri == NULL && r->count == 0))
	{
		svc_value_free(options);
		if (r != NULL)
			free(r->descriptors);
		free(r);
		done(context, SVC_SHARE_FAILED);
		return;
	}
	if (choose)
		svc_put(options, "ask", svc_int('b', 1));
	svc_portal_request(SVC_PORTAL_OPEN_INTERFACE, member, start(uri, uri == NULL ? r->descriptors[0] : -1), options, finished, r);
}

void svc_share_file(int descriptor, int choose, svc_share_fn done, void* context)
{
	open_with("OpenFile", NULL, descriptor, choose, done, context);
}

void svc_share_address(const char* uri, int choose, svc_share_fn done, void* context)
{
	open_with("OpenURI", uri, -1, choose, done, context);
}

static size_t escape(char* to, const char* text, const char* also)
{
	static const char hex[] = "0123456789ABCDEF";
	size_t n = 0;

	for (; *text != 0; text++)
	{
		unsigned char c = (unsigned char) *text;

		if (c == '\n' && (n < 3 || memcmp(to + n - 3, "%0D", 3) != 0))  /* RFC 6068: lines end with CR LF */
		{
			memcpy(to + n, "%0D%0A", 6);
			n += 6;
		}
		else if ((c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z') || (c >= '0' && c <= '9') || strchr("-._~", c) != NULL || strchr(also, c) != NULL)
			to[n++] = (char) c;
		else
		{
			to[n++] = '%'; to[n++] = hex[c >> 4]; to[n++] = hex[c & 15];
		}
	}
	return n;
}

char* svc_share_mailto(const struct svc_mail* mail)
{
	size_t room = 32, n;
	char *uri, mark = '?';
	int i;

	for (i = 0; i < mail->to_count; i++)
		room += strlen(mail->to[i]) * 6 + 1;
	room += (mail->subject != NULL ? strlen(mail->subject) : 0) * 6 + (mail->body != NULL ? strlen(mail->body) : 0) * 6;
	if ((uri = malloc(room)) == NULL)
		return NULL;
	n = (size_t) sprintf(uri, "mailto:");
	for (i = 0; i < mail->to_count; i++)
	{
		if (i > 0)
			uri[n++] = ',';
		n += escape(uri + n, mail->to[i], "@+");
	}
	if (mail->subject != NULL && mail->subject[0] != 0)
	{
		n += (size_t) sprintf(uri + n, "%csubject=", mark);
		mark = '&';
		n += escape(uri + n, mail->subject, "");
	}
	if (mail->body != NULL && mail->body[0] != 0)
	{
		n += (size_t) sprintf(uri + n, "%cbody=", mark);
		n += escape(uri + n, mail->body, "");
	}
	uri[n] = 0;
	return uri;
}
