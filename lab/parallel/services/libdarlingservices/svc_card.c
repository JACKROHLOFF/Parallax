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
#include "svc_card.h"

#include <ctype.h>
#include <stdlib.h>
#include <string.h>
#include <strings.h>

static char* slice(const char* from, size_t length)
{
	char* s = malloc(length + 1);

	if (s != NULL)
	{
		memcpy(s, from, length);
		s[length] = 0;
	}
	return s;
}

static char* capitals(char* s)
{
	char* p;

	for (p = s; p != NULL && *p != 0; p++)
		*p = (char) toupper((unsigned char) *p);
	return s;
}

static int grow(void** list, int count, size_t size)
{
	void* more;

	if (count % 8 != 0)
		return 0;
	if ((more = realloc(*list, (size_t) (count + 8) * size)) == NULL)
		return -1;
	*list = more;
	return 0;
}

static void line_free(struct svc_line* line)
{
	int i;

	if (line == NULL)
		return;
	for (i = 0; i < line->parameter_count * 2; i++)
		free(line->parameters[i]);
	free(line->parameters); free(line->group); free(line->name); free(line->value);
	free(line);
}

struct svc_component* svc_component_new(const char* name)
{
	struct svc_component* c = calloc(1, sizeof(*c));

	if (c != NULL && (c->name = capitals(strdup(name))) == NULL)
	{
		free(c);
		return NULL;
	}
	return c;
}

void svc_component_free(struct svc_component* c)
{
	int i;

	if (c == NULL)
		return;
	for (i = 0; i < c->line_count; i++)
		line_free(c->lines[i]);
	for (i = 0; i < c->child_count; i++)
		svc_component_free(c->children[i]);
	free(c->lines); free(c->children); free(c->name);
	free(c);
}

int svc_component_add(struct svc_component* parent, struct svc_component* child)
{
	if (parent == NULL || child == NULL || grow((void**) &parent->children, parent->child_count, sizeof(child)) != 0)
	{
		svc_component_free(child);
		return -1;
	}
	parent->children[parent->child_count++] = child;
	return 0;
}

struct svc_component* svc_component_take(struct svc_component* parent, int index)
{
	struct svc_component* child = parent->children[index];

	memmove(parent->children + index, parent->children + index + 1, (size_t) (--parent->child_count - index) * sizeof(child));
	return child;
}

struct svc_component* svc_component_find(const struct svc_component* parent, const char* name, int index)
{
	int i;

	for (i = 0; parent != NULL && i < parent->child_count; i++)
		if (strcasecmp(parent->children[i]->name, name) == 0 && index-- == 0)
			return parent->children[i];
	return NULL;
}

static int add_line(struct svc_component* c, struct svc_line* line)
{
	if (line == NULL || grow((void**) &c->lines, c->line_count, sizeof(line)) != 0)
	{
		line_free(line);
		return -1;
	}
	c->lines[c->line_count++] = line;
	return 0;
}

static void add_parameter(struct svc_line* line, char* name, char* value)
{
	if (name == NULL || value == NULL || grow((void**) &line->parameters, line->parameter_count, 2 * sizeof(char*)) != 0)
	{
		free(name);
		free(value);
		return;
	}
	line->parameters[2 * line->parameter_count] = capitals(name);
	line->parameters[2 * line->parameter_count++ + 1] = value;
}

/* RFC 6868: ^n ^' ^^ in a parameter's value */
static char* parameter_plain(const char* from, size_t length)
{
	char *s = slice(from, length), *in, *out;

	for (in = out = s; s != NULL && *in != 0; in++)
		if (*in == '^' && (in[1] == 'n' || in[1] == '\'' || in[1] == '^'))
		{
			*out++ = in[1] == 'n' ? '\n' : in[1] == '\'' ? '"' : '^';
			in++;
		}
		else if (*in != '"')
			*out++ = *in;
	if (s != NULL)
		*out = 0;
	return s;
}

static struct svc_line* read_line(const char* text, size_t length)
{
	struct svc_line* line = calloc(1, sizeof(*line));
	const char *end = text + length, *p = text, *start = text;

