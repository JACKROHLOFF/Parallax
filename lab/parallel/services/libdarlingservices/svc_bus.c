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

#include "svc_bus.h"
#include "darling_dbus.h"

#include <errno.h>
#include <fcntl.h>
#include <poll.h>
#include <pthread.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

#define PORTAL_SERVICE "org.freedesktop.portal.Desktop"
#define PORTAL_PATH "/org/freedesktop/portal/desktop"
#define PORTAL_REQUEST "org.freedesktop.portal.Request"
#define DEFAULT_TIMEOUT_MS 10000
#define DEEPEST 32

/* ---- values ---- */

static struct svc_value* new_value(char type)
{
	struct svc_value* value = calloc(1, sizeof(*value));

	if (value != NULL)
		value->type = type;
	return value;
}

void svc_value_free(struct svc_value* value)
{
	int i;

	if (value == NULL)
		return;
	if (value->type == 's' || value->type == 'o' || value->type == 'g')
		free(value->v.s);
	for (i = 0; i < value->count; i++)
		svc_value_free(value->items[i]);
	free(value->items);
	free(value->sig);
	free(value);
}

struct svc_value* svc_int(char type, int64_t number)
{
	struct svc_value* value = new_value(type);

	if (value != NULL)
		value->v.i = number;
	return value;
}

struct svc_value* svc_double(double number)
{
	struct svc_value* value = new_value('d');

	if (value != NULL)
		value->v.d = number;
	return value;
}

/* D-Bus texts are UTF-8 without a NUL; libdbus ends the process when it is handed another. */
static int valid_utf8(const char* text)
{
	const unsigned char* p = (const unsigned char*) text;

	while (*p != 0)
	{
		unsigned int c = *p++, more = c < 0x80 ? 0 : c >= 0xc2 && c < 0xe0 ? 1 : c >= 0xe0 && c < 0xf0 ? 2 : c >= 0xf0 && c < 0xf5 ? 3 : 9;
		unsigned int code = more == 0 ? c : more == 1 ? c & 0x1f : more == 2 ? c & 0x0f : c & 0x07, k;

		if (more == 9)
			return 0;
		for (k = 0; k < more; k++, p++)
		{
			if ((*p & 0xc0) != 0x80)
				return 0;
			code = code << 6 | (*p & 0x3f);
		}
		if ((more == 2 && (code < 0x800 || (code >= 0xd800 && code < 0xe000))) || (more == 3 && (code < 0x10000 || code > 0x10ffff)))
			return 0;
	}
	return 1;
}

static int valid_path(const char* path)
{
	const char* p;

	if (path[0] != '/')
		return 0;
	if (path[1] == 0)
		return 1;
	for (p = path + 1; *p != 0; p++)
		if (!((*p >= 'a' && *p <= 'z') || (*p >= 'A' && *p <= 'Z') || (*p >= '0' && *p <= '9') || *p == '_' || (*p == '/' && p[-1] != '/')))
			return 0;
	return p[-1] != '/';
}

struct svc_value* svc_text(char type, const char* text)
{
	struct svc_value* value;

	if (text == NULL || !valid_utf8(text) || (type == 'o' && !valid_path(text)))
		return NULL;
	value = new_value(type);
	if (value != NULL && (value->v.s = strdup(text)) == NULL)
	{
		free(value);
		return NULL;
	}
	return value;
}

struct svc_value* svc_array(const char* element_signature)
{
	struct svc_value* value = new_value('a');

	if (value != NULL && (value->sig = strdup(element_signature)) == NULL)
	{
		free(value);
		return NULL;
	}
	return value;
}

struct svc_value* svc_struct(void)
{
	return new_value('r');
}

int svc_add(struct svc_value* container, struct svc_value* value)
{
	struct svc_value** items;

	if (container == NULL || value == NULL)
	{
		svc_value_free(value);
		return -1;
	}
	if (container->count % 16 == 0)
	{
		items = realloc(container->items, (size_t) (container->count + 16) * sizeof(*items));
		if (items == NULL)
		{
			svc_value_free(value);
			return -1;
		}
		container->items = items;
	}
	container->items[container->count++] = value;
	return 0;
}

struct svc_value* svc_variant(struct svc_value* value)
{
	struct svc_value* variant;

	if (value == NULL)
		return NULL;
	variant = new_value('v');
	if (svc_add(variant, value) != 0)
	{
		svc_value_free(variant);
		return NULL;
	}
	return variant;
}

