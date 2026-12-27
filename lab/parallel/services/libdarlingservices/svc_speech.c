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
#include "svc_speech.h"
#include "svc_systemd.h"

#include <ctype.h>
#include <errno.h>
#include <math.h>
#include <netdb.h>
#include <poll.h>
#include <pthread.h>
#include <signal.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <sys/time.h>
#include <sys/un.h>
#include <unistd.h>

#ifdef __APPLE__
#define HOST_ROOT "/Volumes/SystemRoot"  /* a socket's path is the guest's */
#else
#define HOST_ROOT ""
#endif

struct buffer { char* text; size_t length, room; int failed; };

static void put_bytes(struct buffer* b, const char* bytes, size_t count)
{
	if (b->length + count + 1 > b->room)
	{
		size_t room = (b->length + count + 1) * 2;
		char* text = b->failed ? NULL : realloc(b->text, room);

		if (text == NULL)
		{
			b->failed = 1;
			return;
		}
		b->text = text;
		b->room = room;
	}
	memcpy(b->text + b->length, bytes, count);
	b->length += count;
	b->text[b->length] = 0;
}

static void put_text(struct buffer* b, const char* format, ...)
{
	char small[256];
	va_list list;
	int n;

	va_start(list, format);
	n = vsnprintf(small, sizeof(small), format, list);
	va_end(list);
	if (n > 0)
		put_bytes(b, small, (size_t) n < sizeof(small) ? (size_t) n : sizeof(small) - 1);
}

/* ---- the text ---- */

static unsigned next_code(const char** at)
{
	const unsigned char* p = (const unsigned char*) *at;
	unsigned code = p[0], more = code < 0x80 ? 0 : code >= 0xf0 ? 3 : code >= 0xe0 ? 2 : code >= 0xc0 ? 1 : 0;

	if (more != 0)
		code &= 0x3fu >> more;
	for (p++; more > 0 && (*p & 0xc0) == 0x80; more--)
		code = code << 6 | (*p++ & 0x3f);
	*at = (const char*) p;
	return code;
}

/* What belongs to a word: letters and digits of every script, and the apostrophes inside. */
static int of_word(unsigned c)
{
	if (c < 0x80)
		return isalnum((int) c) || c == '\'';
	return c == 0x2019 || !(c < 0xa1 || (c >= 0xa1 && c <= 0xbf && c != 0xaa && c != 0xb5 && c != 0xba) || c == 0xd7 || c == 0xf7 || (c >= 0x2000 && c <= 0x206f) || (c >= 0x2190 && c <= 0x2bff)
		|| (c >= 0x3000 && c <= 0x303f) || (c >= 0xff00 && c <= 0xff0f) || (c >= 0xff1a && c <= 0xff20) || c == 0xfeff || (c >= 0x1f000 && c <= 0x1faff));
}

char* svc_speech_markup(const char* text)
{
	struct buffer out = { NULL, 0, 0, 0 };
	const char *at = text, *word, *next;
	int units = 0, inside = 0;

	put_bytes(&out, "<speak>", 7);
	while (*at != 0)
	{
		const char* from = at;
		unsigned code = next_code(&at);

		if (of_word(code) && !inside)
		{
			int length = 0;

			for (word = from; *word != 0; word = next)
			{
				unsigned c;
				next = word;
				c = next_code(&next);
				if (!of_word(c))
					break;
				length += c >= 0x10000 ? 2 : 1;
			}
			put_text(&out, "<mark name=\"%d:%d\"/>", units, length);
			inside = 1;
		}
		else if (!of_word(code))
			inside = 0;
		units += code >= 0x10000 ? 2 : 1;
		switch (code)
		{
		case '&': put_bytes(&out, "&amp;", 5); break;
		case '<': put_bytes(&out, "&lt;", 4); break;
		case '>': put_bytes(&out, "&gt;", 4); break;
		case '\r': put_bytes(&out, " ", 1); break;
		default:
			if (code >= 0x20 || code == '\n' || code == '\t')
				put_bytes(&out, from, (size_t) (at - from));
			else
				put_bytes(&out, " ", 1);
		}
	}
	put_bytes(&out, "</speak>", 8);
	if (out.failed)
	{
		free(out.text);
		return NULL;
	}
	return out.text;
}