	if (line == NULL)
		return NULL;
	for (; p < end && *p != ':' && *p != ';'; p++)
		if (*p == '.' && line->group == NULL)
		{
			line->group = slice(start, (size_t) (p - start));
			start = p + 1;
		}
	if (p == end || p == start)
	{
		line_free(line);
		return NULL;
	}
	line->name = capitals(slice(start, (size_t) (p - start)));
	while (p < end && *p == ';')
	{
		const char *name = ++p, *value;
		int quoted = 0;

		while (p < end && *p != '=' && *p != ':' && *p != ';')
			p++;
		if (p == end || *p != '=')  /* vCard 2.1 and 3 programs write TEL;HOME: */
		{
			add_parameter(line, strdup("TYPE"), slice(name, (size_t) (p - name)));
			continue;
		}
		value = p + 1;
		for (p = value; p < end && (quoted || (*p != ':' && *p != ';')); p++)
			if (*p == '"')
				quoted = !quoted;
		if (value - 1 > name)
			add_parameter(line, slice(name, (size_t) (value - 1 - name)), parameter_plain(value, (size_t) (p - value)));
	}
	line->value = p < end ? slice(p + 1, (size_t) (end - p - 1)) : strdup("");
	if (line->name == NULL || line->value == NULL)
	{
		line_free(line);
		return NULL;
	}
	return line;
}

struct svc_component* svc_card_parse(const char* text, size_t length)
{
	struct svc_component *root = svc_component_new(""), *open[16];
	char *flat = malloc(length + 1), *out = flat, *p, *next;
	const char *in = text, *end = text + length;
	int depth = 0, i;

	if (root == NULL || flat == NULL)
	{
		svc_component_free(root);
		free(flat);
		return NULL;
	}
	if (length >= 3 && memcmp(in, "\xef\xbb\xbf", 3) == 0)
		in += 3;
	/* Unfold. A NUL would end every string below: it is no character of a text. */
	while (in < end)
	{
		if (*in == '\r' || *in == '\n')
		{
			const char* after = in + (*in == '\r' && in + 1 < end && in[1] == '\n' ? 2 : 1);

			if (after < end && (*after == ' ' || *after == '\t') && out > flat && out[-1] != '\n')
				in = after + 1;
			else
			{
				*out++ = '\n';
				in = after;
			}
		}
		else
		{
			if (*in != 0)
				*out++ = *in;
			in++;
		}
	}
	*out = 0;
	open[0] = root;
	for (p = flat; *p != 0; p = next)
	{
		size_t n = strcspn(p, "\n");
		struct svc_line* line;

		next = p + n + (p[n] == '\n');
		if (n == 0 || (line = read_line(p, n)) == NULL)
			continue;
		if (strcmp(line->name, "BEGIN") == 0)
		{
			struct svc_component* c = svc_component_new(line->value);

			line_free(line);
			if (depth < 15 && c != NULL && svc_component_add(open[depth], c) == 0)
				open[++depth] = c;
			else if (depth >= 15)
				svc_component_free(c);
			continue;
		}
		if (strcmp(line->name, "END") == 0)
		{
			for (i = depth; i > 0 && strcasecmp(open[i]->name, line->value) != 0; i--) {}
			if (i > 0)
				depth = i - 1;
			line_free(line);
			continue;
		}
		add_line(open[depth], line);
	}
	free(flat);
	return root;
}

struct out { char* text; size_t length, room; int failed; };

static void put(struct out* o, const char* bytes, size_t count)
{
	if (o->length + count + 1 > o->room)
	{
		size_t room = (o->length + count + 1) * 2;
		char* text = realloc(o->text, room);

		if (text == NULL)
		{
			o->failed = 1;
			return;
		}
		o->text = text;
		o->room = room;
	}
	memcpy(o->text + o->length, bytes, count);
	o->length += count;
	o->text[o->length] = 0;
}