struct svc_value* svc_strings(char type, const char* const* texts, int count)
{
	char sig[2] = { type, 0 };
	struct svc_value* array = svc_array(sig);
	int i;

	for (i = 0; i < count; i++)
		if (svc_add(array, svc_text(type, texts[i])) != 0)
		{
			svc_value_free(array);
			return NULL;
		}
	return array;
}

struct svc_value* svc_bytes(const void* bytes, int length)
{
	struct svc_value* array = svc_array("y");
	int i;

	for (i = 0; i < length; i++)
		if (svc_add(array, svc_int('y', ((const uint8_t*) bytes)[i])) != 0)
		{
			svc_value_free(array);
			return NULL;
		}
	return array;
}

int svc_put(struct svc_value* dictionary, const char* key, struct svc_value* value)
{
	struct svc_value* entry = new_value('e');

	if (dictionary == NULL || value == NULL || svc_add(entry, svc_text('s', key)) != 0)
	{
		svc_value_free(value);
		svc_value_free(entry);
		return -1;
	}
	if (svc_add(entry, svc_variant(value)) != 0)
	{
		svc_value_free(entry);
		return -1;
	}
	return svc_add(dictionary, entry);
}

const struct svc_value* svc_plain(const struct svc_value* value)
{
	while (value != NULL && value->type == 'v')
		value = value->count > 0 ? value->items[0] : NULL;
	return value;
}

const struct svc_value* svc_item(const struct svc_value* container, int index)
{
	container = svc_plain(container);
	return container != NULL && index >= 0 && index < container->count ? container->items[index] : NULL;
}

const struct svc_value* svc_get(const struct svc_value* dictionary, const char* key)
{
	int i;

	dictionary = svc_plain(dictionary);
	for (i = 0; dictionary != NULL && i < dictionary->count; i++)
		if (dictionary->items[i]->type == 'e' && strcmp(svc_str(svc_item(dictionary->items[i], 0)), key) == 0)
			return svc_plain(svc_item(dictionary->items[i], 1));
	return NULL;
}

const char* svc_str(const struct svc_value* value)
{
	value = svc_plain(value);
	return value != NULL && (value->type == 's' || value->type == 'o' || value->type == 'g') ? value->v.s : "";
}

int64_t svc_num(const struct svc_value* value)
{
	value = svc_plain(value);
	if (value == NULL || strchr("ybnqiuxth", value->type) == NULL)
		return value != NULL && value->type == 'd' ? (int64_t) value->v.d : 0;
	return value->v.i;
}

double svc_real(const struct svc_value* value)
{
	value = svc_plain(value);
	return value != NULL && value->type == 'd' ? value->v.d : (double) svc_num(value);
}

char** svc_take_strings(const struct svc_value* array, int* count)
{
	char** texts;
	int i;

	*count = 0;
	array = svc_plain(array);
	if (array == NULL || array->type != 'a' || (texts = calloc((size_t) array->count + 1, sizeof(*texts))) == NULL)
		return NULL;
	for (i = 0; i < array->count; i++)
		if ((texts[i] = strdup(svc_str(array->items[i]))) == NULL)
		{
			svc_free_strings(texts, i);
			return NULL;
		}
	*count = array->count;
	return texts;
}

uint8_t* svc_take_bytes(const struct svc_value* array, int* length)
{
	uint8_t* bytes;
	int i;

	*length = 0;
	array = svc_plain(array);
	if (array == NULL || array->type != 'a' || strcmp(array->sig, "y") != 0 || (bytes = malloc((size_t) array->count + 1)) == NULL)
		return NULL;
	for (i = 0; i < array->count; i++)
		bytes[i] = (uint8_t) array->items[i]->v.u;
	bytes[array->count] = 0;
	*length = array->count;
	return bytes;
}

void svc_free_strings(char** strings, int count)
{
	int i;

	for (i = 0; strings != NULL && i < count; i++)
		free(strings[i]);
	free(strings);
}

/* ---- values on the wire ---- */

static int signature_of(const struct svc_value* value, char* out, size_t size, int depth)
{
	size_t used = 0;
	int i, n;

	if (depth > DEEPEST)
		return -1;
	switch (value->type)
	{
	case 'a':
		n = snprintf(out, size, "a%s", value->sig);
		return n < 0 || (size_t) n >= size ? -1 : n;
	case 'r': case 'e':
		if (size < 3)
			return -1;
		out[used++] = value->type == 'r' ? '(' : '{';
		for (i = 0; i < value->count; i++)
		{
			if ((n = signature_of(value->items[i], out + used, size - used, depth + 1)) < 0)
				return -1;
			used += (size_t) n;
		}
		if (used + 2 > size)
			return -1;
		out[used++] = value->type == 'r' ? ')' : '}';
		out[used] = 0;
		return (int) used;
	default:
		if (size < 2)
			return -1;
		out[0] = value->type;
		out[1] = 0;
		return 1;
	}
}