static int clamp(double value)
{
	return value != value ? 0 : value < -100 ? -100 : value > 100 ? 100 : (int) lround(value);
}

int svc_speech_rate_from_words(double w)
{
	return clamp(w < 170 ? (w - 170) / (170 - 80) * 100 : (w - 170) / (449 - 170) * 100);
}

int svc_speech_pitch_from_factor(double factor)
{
	return factor > 0 ? clamp(log2(factor) * 100) : 0;
}

/* ---- the connection ---- */

struct event { enum svc_speech_event kind; int message, start, length; struct event* next; };

struct svc_speech {
	int fd;
	pthread_t reader;
	pthread_mutex_t command, lock;     /* one command at a time; the reply and the events */
	pthread_cond_t changed;
	svc_speech_fn handler;
	void* context;
	struct event *first, *last;        /* read, not told yet */
	struct buffer reply;               /* the lines of the answer that is coming in */
	int waiting, answered, lost, closing, freed_by_reader;
	int event_message;                 /* of the event that is coming in */
	char event_mark[64];
	char input[4096];
	size_t have;
};

static int open_socket(void)
{
	const char *address = getenv("SPEECHD_ADDRESS"), *runtime = getenv("XDG_RUNTIME_DIR");
	struct sockaddr_un name = { .sun_family = AF_UNIX };
	int fd, n = -1;

	if (address != NULL && strncmp(address, "inet_socket", 11) == 0)
	{
		char host[128] = "127.0.0.1", port[16] = "6560";
		struct addrinfo want = { .ai_socktype = SOCK_STREAM }, *found = NULL, *a;

		if (address[11] == ':')
			sscanf(address + 12, "%127[^:]:%15[0-9]", host, port);
		if (getaddrinfo(host, port, &want, &found) != 0)
			return -1;
		for (fd = -1, a = found; fd < 0 && a != NULL; a = a->ai_next)
		{
			fd = socket(a->ai_family, a->ai_socktype, a->ai_protocol);
			if (fd >= 0 && connect(fd, a->ai_addr, a->ai_addrlen) != 0)
			{
				close(fd);
				fd = -1;
			}
		}
		freeaddrinfo(found);
		return fd;
	}
	if (address != NULL && strncmp(address, "unix_socket:/", 13) == 0)
		n = snprintf(name.sun_path, sizeof(name.sun_path), HOST_ROOT "%s", address + 12);
	else if (runtime != NULL && runtime[0] == '/')
		n = snprintf(name.sun_path, sizeof(name.sun_path), HOST_ROOT "%s/speech-dispatcher/speechd.sock", runtime);
	if (n < 0 || n >= (int) sizeof(name.sun_path) || (fd = socket(AF_UNIX, SOCK_STREAM, 0)) < 0)
		return -1;
#ifdef __APPLE__
	name.sun_len = sizeof(name);
#endif
	if (connect(fd, (struct sockaddr*) &name, sizeof(name)) != 0)
	{
		close(fd);
		return -1;
	}
	return fd;
}

static int connect_service(void)
{
	static pthread_mutex_t once = PTHREAD_MUTEX_INITIALIZER;
	static int tried;
	int fd = open_socket(), i, started;

	if (fd >= 0 || getenv("SPEECHD_ADDRESS") != NULL)
		return fd;
	pthread_mutex_lock(&once);
	started = !tried;
	tried = 1;
	if (started)  /* installed, but nobody has asked for it in this session: once per process */
		started = svc_systemd_start_unit("speech-dispatcher.socket", "replace", NULL, 5000, NULL) == 0
			|| svc_systemd_start_unit("speech-dispatcher.service", "replace", NULL, 5000, NULL) == 0;
	for (i = 0; started && fd < 0 && i < 30; i++)
	{
		fd = open_socket();
		if (fd < 0)
			usleep(100000);
	}
	pthread_mutex_unlock(&once);
	return fd;
}