static void put_folded(struct out* o, const char* text, size_t length)
{
	size_t room = 75;

	while (length > room)
	{
		size_t n = room;

		while (n > 1 && ((unsigned char) text[n] & 0xc0) == 0x80)
			n--;
		put(o, text, n);
		put(o, "\r\n ", 3);
		text += n;
		length -= n;
		room = 74;
	}
	put(o, text, length);
	put(o, "\r\n", 2);
}

static void put_line(struct out* o, const struct svc_line* line)
{
	struct out one = { 0 };
	int i;
	const char* p;

	if (line->group != NULL)
	{
		put(&one, line->group, strlen(line->group));
		put(&one, ".", 1);
	}
	put(&one, line->name, strlen(line->name));
	for (i = 0; i < line->parameter_count; i++)
	{
		const char* value = line->parameters[2 * i + 1];
		int quote = strpbrk(value, ":;,") != NULL && !(strcmp(line->parameters[2 * i], "TYPE") == 0 && strpbrk(value, ":;") == NULL);

		put(&one, ";", 1);
		put(&one, line->parameters[2 * i], strlen(line->parameters[2 * i]));
		put(&one, quote ? "=\"" : "=", quote ? 2 : 1);
		for (p = value; *p != 0; p++)
			put(&one, *p == '\n' ? "^n" : *p == '"' ? "^'" : *p == '^' ? "^^" : p, *p == '\n' || *p == '"' || *p == '^' ? 2 : 1);
		if (quote)
			put(&one, "\"", 1);
	}
	put(&one, ":", 1);
	for (p = line->value; *p != 0; p++)  /* a real line end in a value would begin another line */
		if (*p != '\r')
			put(&one, *p == '\n' ? "\\n" : p, *p == '\n' ? 2 : 1);
	if (one.failed)
		o->failed = 1;
	else
		put_folded(o, one.text, one.length);
	free(one.text);
}

static void put_component(struct out* o, const struct svc_component* c)
{
	int i;

	if (c->name[0] != 0)
	{
		put(o, "BEGIN:", 6);
		put(o, c->name, strlen(c->name));
		put(o, "\r\n", 2);
	}
	for (i = 0; i < c->line_count; i++)
		put_line(o, c->lines[i]);
	for (i = 0; i < c->child_count; i++)
		put_component(o, c->children[i]);
	if (c->name[0] != 0)
	{
		put(o, "END:", 4);
		put(o, c->name, strlen(c->name));
		put(o, "\r\n", 2);
	}
}

char* svc_card_write(const struct svc_component* component, size_t* length)
{
	struct out o = { 0 };

	put(&o, "", 0);
	put_component(&o, component);
	if (o.failed)
	{
		free(o.text);
		return NULL;
	}
	if (length != NULL)
		*length = o.length;
	return o.text;
}

struct svc_component* svc_component_copy(const struct svc_component* c)
{
	struct svc_component* copy = svc_component_new(c->name);
	int i, k;

	for (i = 0; copy != NULL && i < c->line_count; i++)
	{
		const struct svc_line* from = c->lines[i];
		struct svc_line* line = svc_line_add(copy, from->name, from->value);

		if (line == NULL)
			continue;
		line->group = from->group != NULL ? strdup(from->group) : NULL;
		for (k = 0; k < from->parameter_count; k++)
			svc_line_put(line, from->parameters[2 * k], from->parameters[2 * k + 1]);
	}
	for (i = 0; copy != NULL && i < c->child_count; i++)
		svc_component_add(copy, svc_component_copy(c->children[i]));
	return copy;
}

struct svc_line* svc_line_find(const struct svc_component* c, const char* name, int index)
{
	int i;

	for (i = 0; c != NULL && i < c->line_count; i++)
		if (strcmp(c->lines[i]->name, name) == 0 && index-- == 0)
			return c->lines[i];
	return NULL;
}

struct svc_line* svc_line_add(struct svc_component* c, const char* name, const char* value)
{
	struct svc_line* line = calloc(1, sizeof(*line));

	if (line == NULL)
		return NULL;
	line->name = capitals(strdup(name));
	line->value = strdup(value);
	if (line->name == NULL || line->value == NULL)
	{
		line_free(line);
		return NULL;
	}
	return add_line(c, line) == 0 ? line : NULL;
}