static int append(const struct darling_dbus* api, DBusMessageIter* to, const struct svc_value* value, int depth)
{
	DBusMessageIter inside;
	char sig[256];
	const char* contained = NULL;
	int i, ok = 1, kind;

	if (value == NULL || depth > DEEPEST)
		return 0;
	switch (value->type)
	{
	case 'y': { uint8_t x = (uint8_t) value->v.u; return api->message_iter_append_basic(to, 'y', &x); }
	case 'b': { dbus_bool_t x = value->v.i != 0; return api->message_iter_append_basic(to, 'b', &x); }
	case 'n': { dbus_int16_t x = (dbus_int16_t) value->v.i; return api->message_iter_append_basic(to, 'n', &x); }
	case 'q': { dbus_uint16_t x = (dbus_uint16_t) value->v.u; return api->message_iter_append_basic(to, 'q', &x); }
	case 'i': { dbus_int32_t x = (dbus_int32_t) value->v.i; return api->message_iter_append_basic(to, 'i', &x); }
	case 'u': { dbus_uint32_t x = (dbus_uint32_t) value->v.u; return api->message_iter_append_basic(to, 'u', &x); }
	case 'x': { dbus_int64_t x = value->v.i; return api->message_iter_append_basic(to, 'x', &x); }
	case 't': { dbus_uint64_t x = value->v.u; return api->message_iter_append_basic(to, 't', &x); }
	case 'd': { double x = value->v.d; return api->message_iter_append_basic(to, 'd', &x); }
	case 'h': { int x = (int) value->v.i; return x >= 0 && api->message_iter_append_basic(to, 'h', &x); }
	case 's': case 'o': case 'g': return api->message_iter_append_basic(to, value->type, &value->v.s);
	case 'a': contained = value->sig; break;
	case 'v':
		if (value->count != 1 || signature_of(value->items[0], sig, sizeof(sig), 0) < 0)
			return 0;
		contained = sig;
		break;
	case 'r': case 'e': break;
	default: return 0;
	}
	kind = value->type;   /* libdbus's codes for containers are the same letters */
	if (!api->message_iter_open_container(to, kind, contained, &inside))
		return 0;
	for (i = 0; ok && i < value->count; i++)
	{
		/* An element of another type than the array says would end the process in libdbus. */
		if (value->type == 'a' && (signature_of(value->items[i], sig, sizeof(sig), 0) < 0 || strcmp(sig, value->sig) != 0))
			ok = 0;
		else
			ok = append(api, &inside, value->items[i], depth + 1);
	}
	return api->message_iter_close_container(to, &inside) && ok;
}

static struct svc_value* read_one(const struct darling_dbus* api, DBusMessageIter* from, int depth);

static struct svc_value* read_all(const struct darling_dbus* api, DBusMessageIter* from, char type, int depth)
{
	struct svc_value* container = new_value(type);

	while (container != NULL && api->message_iter_get_arg_type(from) != DBUS_TYPE_INVALID)
	{
		if (svc_add(container, read_one(api, from, depth + 1)) != 0)
		{
			svc_value_free(container);
			return NULL;
		}
		api->message_iter_next(from);
	}
	return container;
}

static struct svc_value* read_one(const struct darling_dbus* api, DBusMessageIter* from, int depth)
{
	int type = api->message_iter_get_arg_type(from);
	DBusMessageIter inside;
	struct svc_value* value;
	union { uint8_t y; dbus_bool_t b; dbus_int16_t n; dbus_uint16_t q; dbus_int32_t i; dbus_uint32_t u; dbus_int64_t x; dbus_uint64_t t; double d; const char* s; int h; } basic;