static int send_all(int fd, const char* bytes, size_t count)
{
	while (count > 0)
	{
#ifdef MSG_NOSIGNAL
		ssize_t n = send(fd, bytes, count, MSG_NOSIGNAL);
#else
		ssize_t n = send(fd, bytes, count, 0);  /* SO_NOSIGPIPE is set */
#endif
		if (n < 0 && errno == EINTR)
			continue;
		if (n <= 0)
			return -1;
		bytes += n;
		count -= (size_t) n;
	}
	return 0;
}

static void add_event(struct svc_speech* s, enum svc_speech_event kind, int message, int start, int length)
{
	struct event* e = calloc(1, sizeof(*e));

	if (e == NULL)
		return;
	e->kind = kind; e->message = message; e->start = start; e->length = length;
	if (s->last != NULL)
		s->last->next = e;
	else
		s->first = e;
	s->last = e;
}

/* One line of the server's. Codes from 700 on are events, which come between the lines of nothing else; "ddd-" goes on, "ddd " ends. */
static void take_line(struct svc_speech* s, const char* line)
{
	int code = atoi(line), more, start = 0, length = 0;

	if (strlen(line) < 4 || code < 100)
		return;
	more = line[3] == '-';
	pthread_mutex_lock(&s->lock);
	if (code >= 700 && code < 800)
	{
		if (more && s->event_message == 0)
			s->event_message = atoi(line + 4);
		else if (more)  /* the client's number, then a mark's name: the last one counts */
			snprintf(s->event_mark, sizeof(s->event_mark), "%s", line + 4);
		else
		{
			switch (code)
			{
			case 700:
				if (sscanf(s->event_mark, "%d:%d", &start, &length) == 2)
					add_event(s, SVC_SPEECH_WORD, s->event_message, start, length);
				break;
			case 701: add_event(s, SVC_SPEECH_BEGAN, s->event_message, 0, 0); break;
			case 702: add_event(s, SVC_SPEECH_ENDED, s->event_message, 0, 0); break;
			case 703: add_event(s, SVC_SPEECH_CANCELLED, s->event_message, 0, 0); break;
			case 704: add_event(s, SVC_SPEECH_PAUSED, s->event_message, 0, 0); break;
			case 705: add_event(s, SVC_SPEECH_RESUMED, s->event_message, 0, 0); break;
			}
			s->event_message = 0;
			s->event_mark[0] = 0;
		}
	}
	else if (s->waiting)
	{
		put_text(&s->reply, "%s", line);
		put_bytes(&s->reply, "\n", 1);
		if (!more)
		{
			s->answered = 1;
			pthread_cond_broadcast(&s->changed);
		}
	}
	pthread_mutex_unlock(&s->lock);
}

/* Reads once and takes the whole lines. 0 when the connection is gone. */
static int read_some(struct svc_speech* s)
{
	ssize_t n;
	char *line, *end;

	do
		n = read(s->fd, s->input + s->have, sizeof(s->input) - 1 - s->have);
	while (n < 0 && errno == EINTR);
	if (n <= 0)
	{
		pthread_mutex_lock(&s->lock);
		if (!s->lost)
			add_event(s, SVC_SPEECH_LOST, 0, 0, 0);
		s->lost = 1;
		pthread_cond_broadcast(&s->changed);
		pthread_mutex_unlock(&s->lock);
		return 0;
	}
	s->have += (size_t) n;
	s->input[s->have] = 0;
	for (line = s->input; (end = strchr(line, '\n')) != NULL; line = end + 1)
	{
		*end = 0;
		if (end > line && end[-1] == '\r')
			end[-1] = 0;
		take_line(s, line);
	}
	s->have -= (size_t) (line - s->input);
	memmove(s->input, line, s->have + 1);
	if (s->have >= sizeof(s->input) - 1)
		s->have = 0;  /* a line that long is none of the protocol's */
	return 1;
}

