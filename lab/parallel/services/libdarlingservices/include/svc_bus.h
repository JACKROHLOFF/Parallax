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
 * One connection per bus and process, one thread behind it. Every framework that has a Linux service behind it goes
 * through here: typed calls, properties and signals are generated from the services' own interface descriptions
 * (gen/dbusgen.py, xml/, generated/), and stand on the few functions below.
 *
 * Calls may be made from any thread, also from inside a signal handler. Handlers run on the bus thread: hand long work
 * and everything that belongs to the main thread on. Nothing is connected before the first call. When the bus goes
 * away, calls fail with SVC_ERROR_DISCONNECTED and the next one connects again; watches are set up again by themselves.
 */

#ifndef DARLING_SVC_BUS_H_
#define DARLING_SVC_BUS_H_

#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

/* A D-Bus value of any type. type is the D-Bus type code: y b n q i u x t d s o g h, a (array), r (struct), v, e. */
struct svc_value {
	char type;
	union { int64_t i; uint64_t u; double d; char* s; } v;
	char* sig;                 /* arrays: the signature of one element */
	struct svc_value** items;  /* a r e v */
	int count;
};

/* Making values. Each takes ownership of the values that it is given; a NULL among them makes the result NULL. */
struct svc_value* svc_int(char type, int64_t number);
struct svc_value* svc_double(double number);
struct svc_value* svc_text(char type, const char* text);
struct svc_value* svc_array(const char* element_signature);
struct svc_value* svc_struct(void);
struct svc_value* svc_variant(struct svc_value* value);
struct svc_value* svc_strings(char type, const char* const* texts, int count);
struct svc_value* svc_bytes(const void* bytes, int length);
int svc_add(struct svc_value* container, struct svc_value* value);                         /* 0, or -1 and value is freed */
int svc_put(struct svc_value* dictionary, const char* key, struct svc_value* value);       /* into a{sv} */
void svc_value_free(struct svc_value* value);

/* Reading values. All take NULL; a variant is looked through. */
const struct svc_value* svc_plain(const struct svc_value* value);
const struct svc_value* svc_item(const struct svc_value* container, int index);
const struct svc_value* svc_get(const struct svc_value* dictionary, const char* key);
const char* svc_str(const struct svc_value* value);                                        /* "" if it is none */
int64_t svc_num(const struct svc_value* value);
double svc_real(const struct svc_value* value);
char** svc_take_strings(const struct svc_value* array, int* count);                        /* svc_free_strings */
uint8_t* svc_take_bytes(const struct svc_value* array, int* length);                       /* free */
void svc_free_strings(char** strings, int count);

enum svc_bus_kind { SVC_SESSION_BUS = 0, SVC_SYSTEM_BUS = 1 };

struct svc_fault {
	char name[128];     /* the D-Bus error name, or one of the two below */
	char message[256];
};
#define SVC_ERROR_DISCONNECTED "org.darlinghq.Error.Disconnected"
#define SVC_ERROR_REPLY        "org.darlinghq.Error.UnexpectedReply"

/* Whether there is a bus. Connects if need be. */
int svc_bus_available(enum svc_bus_kind bus);
/* Whether the service has an owner or can be started. */
int svc_bus_has_service(enum svc_bus_kind bus, const char* service);

/* arguments: a struct with the arguments (or NULL), consumed. The answer is a struct with the results, or NULL and *fault. */
struct svc_value* svc_call(enum svc_bus_kind bus, const char* service, const char* path, const char* interface, const char* member,
	struct svc_value* arguments, int timeout_ms, struct svc_fault* fault);

typedef void (*svc_signal_fn)(void* context, const char* path, const struct svc_value* arguments);
/* path NULL: from every object. The number (never 0) is for svc_unwatch. After svc_unwatch has returned, no new call of
 * the handler begins; made from another thread, it also waits for one that is under way. */
unsigned svc_watch(enum svc_bus_kind bus, const char* service, const char* path, const char* interface, const char* member,
	svc_signal_fn handler, void* context);
void svc_unwatch(unsigned number);
/* The same, for a context that belongs to the watch: release gets it once the watch is gone, with the bus's lock held. */
unsigned svc_watch_owning(enum svc_bus_kind bus, const char* service, const char* path, const char* interface, const char* member,
	svc_signal_fn handler, void* context, void (*release)(void* context));

/*
 * A request of the desktop portal: the call answers at once with a handle, and the person's answer comes later as a signal.
 * arguments come without the options, which are given by themselves: this adds handle_token. done is called exactly
 * once, on the bus thread: response 0 is done, 1 is cancelled by the person, 2 ended some other way, -1 never got there
 * (then results is NULL and fault says why).
 */
typedef void (*svc_portal_fn)(void* context, int response, const struct svc_value* results, const struct svc_fault* fault);
void svc_portal_request(const char* interface, const char* member, struct svc_value* arguments, struct svc_value* options,
	svc_portal_fn done, void* context);
/* The version property of a portal interface, 0 if the desktop has none. */
unsigned svc_portal_version(const char* interface);

#ifdef __cplusplus
}
#endif
#endif