	if (depth > DEEPEST)
		return NULL;
	memset(&basic, 0, sizeof(basic));
	switch (type)
	{
	case 'a': case 'r': case 'e': case 'v':
		api->message_iter_recurse(from, &inside);
		value = read_all(api, &inside, (char) type, depth);
		if (value != NULL && type == 'a')
		{
			char sig[256] = "";
			/* An empty array keeps no element type: only a reader of the whole signature could say it, and nobody asks. */
			if (value->count > 0 && signature_of(value->items[0], sig, sizeof(sig), 0) < 0)
				sig[0] = 0;
			value->sig = strdup(sig);
			if (value->sig == NULL)
			{
				svc_value_free(value);
				value = NULL;
			}
		}
		return value;
	}
	api->message_iter_get_basic(from, &basic);
	switch (type)
	{
	case 'y': return svc_int('y', basic.y);
	case 'b': return svc_int('b', basic.b != 0);
	case 'n': return svc_int('n', basic.n);
	case 'q': return svc_int('q', basic.q);
	case 'i': return svc_int('i', basic.i);
	case 'u': return svc_int('u', basic.u);
	case 'x': return svc_int('x', basic.x);
	case 't': return svc_int('t', (int64_t) basic.t);
	case 'd': return svc_double(basic.d);
	case 'h': return svc_int('h', basic.h);
	case 's': case 'o': case 'g': return svc_text((char) type, basic.s);
	}
	return NULL;
}

/* ---- the connection and its thread ---- */

struct watch {
	unsigned number;
	char *service, *path, *interface, *member;
	svc_signal_fn handler;
	void* context;
	void (*release)(void* context);
	int gone;
	struct watch* next;
};

struct job {
	void (*run)(struct job* job);
	int done, detached;
	struct job* next;
	/* a call */
	enum svc_bus_kind bus;
	const char *service, *path, *interface, *member;
	struct svc_value *arguments, *reply;
	int timeout_ms;
	struct svc_fault fault;
	void* context;
};

struct bus {
	pthread_mutex_t lock;
	pthread_cond_t changed;
	pthread_t thread;
	int started, wake[2];
	struct job *first, *last;
	struct watch *watches, *running;
	DBusConnection* connection;  /* the bus thread's alone */
};

static struct bus buses[2] = {
	{ .lock = PTHREAD_MUTEX_INITIALIZER, .changed = PTHREAD_COND_INITIALIZER },
	{ .lock = PTHREAD_MUTEX_INITIALIZER, .changed = PTHREAD_COND_INITIALIZER },
};
static unsigned next_number;

static void set_fault(struct svc_fault* fault, const char* name, const char* message)
{
	if (fault == NULL)
		return;
	snprintf(fault->name, sizeof(fault->name), "%s", name != NULL ? name : "");
	snprintf(fault->message, sizeof(fault->message), "%s", message != NULL ? message : "");
}

static char* bus_address(const struct darling_dbus* api, enum svc_bus_kind kind)
{
	const char* address = getenv(kind == SVC_SESSION_BUS ? "DBUS_SESSION_BUS_ADDRESS" : "DBUS_SYSTEM_BUS_ADDRESS");
	const char* runtime = getenv("XDG_RUNTIME_DIR");
	char path[1024];
	char *escaped, *made = NULL;

	if (address != NULL && address[0] != 0)
		return strdup(address);
	if (kind == SVC_SYSTEM_BUS)
		return strdup("unix:path=/run/dbus/system_bus_socket;unix:path=/var/run/dbus/system_bus_socket");
	if (runtime == NULL || runtime[0] != '/' || snprintf(path, sizeof(path), "%s/bus", runtime) >= (int) sizeof(path))
		return NULL;
	escaped = api->address_escape_value(path);
	if (escaped != NULL && asprintf(&made, "unix:path=%s", escaped) < 0)
		made = NULL;
	api->free(escaped);
	return made;
}

static void add_match(struct bus* bus, const struct darling_dbus* api, const struct watch* watch)
{
	char rule[1024];
	int used = snprintf(rule, sizeof(rule), "type='signal',sender='%s',interface='%s',member='%s'", watch->service, watch->interface, watch->member);

	if (watch->path != NULL && used < (int) sizeof(rule))
		used += snprintf(rule + used, sizeof(rule) - (size_t) used, ",path='%s'", watch->path);
	if (used < (int) sizeof(rule))
		api->bus_add_match(bus->connection, rule, NULL);
	/* Rules stay when a watch ends: a few signals more to throw away, and no counting of who shares one. */
}

static void hang_up(struct bus* bus, const struct darling_dbus* api)
{
	if (bus->connection == NULL)
		return;
	api->connection_close(bus->connection);
	api->connection_unref(bus->connection);
	bus->connection = NULL;
}