static void tell(struct svc_speech* s)
{
	struct event* e;

	for (;;)
	{
		pthread_mutex_lock(&s->lock);
		if ((e = s->first) != NULL && (s->first = e->next) == NULL)
			s->last = NULL;
		if (s->closing && e != NULL)
		{
			pthread_mutex_unlock(&s->lock);
			free(e);
			continue;
		}
		pthread_mutex_unlock(&s->lock);
		if (e == NULL)
			return;
		if (s->handler != NULL)
			s->handler(s->context, e->kind, e->message, e->start, e->length);
		free(e);
	}
}

static void destroy(struct svc_speech* s)
{
	close(s->fd);
	free(s->reply.text);
	pthread_mutex_destroy(&s->command);
	pthread_mutex_destroy(&s->lock);
	pthread_cond_destroy(&s->changed);
	free(s);
}

static void* read_on(void* argument)
{
	struct svc_speech* s = argument;
	sigset_t all;

	sigfillset(&all);
	pthread_sigmask(SIG_BLOCK, &all, NULL);
	while (read_some(s))
		tell(s);
	tell(s);
	if (s->freed_by_reader)
		destroy(s);
	return NULL;
}

/* Sends the text and waits for the answer; the code, or -1. data is what comes after a 2xx answer that asks for more. */
static int ask(struct svc_speech* s, char** answer, const char* command)
{
	int reader = pthread_equal(s->reader, pthread_self()), code = -1, there;
	struct timeval now;
	struct timespec until;

	gettimeofday(&now, NULL);
	until.tv_sec = now.tv_sec + 10;
	until.tv_nsec = now.tv_usec * 1000;
	pthread_mutex_lock(&s->lock);
	s->reply.length = 0;
	s->answered = 0;
	s->waiting = 1;
	there = !s->lost;
	pthread_mutex_unlock(&s->lock);
	if (there && send_all(s->fd, command, strlen(command)) == 0)
	{
		if (reader)  /* inside a handler: nobody else reads; events that come meanwhile are told afterwards */
			while (!s->answered && read_some(s)) {}
		pthread_mutex_lock(&s->lock);
		while (!s->answered && !s->lost && pthread_cond_timedwait(&s->changed, &s->lock, &until) == 0) {}
		if (s->answered && s->reply.text != NULL)
			code = atoi(s->reply.text);
		if (answer != NULL)
			*answer = code > 0 ? strdup(s->reply.text) : NULL;
		pthread_mutex_unlock(&s->lock);
	}
	pthread_mutex_lock(&s->lock);
	s->waiting = 0;
	pthread_mutex_unlock(&s->lock);
	return code;
}

/* One command at a time. The reader never just waits here: whoever is in front of it waits for a line that only the reader reads. */
static void lock_commands(struct svc_speech* s)
{
	if (!pthread_equal(s->reader, pthread_self()))
	{
		pthread_mutex_lock(&s->command);
		return;
	}
	while (pthread_mutex_trylock(&s->command) != 0)
	{
		struct pollfd wait = { .fd = s->fd, .events = POLLIN };

		if (s->lost)
			usleep(1000);
		else if (poll(&wait, 1, 10) > 0)
			read_some(s);
	}
}

static int tell_server(struct svc_speech* s, const char* format, ...)
{
	char command[512];
	va_list list;
	int n;

	va_start(list, format);
	n = vsnprintf(command, sizeof(command) - 2, format, list);
	va_end(list);
	if (n < 0 || n >= (int) sizeof(command) - 2 || strpbrk(command, "\r\n") != NULL)
		return -1;
	strcat(command, "\r\n");
	return ask(s, NULL, command);
}