void svc_line_remove_one(struct svc_component* c, struct svc_line* line)
{
	int i;

	for (i = 0; i < c->line_count; i++)
		if (c->lines[i] == line)
		{
			memmove(c->lines + i, c->lines + i + 1, (size_t) (--c->line_count - i) * sizeof(line));
			line_free(line);
			return;
		}
}

void svc_line_remove(struct svc_component* c, const char* name)
{
	struct svc_line* line;

	while ((line = svc_line_find(c, name, 0)) != NULL)
		svc_line_remove_one(c, line);
}

const char* svc_line_parameter(const struct svc_line* line, const char* name)
{
	int i;

	for (i = 0; line != NULL && i < line->parameter_count; i++)
		if (strcmp(line->parameters[2 * i], name) == 0)
			return line->parameters[2 * i + 1];
	return NULL;
}

int svc_line_has(const struct svc_line* line, const char* name, const char* value)
{
	size_t n = strlen(value);
	int i;

	for (i = 0; line != NULL && i < line->parameter_count; i++)
	{
		const char* p = line->parameters[2 * i + 1];

		if (strcmp(line->parameters[2 * i], name) != 0)
			continue;
		for (;;)
		{
			size_t part = strcspn(p, ",");
			if (part == n && strncasecmp(p, value, n) == 0)
				return 1;
			if (p[part] == 0)
				break;
			p += part + 1;
		}
	}
	return 0;
}

void svc_line_put(struct svc_line* line, const char* name, const char* value)
{
	if (line != NULL)
		add_parameter(line, strdup(name), strdup(value));
}

char* svc_text_plain(const char* value)
{
	char *s = strdup(value), *in, *out;

	for (in = out = s; s != NULL && *in != 0; in++)
		if (*in == '\\' && in[1] != 0)
		{
			in++;
			*out++ = *in == 'n' || *in == 'N' ? '\n' : *in;
		}
		else
			*out++ = *in;
	if (s != NULL)
		*out = 0;
	return s;
}

char* svc_text_written(const char* text)
{
	char *s = malloc(strlen(text) * 2 + 1), *out = s;

	for (; s != NULL && *text != 0; text++)
	{
		if (*text == '\r')
		{
			if (text[1] != '\n')
			{
				*out++ = '\\'; *out++ = 'n';
			}
			continue;
		}
		if (strchr("\\;,\n", *text) != NULL)
			*out++ = '\\';
		*out++ = *text == '\n' ? 'n' : *text;
	}
	if (s != NULL)
		*out = 0;
	return s;
}

char* svc_text_part(const char* value, char separator, int index)
{
	const char* start = value;
	char *part, *plain;

	for (;; value++)
	{
		if (*value == '\\' && value[1] != 0)
		{
			value++;
			continue;
		}
		if (*value != separator && *value != 0)
			continue;
		if (index-- == 0)
		{
			if ((part = slice(start, (size_t) (value - start))) == NULL)
				return NULL;
			plain = svc_text_plain(part);
			free(part);
			return plain;
		}
		if (*value == 0)
			return NULL;
		start = value + 1;
	}
}

char* svc_text_of(const struct svc_component* c, const char* name)
{
	const struct svc_line* line = svc_line_find(c, name, 0);

	return line != NULL ? svc_text_plain(line->value) : NULL;
}

void svc_text_set(struct svc_component* c, const char* name, const char* text)
{
	struct svc_line* line = svc_line_find(c, name, 0);
	char *written, *old;

	if (text == NULL || text[0] == 0)
	{
		svc_line_remove(c, name);
		return;
	}
	if (line != NULL)
	{
		old = svc_text_plain(line->value);
		if (old != NULL && strcmp(old, text) == 0)  /* untouched: its language and other parameters stay */
		{
			free(old);
			return;
		}
		free(old);
		svc_line_remove(c, name);
	}
	if ((written = svc_text_written(text)) != NULL)
		svc_line_add(c, name, written);
	free(written);
}