static int connect_bus(struct bus* bus, const struct darling_dbus* api)
{
	DBusError error;
	struct watch* watch;
	char* address;

	if (api == NULL)
		return 0;
	if (bus->connection != NULL && api->connection_get_is_connected(bus->connection))
		return 1;
	hang_up(bus, api);
	if ((address = bus_address(api, (enum svc_bus_kind) (bus - buses))) == NULL)
		return 0;
	api->error_init(&error);
	bus->connection = api->connection_open_private(address, &error);
	free(address);
	if (bus->connection != NULL)
	{
		api->connection_set_exit_on_disconnect(bus->connection, 0);
		if (!api->bus_register(bus->connection, &error))
			hang_up(bus, api);
	}
	api->error_free(&error);
	if (bus->connection == NULL)
		return 0;
	pthread_mutex_lock(&bus->lock);
	for (watch = bus->watches; watch != NULL; watch = watch->next)
		add_match(bus, api, watch);
	pthread_mutex_unlock(&bus->lock);
	return 1;
}

/* A signal's sender is a unique name; the service was asked for by its well-known one, and the bus has matched it. Two
 * services that send the same signal from the same path aren't told apart here: no interface in xml/ has two. */
static void deliver(struct bus* bus, const struct darling_dbus* api, DBusMessage* message)
{
	const char *path = api->message_get_path(message), *interface = api->message_get_interface(message), *member = api->message_get_member(message);
	struct svc_value* arguments = NULL;
	DBusMessageIter from;
	struct watch* watch;
	unsigned after = 0;

	if (path == NULL || interface == NULL || member == NULL)
		return;
	for (;;)
	{
		struct watch* best = NULL;

		pthread_mutex_lock(&bus->lock);
		bus->running = NULL;
		pthread_cond_broadcast(&bus->changed);
		for (watch = bus->watches; watch != NULL; watch = watch->next)  /* in the order in which they were made */
			if (!watch->gone && watch->number > after && (best == NULL || watch->number < best->number) && strcmp(watch->interface, interface) == 0
				&& strcmp(watch->member, member) == 0 && (watch->path == NULL || strcmp(watch->path, path) == 0))
				best = watch;
		bus->running = best;
		pthread_mutex_unlock(&bus->lock);
		if (best == NULL)
			break;
		after = best->number;
		if (arguments == NULL)
		{
			if (api->message_iter_init(message, &from))
				arguments = read_all(api, &from, 'r', 0);
			else
				arguments = svc_struct();
		}
		best->handler(best->context, path, arguments);
	}
	svc_value_free(arguments);
}

static void drain(struct bus* bus, const struct darling_dbus* api)
{
	DBusMessage* message;

	while (bus->connection != NULL && (message = api->connection_pop_message(bus->connection)) != NULL)
	{
		if (api->message_get_type(message) == DBUS_MESSAGE_TYPE_SIGNAL)
			deliver(bus, api, message);
		api->message_unref(message);
	}
}

static void sweep_watches(struct bus* bus)
{
	struct watch** at;

	pthread_mutex_lock(&bus->lock);
	for (at = &bus->watches; *at != NULL; )
	{
		struct watch* watch = *at;
		if (!watch->gone) { at = &watch->next; continue; }
		*at = watch->next;
		if (watch->release != NULL)
			watch->release(watch->context);
		free(watch->service); free(watch->path); free(watch->interface); free(watch->member);
		free(watch);
	}
	pthread_mutex_unlock(&bus->lock);
}

static void* serve(void* argument)
{
	struct bus* bus = argument;
	const struct darling_dbus* api = darling_dbus_get(DARLING_DBUS_HOST_FALLBACK);
	sigset_t all;

	sigfillset(&all);
	pthread_sigmask(SIG_BLOCK, &all, NULL);
	for (;;)
	{
		struct pollfd wait[2] = { { .fd = bus->wake[0], .events = POLLIN }, { .fd = -1, .events = POLLIN } };
		struct job* job;
		char byte[64];

		pthread_mutex_lock(&bus->lock);
		if ((job = bus->first) != NULL && (bus->first = job->next) == NULL)
			bus->last = NULL;
		pthread_mutex_unlock(&bus->lock);
		if (job != NULL)
		{
			job->run(job);
			if (job->detached)
				free(job);
			else
			{
				pthread_mutex_lock(&bus->lock);
				job->done = 1;
				pthread_cond_broadcast(&bus->changed);
				pthread_mutex_unlock(&bus->lock);
			}
		}
		drain(bus, api);
		sweep_watches(bus);
		if (job != NULL)
			continue;
		if (bus->connection != NULL && !api->connection_get_is_connected(bus->connection))
		{
			int watched;

			hang_up(bus, api);
			pthread_mutex_lock(&bus->lock);
			watched = bus->watches != NULL;
			pthread_mutex_unlock(&bus->lock);
			if (watched)
				connect_bus(bus, api);  /* once: a bus that is gone for good is not worth a timer */
		}
		if (bus->connection != NULL)
			api->connection_get_unix_fd(bus->connection, &wait[1].fd);
		if (poll(wait, 2, -1) < 0 && errno != EINTR)
			usleep(100000);
		if (wait[0].revents != 0)
			while (read(bus->wake[0], byte, sizeof(byte)) > 0) {}
		if (bus->connection != NULL && wait[1].revents != 0)
			api->connection_read_write(bus->connection, 0);
	}
	return NULL;
}