struct svc_speech* svc_speech_open(const char* name, svc_speech_fn handler, void* context)
{
	struct svc_speech* s;
	const char* user = getenv("USER");
	char plain[64];
	size_t i;
	int fd = connect_service();

	if (fd < 0)
		return NULL;
	if ((s = calloc(1, sizeof(*s))) == NULL)
	{
		close(fd);
		return NULL;
	}
#ifdef SO_NOSIGPIPE
	{ int one = 1; setsockopt(fd, SOL_SOCKET, SO_NOSIGPIPE, &one, sizeof(one)); }
#endif
	s->fd = fd;
	s->handler = handler;
	s->context = context;
	pthread_mutex_init(&s->command, NULL);
	pthread_mutex_init(&s->lock, NULL);
	pthread_cond_init(&s->changed, NULL);
	pthread_mutex_lock(&s->lock);  /* the reader may not look at itself before it is known */
	if (pthread_create(&s->reader, NULL, read_on, s) != 0)
	{
		pthread_mutex_unlock(&s->lock);
		destroy(s);
		return NULL;
	}
	pthread_mutex_unlock(&s->lock);
	snprintf(plain, sizeof(plain), "%s", name != NULL && name[0] != 0 ? name : "darling");
	for (i = 0; plain[i] != 0; i++)
		if (!isalnum((unsigned char) plain[i]) && plain[i] != '-' && plain[i] != '_')
			plain[i] = '_';
	if (tell_server(s, "SET self CLIENT_NAME %s:%s:main", user != NULL && strpbrk(user, " :\r\n") == NULL && user[0] != 0 ? user : "user", plain) / 100 != 2
		|| tell_server(s, "SET self PRIORITY message") / 100 != 2
		|| tell_server(s, "SET self NOTIFICATION ALL on") / 100 != 2)
	{
		svc_speech_close(s);
		return NULL;
	}
	return s;
}

void svc_speech_close(struct svc_speech* s)
{
	pthread_t reader;

	if (s == NULL)
		return;
	pthread_mutex_lock(&s->lock);
	s->closing = 1;
	reader = s->reader;
	pthread_mutex_unlock(&s->lock);
	send_all(s->fd, "CANCEL self\r\nQUIT\r\n", 19);
	if (pthread_equal(reader, pthread_self()))
	{
		s->freed_by_reader = 1;
		pthread_detach(reader);
		shutdown(s->fd, SHUT_RDWR);
		return;
	}
	shutdown(s->fd, SHUT_RDWR);
	pthread_join(reader, NULL);
	while (s->first != NULL)
	{
		struct event* e = s->first;
		s->first = e->next;
		free(e);
	}
	destroy(s);
}

int svc_speech_say(struct svc_speech* s, const struct svc_utterance* u)
{
	char *markup = svc_speech_markup(u->text), *answer = NULL, *line, *end;
	struct buffer out = { NULL, 0, 0, 0 };
	int code, message = -1;

	if (markup == NULL)
		return -1;
	lock_commands(s);
	/* What a voice or a module refuses is only said another way: these answers are not looked at. */
	if (u->language != NULL && u->voice == NULL)
		tell_server(s, "SET self LANGUAGE %s", u->language);
	if (u->voice != NULL)
		tell_server(s, "SET self SYNTHESIS_VOICE %s", u->voice);
	tell_server(s, "SET self RATE %d", u->rate);
	tell_server(s, "SET self PITCH %d", u->pitch);
	tell_server(s, "SET self VOLUME %d", u->volume);
	tell_server(s, "SET self SSML_MODE on");
	code = tell_server(s, "SPEAK");
	if (code == 230)
	{
		for (line = markup; line != NULL; line = end != NULL ? end + 1 : NULL)
		{
			end = strchr(line, '\n');
			if (line[0] == '.')  /* a dot alone would end the text */
				put_bytes(&out, ".", 1);
			put_bytes(&out, line, end != NULL ? (size_t) (end - line) : strlen(line));
			put_bytes(&out, "\r\n", 2);
		}
		put_bytes(&out, ".\r\n", 3);
		if (!out.failed && ask(s, &answer, out.text) == 225 && answer != NULL && answer[3] == '-')
			message = atoi(answer + 4);
		free(answer);
	}
	pthread_mutex_unlock(&s->command);
	free(out.text);
	free(markup);
	return message;
}

