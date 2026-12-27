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
 * iCalendar (RFC 5545) and vCard (RFC 6350, 2426) are one way of writing: components of lines, a line being a name, parameters
 * and a value. This reads and writes that and keeps what it doesn't know, so that a file that another program has made
 * comes back whole after one thing in it has changed.
 */
#ifndef DARLING_SVC_CARD_H_
#define DARLING_SVC_CARD_H_

#include <stddef.h>

#ifdef __cplusplus
extern "C" {
#endif

struct svc_line {
	char* group;             /* item1 of "item1.TEL", or NULL */
	char* name;              /* in capitals */
	char** parameters;       /* name, value, name, value; the names in capitals */
	int parameter_count;     /* pairs */
	char* value;             /* as written: escapes and all */
};

struct svc_component {
	char* name;              /* VEVENT; "" for the file around them */
	struct svc_line** lines;
	int line_count;
	struct svc_component** children;
	int child_count;
};

/* Reads any text; what makes no sense is left out. NULL only without memory. */
struct svc_component* svc_card_parse(const char* text, size_t length);
/* With CR LF, folded at 75 bytes between characters. free(). */
char* svc_card_write(const struct svc_component* component, size_t* length);
struct svc_component* svc_component_new(const char* name);
struct svc_component* svc_component_copy(const struct svc_component* component);
void svc_component_free(struct svc_component* component);
int svc_component_add(struct svc_component* parent, struct svc_component* child);       /* the child is the parent's from now on, or freed */
struct svc_component* svc_component_take(struct svc_component* parent, int index);      /* out of it */
struct svc_component* svc_component_find(const struct svc_component* parent, const char* name, int index);

/* The index-th line of the name, or NULL */
struct svc_line* svc_line_find(const struct svc_component* component, const char* name, int index);
/* Adds a line with a value that is written as it is */
struct svc_line* svc_line_add(struct svc_component* component, const char* name, const char* value);
void svc_line_remove(struct svc_component* component, const char* name);                /* every one */
void svc_line_remove_one(struct svc_component* component, struct svc_line* line);
const char* svc_line_parameter(const struct svc_line* line, const char* name);          /* the first, or NULL */
int svc_line_has(const struct svc_line* line, const char* name, const char* value);     /* TYPE=a,b counts as both; capitals don't matter */
void svc_line_put(struct svc_line* line, const char* name, const char* value);          /* adds a parameter */

/* Text values: plain and back. free() them. svc_text_part takes the index-th of the parts between separators, plain; NULL when there is none. */
char* svc_text_plain(const char* value);
char* svc_text_written(const char* text);
char* svc_text_part(const char* value, char separator, int index);
char* svc_text_of(const struct svc_component* component, const char* name);             /* of the first such line, plain; NULL */
/* One line of a name, with the text, or none for NULL and "" */
void svc_text_set(struct svc_component* component, const char* name, const char* text);

#ifdef __cplusplus
}
#endif
#endif