static int on_thread(struct bus* bus)
{
	return bus->started && pthread_equal(bus->thread, pthread_self());
}

/* Puts the job into the thread's queue; the lock is held. */
static int queue(struct bus* bus, struct job* job)
{
	if (!bus->started)
	{
		if (pipe(bus->wake) != 0)
			return -1;
		fcntl(bus->wake[0], F_SETFL, O_NONBLOCK);
		fcntl(bus->wake[1], F_SETFL, O_NONBLOCK);
		fcntl(bus->wake[0], F_SETFD, FD_CLOEXEC);
		fcntl(bus->wake[1], F_SETFD, FD_CLOEXEC);
		if (pthread_create(&bus->thread, NULL, serve, bus) != 0)
		{
			close(bus->wake[0]);
			close(bus->wake[1]);
			return -1;
		}
		pthread_detach(bus->thread);
		bus->started = 1;
	}
	job->next = NULL;
	if (bus->last != NULL)
		bus->last->next = job;
	else
		bus->first = job;
	bus->last = job;
	(void) !write(bus->wake[1], "", 1);
	return 0;
}

static void perform(struct bus* bus, struct job* job)
{
	int here;

	pthread_mutex_lock(&bus->lock);
	here = on_thread(bus);
	if (!here)
	{
		if (queue(bus, job) != 0)
			set_fault(&job->fault, SVC_ERROR_DISCONNECTED, "no thread for the bus");
		else
			while (!job->done)
				pthread_cond_wait(&bus->changed, &bus->lock);
	}
	pthread_mutex_unlock(&bus->lock);
	if (here)
		job->run(job);
}

static void run_call(struct job* job)
{
	struct bus* bus = &buses[job->bus];
	const struct darling_dbus* api = darling_dbus_get(DARLING_DBUS_HOST_FALLBACK);
	DBusMessage *message = NULL, *reply = NULL;
	DBusMessageIter args;
	DBusError error;
	int i, ok;

	if (!connect_bus(bus, api))
	{
		set_fault(&job->fault, SVC_ERROR_DISCONNECTED, "the bus can't be reached");
		return;
	}
	if (job->member == NULL)  /* only to connect */
	{
		job->reply = svc_struct();
		return;
	}
	message = api->message_new_method_call(job->service, job->path, job->interface, job->member);
	ok = message != NULL;
	if (ok)
	{
		api->message_iter_init_append(message, &args);
		for (i = 0; ok && job->arguments != NULL && i < job->arguments->count; i++)
			ok = append(api, &args, job->arguments->items[i], 0);
	}
	if (!ok)
	{
		if (message != NULL)
			api->message_unref(message);
		set_fault(&job->fault, "org.freedesktop.DBus.Error.InvalidArgs", "the arguments can't be sent");
		return;
	}
	api->error_init(&error);
	reply = api->connection_send_with_reply_and_block(bus->connection, message, job->timeout_ms > 0 ? job->timeout_ms : DEFAULT_TIMEOUT_MS, &error);
	api->message_unref(message);
	if (reply == NULL)
	{
		if (!api->connection_get_is_connected(bus->connection))
			set_fault(&job->fault, SVC_ERROR_DISCONNECTED, error.message);
		else
			set_fault(&job->fault, error.name, error.message);
		api->error_free(&error);
		return;
	}
	if (api->message_iter_init(reply, &args))
		job->reply = read_all(api, &args, 'r', 0);
	else
		job->reply = svc_struct();
	api->message_unref(reply);
	if (job->reply == NULL)
		set_fault(&job->fault, SVC_ERROR_REPLY, "the answer can't be read");
}

struct svc_value* svc_call(enum svc_bus_kind kind, const char* service, const char* path, const char* interface, const char* member,
	struct svc_value* arguments, int timeout_ms, struct svc_fault* fault)
{
	struct job job = { .run = run_call, .bus = kind, .service = service, .path = path, .interface = interface, .member = member,
		.arguments = arguments, .timeout_ms = timeout_ms };