static int simple(struct svc_speech* s, const char* command)
{
	int code;

	lock_commands(s);
	code = tell_server(s, "%s", command);
	pthread_mutex_unlock(&s->command);
	return code / 100 == 2 ? 0 : -1;
}

/* CANCEL also takes back what waits; STOP would only end what is being said now. */
int svc_speech_stop(struct svc_speech* s) { return simple(s, "CANCEL self"); }
int svc_speech_pause(struct svc_speech* s) { return simple(s, "PAUSE self"); }
int svc_speech_resume(struct svc_speech* s) { return simple(s, "RESUME self"); }

int svc_speech_available(void)
{
	int fd = connect_service();

	if (fd < 0)
		return 0;
	close(fd);
	return 1;
}

void svc_speech_free_voices(struct svc_voice* voices, int count)
{
	int i;

	for (i = 0; voices != NULL && i < count; i++)
	{
		free(voices[i].name);
		free(voices[i].language);
	}
	free(voices);
}

/* "en-us", "en_US" and "EN-us" are one language: en-US. */
static char* tidy_language(const char* from)
{
	char* tag = strdup(from);
	char *p, *part;
	int first = 1;

	for (p = part = tag; tag != NULL; p++)
		if (*p == '-' || *p == '_' || *p == 0)
		{
			size_t n = (size_t) (p - part);
			char* q;

			for (q = part; q < p; q++)
				*q = (char) (!first && n == 2 ? toupper((unsigned char) *q) : tolower((unsigned char) *q));
			if (!first && n == 4)
				*part = (char) toupper((unsigned char) *part);  /* a script: Hant */
			first = 0;
			if (*p == 0)
				break;
			*p = '-';
			part = p + 1;
		}
	return tag;
}

struct svc_voice* svc_speech_voices(int* count)
{
	struct svc_speech* s = svc_speech_open("voices", NULL, NULL);
	struct svc_voice *voices = NULL, *more;
	char *answer = NULL, *line, *next;
	int i;

	*count = 0;
	if (s == NULL)
		return NULL;
	ask(s, &answer, "LIST SYNTHESIS_VOICES\r\n");
	svc_speech_close(s);
	for (line = answer; line != NULL && *line != 0; line = next)
	{
		char *language, *variant;

		if ((next = strchr(line, '\n')) != NULL)
			*next++ = 0;
		if (strncmp(line, "249-", 4) != 0 || (language = strchr(line, '\t')) == NULL)
			continue;
		*language++ = 0;
		if ((variant = strchr(language, '\t')) != NULL)
			*variant++ = 0;
		/* espeak-ng's module lists every voice again with every one of its hundred disguises */
		if (variant != NULL && variant[0] != 0 && strcmp(variant, "none") != 0 && strchr(line, '+') != NULL)
			continue;
		for (i = 0; i < *count && strcmp(voices[i].name, line + 4) != 0; i++) {}
		if (i < *count)
			continue;
		if (*count % 64 == 0)
		{
			if ((more = realloc(voices, (size_t) (*count + 64) * sizeof(*voices))) == NULL)
				break;
			voices = more;
		}
		voices[*count].name = strdup(line + 4);
		voices[*count].language = tidy_language(language);
		if (voices[*count].name == NULL || voices[*count].language == NULL)
			break;
		++*count;
	}
	free(answer);
	return voices;
}