	if (member != NULL && (path == NULL || !valid_path(path)))
		set_fault(&job.fault, "org.freedesktop.DBus.Error.InvalidArgs", "no object path");
	else
		perform(&buses[kind], &job);
	svc_value_free(arguments);
	if (fault != NULL)
		*fault = job.fault;
	return job.reply;
}

int svc_bus_available(enum svc_bus_kind kind)
{
	struct svc_value* answer = svc_call(kind, NULL, NULL, NULL, NULL, NULL, 0, NULL);
	int there = answer != NULL;

	svc_value_free(answer);
	return there;
}

int svc_bus_has_service(enum svc_bus_kind kind, const char* service)
{
	struct svc_value *arguments = svc_struct(), *answer;
	int there, i;

	if (svc_add(arguments, svc_text('s', service)) != 0)
	{
		svc_value_free(arguments);
		return 0;
	}
	answer = svc_call(kind, "org.freedesktop.DBus", "/org/freedesktop/DBus", "org.freedesktop.DBus", "NameHasOwner", arguments, 0, NULL);
	there = svc_num(svc_item(answer, 0)) != 0;
	svc_value_free(answer);
	if (there)
		return 1;
	answer = svc_call(kind, "org.freedesktop.DBus", "/org/freedesktop/DBus", "org.freedesktop.DBus", "ListActivatableNames", NULL, 0, NULL);
	for (i = 0; !there && svc_item(svc_item(answer, 0), i) != NULL; i++)
		there = strcmp(svc_str(svc_item(svc_item(answer, 0), i)), service) == 0;
	svc_value_free(answer);
	return there;
}

static void run_watch(struct job* job)
{
	struct bus* bus = &buses[job->bus];
	const struct darling_dbus* api = darling_dbus_get(DARLING_DBUS_HOST_FALLBACK);
	struct watch* watch = job->context;
	int connected = bus->connection != NULL && api != NULL && api->connection_get_is_connected(bus->connection);

	pthread_mutex_lock(&bus->lock);
	watch->next = bus->watches;
	bus->watches = watch;
	pthread_mutex_unlock(&bus->lock);
	if (connected)
		add_match(bus, api, watch);
	else
		connect_bus(bus, api);  /* sets up every watch */
}

unsigned svc_watch(enum svc_bus_kind kind, const char* service, const char* path, const char* interface, const char* member,
	svc_signal_fn handler, void* context)
{
	return svc_watch_owning(kind, service, path, interface, member, handler, context, NULL);
}

unsigned svc_watch_owning(enum svc_bus_kind kind, const char* service, const char* path, const char* interface, const char* member,
	svc_signal_fn handler, void* context, void (*release)(void* context))
{
	struct watch* watch = calloc(1, sizeof(*watch));
	struct job job = { .run = run_watch, .bus = kind, .context = watch };
	unsigned number;

	if (watch == NULL)
		return 0;
	watch->service = strdup(service);
	watch->path = path != NULL ? strdup(path) : NULL;
	watch->interface = strdup(interface);
	watch->member = strdup(member);
	watch->handler = handler;
	watch->context = context;
	watch->release = release;
	number = watch->number = __atomic_add_fetch(&next_number, 1, __ATOMIC_RELAXED);
	perform(&buses[kind], &job);
	return number;
}

void svc_unwatch(unsigned number)
{
	int kind;

	for (kind = 0; number != 0 && kind < 2; kind++)
	{
		struct bus* bus = &buses[kind];
		struct watch* watch;

		pthread_mutex_lock(&bus->lock);
		for (watch = bus->watches; watch != NULL && watch->number != number; watch = watch->next) {}
		if (watch != NULL)
		{
			watch->gone = 1;  /* the bus thread frees it */
			while (!on_thread(bus) && bus->running == watch)
				pthread_cond_wait(&bus->changed, &bus->lock);
			(void) !write(bus->wake[1], "", 1);
		}
		pthread_mutex_unlock(&bus->lock);
	}
}

/* ---- the desktop portal ---- */

struct portal {
	char *interface, *member;
	struct svc_value* arguments;
	svc_portal_fn done;
	void* context;
	unsigned watch;
	int answered;
};

static void portal_free(struct portal* portal)
{
	free(portal->interface);
	free(portal->member);
	svc_value_free(portal->arguments);
	free(portal);
}

static void portal_response(void* context, const char* path, const struct svc_value* arguments)
{
	struct portal* portal = context;

	(void) path;
	if (portal->answered)
		return;
	portal->answered = 1;
	portal->done(portal->context, (int) svc_num(svc_item(arguments, 0)), svc_item(arguments, 1), NULL);
	svc_unwatch(portal->watch);
	portal_free(portal);
}

/* On the bus thread: the answer to the call and the Response signal can't overtake each other here. */
static void run_portal(struct job* job)
{
	struct portal* portal = job->context;
	const struct darling_dbus* api = darling_dbus_get(DARLING_DBUS_HOST_FALLBACK);
	struct bus* bus = &buses[SVC_SESSION_BUS];
	struct svc_value *options, *answer;
	struct svc_fault fault = { "", "" };
	static unsigned count;
	char token[64], path[512], *p;
	const char *unique, *handle;

	if (!connect_bus(bus, api))
	{
		set_fault(&fault, SVC_ERROR_DISCONNECTED, "the session bus can't be reached");
		portal->done(portal->context, -1, NULL, &fault);
		portal_free(portal);
		return;
	}
	/* The path is known beforehand, so that the watch stands before the desktop can answer. */
	snprintf(token, sizeof(token), "darling%d_%u", (int) getpid(), ++count);
	unique = api->bus_get_unique_name(bus->connection);
	snprintf(path, sizeof(path), PORTAL_PATH "/request/%s/%s", unique != NULL && unique[0] == ':' ? unique + 1 : "", token);
	for (p = path; *p != 0; p++)
		if (*p == '.')
			*p = '_';
	options = portal->arguments->items[portal->arguments->count - 1];
	svc_put(options, "handle_token", svc_text('s', token));
	portal->watch = svc_watch(SVC_SESSION_BUS, PORTAL_SERVICE, path, PORTAL_REQUEST, "Response", portal_response, portal);
	answer = svc_call(SVC_SESSION_BUS, PORTAL_SERVICE, PORTAL_PATH, portal->interface, portal->member, portal->arguments, 25000, &fault);
	portal->arguments = NULL;
	if (answer == NULL)
	{
		svc_unwatch(portal->watch);
		portal->done(portal->context, -1, NULL, &fault);
		portal_free(portal);
		return;
	}
	handle = svc_str(svc_item(answer, 0));
	if (strcmp(handle, path) != 0 && valid_path(handle))  /* portals before 0.9 name the path themselves */
	{
		svc_unwatch(portal->watch);
		portal->watch = svc_watch(SVC_SESSION_BUS, PORTAL_SERVICE, handle, PORTAL_REQUEST, "Response", portal_response, portal);
	}
	svc_value_free(answer);
}

void svc_portal_request(const char* interface, const char* member, struct svc_value* arguments, struct svc_value* options,
	svc_portal_fn done, void* context)
{
	struct portal* portal = calloc(1, sizeof(*portal));
	struct job* job = calloc(1, sizeof(*job));
	struct bus* bus = &buses[SVC_SESSION_BUS];
	struct svc_fault fault;
	int queued = -1;

	if (options == NULL)
		options = svc_array("{sv}");
	if (arguments == NULL)
		arguments = svc_struct();
	if (svc_add(arguments, options) == 0 && portal != NULL && job != NULL)
	{
		portal->interface = strdup(interface);
		portal->member = strdup(member);
		portal->arguments = arguments;
		portal->done = done;
		portal->context = context;
		job->run = run_portal;
		job->detached = 1;
		job->context = portal;
		pthread_mutex_lock(&bus->lock);
		queued = queue(bus, job);
		pthread_mutex_unlock(&bus->lock);
		if (queued == 0)
			return;
	}
	set_fault(&fault, SVC_ERROR_DISCONNECTED, "the request can't be made");
	done(context, -1, NULL, &fault);
	if (portal != NULL && portal->arguments != NULL)
		portal_free(portal);
	else
	{
		svc_value_free(arguments);
		free(portal);
	}
	free(job);
}

unsigned svc_portal_version(const char* interface)
{
	struct svc_value *arguments = svc_struct(), *answer;
	unsigned version;

	svc_add(arguments, svc_text('s', interface));
	svc_add(arguments, svc_text('s', "version"));
	answer = svc_call(SVC_SESSION_BUS, PORTAL_SERVICE, PORTAL_PATH, "org.freedesktop.DBus.Properties", "Get", arguments, 5000, NULL);
	version = (unsigned) svc_num(svc_item(answer, 0));
	svc_value_free(answer);
	return version;
}
