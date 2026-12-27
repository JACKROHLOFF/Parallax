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
#include "svc_store.h"

#include <ctype.h>
#include <dirent.h>
#include <errno.h>
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <strings.h>
#include <sys/file.h>
#include <sys/stat.h>
#include <unistd.h>

#ifdef __APPLE__
#define CHANGED_NS(s) (s).st_mtimespec.tv_nsec
#else
#define CHANGED_NS(s) (s).st_mtim.tv_nsec
#endif

struct entry {
	char* uid;
	char* file;                    /* in a folder collection: which file; NULL otherwise */
	struct svc_component* object;
};

struct collection {
	struct svc_collection about;
	int is_folder, seen;
	unsigned long long stamp;      /* of everything that it was read from */
	struct entry* entries;
	int count;
};

struct svc_store {
	enum svc_store_kind kind;
	char* folder;
	struct collection* list;
	int count;
};

static const char* extension(const struct svc_store* s) { return s->kind == SVC_CALENDARS ? ".ics" : ".vcf"; }

/* ---- files ---- */

static char* join(const char* a, const char* b)
{
	char* path = malloc(strlen(a) + strlen(b) + 2);

	if (path != NULL)
		sprintf(path, "%s/%s", a, b);
	return path;
}

static char* read_file(const char* path, size_t* length)
{
	int fd = open(path, O_RDONLY | O_CLOEXEC);
	struct stat about;
	char* text = NULL;
	size_t have = 0, room;
	ssize_t n;

	*length = 0;
	if (fd < 0)
		return NULL;
	if (fstat(fd, &about) == 0 && S_ISREG(about.st_mode) && about.st_size < 256 * 1024 * 1024)
	{
		room = (size_t) about.st_size + 1;
		text = malloc(room + 1);
		while (text != NULL && have < room && (n = read(fd, text + have, room - have)) != 0)
		{
			if (n < 0 && errno == EINTR)
				continue;
			if (n < 0)
			{
				free(text);
				text = NULL;
				break;
			}
			have += (size_t) n;
		}
		if (text != NULL)
			text[have] = 0;
	}
	close(fd);
	*length = have;
	return text;
}

/* Whole or not at all */
static int write_file(const char* path, const char* text, size_t length)
{
	char* new = malloc(strlen(path) + 32);
	struct stat old;
	const char* name = strrchr(path, '/') + 1;
	size_t at = 0;
	ssize_t n;
	int fd, bad = 0;

	if (new == NULL)
		return -1;
	sprintf(new, "%.*s.%s.%d.tmp", (int) (name - path), path, name, (int) getpid());
	fd = open(new, O_WRONLY | O_CREAT | O_TRUNC | O_CLOEXEC, 0600);
	if (fd < 0)
	{
		free(new);
		return -1;
	}
	if (stat(path, &old) == 0)
		fchmod(fd, old.st_mode & 0777);
	while (!bad && at < length)
	{
		n = write(fd, text + at, length - at);
		if (n < 0 && errno != EINTR)
			bad = 1;
		else if (n > 0)
			at += (size_t) n;
	}
	bad = fsync(fd) != 0 || bad;
	bad = close(fd) != 0 || bad;
	if (bad || rename(new, path) != 0)
	{
		int why = errno;

		unlink(new);
		errno = why;
		bad = 1;
	}
	free(new);
	return bad ? -1 : 0;
}

static int make_folders(const char* path)
{
	char* copy = strdup(path);
	char* p;
	int r = 0;

	for (p = copy != NULL ? copy + 1 : NULL; p != NULL && *p != 0; p++)
		if (*p == '/')
		{
			*p = 0;
			mkdir(copy, 0700);
			*p = '/';
		}
	if (copy == NULL || (mkdir(copy, 0700) != 0 && errno != EEXIST))
		r = -1;
	free(copy);
	return r;
}

static int lock_store(struct svc_store* s)
{
	char* path;
	int fd;

	if (make_folders(s->folder) != 0 || (path = join(s->folder, ".lock")) == NULL)
		return -1;
	fd = open(path, O_RDWR | O_CREAT | O_CLOEXEC, 0600);
	free(path);
	while (fd >= 0 && flock(fd, LOCK_EX) != 0)
		if (errno != EINTR)
		{
			close(fd);
			return -1;
		}
	return fd;
}

static unsigned long long mix(unsigned long long h, const void* bytes, size_t count)
{
	const unsigned char* p = bytes;

	while (count-- > 0)
		h = (h ^ *p++) * 1099511628211ULL;
	return h;
}

static unsigned long long stamp_file(unsigned long long h, const char* name, const struct stat* s)
{
	long long what[4] = { (long long) s->st_mtime, (long long) CHANGED_NS(*s), (long long) s->st_size, (long long) s->st_ino };

	return mix(mix(h, name, strlen(name)), what, sizeof(what));
}

static int by_name(const void* a, const void* b) { return strcmp(*(char* const*) a, *(char* const*) b); }

/* The names in a folder that don't begin with a dot, in order */
static char** names_in(const char* folder, int* count)
{
	DIR* d = opendir(folder);
	struct dirent* e;
	char **names = NULL, **more;

	*count = 0;
	while (d != NULL && (e = readdir(d)) != NULL)
	{
		if (e->d_name[0] == '.')
			continue;
		if (*count % 32 == 0)
		{
			if ((more = realloc(names, (size_t) (*count + 32) * sizeof(*names))) == NULL)
				break;
			names = more;
		}
		if ((names[*count] = strdup(e->d_name)) != NULL)
			++*count;
	}
	if (d != NULL)
		closedir(d);
	if (*count > 1)
		qsort(names, (size_t) *count, sizeof(*names), by_name);
	return names;
}

static void free_names(char** names, int count)
{
	while (count-- > 0)
		free(names[count]);
	free(names);
}

static int ends_with(const char* text, const char* end)
{
	size_t a = strlen(text), b = strlen(end);

	return a > b && strcasecmp(text + a - b, end) == 0;
}

/* ---- reading ---- */

static void clear_entries(struct collection* c)
{
	int i;

	for (i = 0; i < c->count; i++)
	{
		free(c->entries[i].uid);
		free(c->entries[i].file);
		svc_component_free(c->entries[i].object);
	}
	free(c->entries);
	c->entries = NULL;
	c->count = 0;
}

static void clear_collection(struct collection* c)
{
	clear_entries(c);
	free(c->about.id); free(c->about.name); free(c->about.color);
}

/* A card without a UID still needs a name to be spoken of by: one that is the same each time it is read. */
static char* uid_of(const struct svc_component* item)
{
	char* uid = svc_text_of(item, "UID");

	if (uid == NULL || uid[0] == 0)
	{
		char *text, made[40];
		size_t length = 0;

		free(uid);
		text = svc_card_write(item, &length);
		snprintf(made, sizeof(made), "no-uid-%016llx", text != NULL ? mix(14695981039346656037ULL, text, length) : 0ULL);
		free(text);
		uid = strdup(made);
	}
	/* vCard 4 writes urn:uuid:X where group members and version 3 say X */
	else if (strncasecmp(uid, "urn:uuid:", 9) == 0 && uid[9] != 0)
		memmove(uid, uid + 9, strlen(uid + 9) + 1);
	return uid;
}

static void add_item(struct collection* c, struct svc_component* item, const char* file)
{
	char* uid = uid_of(item);
	struct entry* more = NULL;
	int i;

	for (i = c->count - 1; uid != NULL && i >= 0; i--)
		if (strcmp(c->entries[i].uid, uid) == 0)
		{
			svc_component_add(c->entries[i].object, item);
			free(uid);
			return;
		}
	if (uid == NULL || (c->count % 32 == 0 && (more = realloc(c->entries, (size_t) (c->count + 32) * sizeof(*more))) == NULL))
	{
		free(uid);
		svc_component_free(item);
		return;
	}
	if (c->count % 32 == 0)
		c->entries = more;
	c->entries[c->count].uid = uid;
	c->entries[c->count].file = file != NULL ? strdup(file) : NULL;
	c->entries[c->count].object = svc_component_new("");
	svc_component_add(c->entries[c->count++].object, item);
}

static int is_item(const struct svc_component* c) { return strcmp(c->name, "VEVENT") == 0 || strcmp(c->name, "VTODO") == 0 || strcmp(c->name, "VCARD") == 0; }

/* The CSS colours that RFC 7986 allows are many; the ones that programs write are few. */
static char* tidy_color(const char* text)
{
	static const char* const known[][2] = { { "red", "#ff0000" }, { "green", "#008000" }, { "blue", "#0000ff" }, { "yellow", "#ffff00" }, { "orange", "#ffa500" }, { "purple", "#800080" },
		{ "teal", "#008080" }, { "brown", "#a52a2a" }, { "pink", "#ffc0cb" }, { "gray", "#808080" }, { "black", "#000000" }, { "turquoise", "#40e0d0" } };
	size_t i;
	char* out;

	while (isspace((unsigned char) *text))
		text++;
	for (i = 0; i < sizeof(known) / sizeof(known[0]); i++)
		if (strncasecmp(text, known[i][0], strlen(known[i][0])) == 0)
			return strdup(known[i][1]);
	if (text[0] != '#' || strspn(text + 1, "0123456789abcdefABCDEF") < 6)
		return NULL;
	if ((out = strndup(text, 7)) != NULL)  /* #rrggbbaa too: macOS and KDE write the alpha */
		for (i = 0; out[i] != 0; i++)
			out[i] = (char) tolower((unsigned char) out[i]);
	return out;
}

static void take_file(struct collection* c, const char* path, const char* file)
{
	size_t length;
	char* text = read_file(path, &length);
	struct svc_component *root = text != NULL ? svc_card_parse(text, length) : NULL, *wrap;
	int i, k;

	free(text);
	if (root == NULL)
		return;
	for (i = 0; i < root->child_count; )
	{
		if (is_item(root->children[i]))
		{
			add_item(c, svc_component_take(root, i), file);
			continue;
		}
		wrap = root->children[i++];
		if (strcmp(wrap->name, "VCALENDAR") != 0)
			continue;
		if (file == NULL)
		{
			char* name = svc_text_of(wrap, "X-WR-CALNAME");
			const struct svc_line* color = svc_line_find(wrap, "X-APPLE-CALENDAR-COLOR", 0);

			if (name == NULL)
				name = svc_text_of(wrap, "NAME");
			if (name != NULL && name[0] != 0)
			{
				free(c->about.name);
				c->about.name = name;
			}
			else
				free(name);
			if (color == NULL)
				color = svc_line_find(wrap, "COLOR", 0);
			if (color != NULL && c->about.color == NULL)
				c->about.color = tidy_color(color->value);
			if ((color = svc_line_find(wrap, "X-DARLING-FOR", 0)) != NULL)
			{
				c->about.events = strstr(color->value, "VEVENT") != NULL;
				c->about.reminders = strstr(color->value, "VTODO") != NULL;
			}
		}
		for (k = 0; k < wrap->child_count; )
			if (is_item(wrap->children[k]))
				add_item(c, svc_component_take(wrap, k), file);
			else
				k++;
	}
	svc_component_free(root);
}

static char* small_text(const char* folder, const char* name)
{
	char *path = join(folder, name), *text, *end;
	size_t length;

	text = path != NULL ? read_file(path, &length) : NULL;
	free(path);
	if (text == NULL)
		return NULL;
	for (end = text + strlen(text); end > text && isspace((unsigned char) end[-1]); )
		*--end = 0;
	if (text[0] == 0)
	{
		free(text);
		return NULL;
	}
	return text;
}

/* Reads the collection if its files aren't the ones known. */
static int take_collection(struct svc_store* s, struct collection* c)
{
	char *path = join(s->folder, c->about.id), **names = NULL, *text;
	unsigned long long stamp = 14695981039346656037ULL;
	struct stat about;
	int count = 0, i, differs;

	if (path == NULL || stat(path, &about) != 0)
	{
		free(path);
		return 0;
	}
	c->is_folder = S_ISDIR(about.st_mode);
	stamp = c->is_folder ? stamp : stamp_file(stamp, "", &about);
	c->about.writable = access(path, W_OK) == 0;
	if (c->is_folder)
	{
		names = names_in(path, &count);
		for (i = 0; i < count; i++)
		{
			char* file = join(path, names[i]);

			if (file != NULL && stat(file, &about) == 0)
				stamp = stamp_file(stamp, names[i], &about);
			free(file);
		}
	}
	differs = stamp != c->stamp;
	if (differs)
	{
		c->stamp = stamp;
		clear_entries(c);
		free(c->about.name); free(c->about.color);
		c->about.color = NULL;
		c->about.name = strdup(c->about.id);
		if (!c->is_folder && c->about.name != NULL)
			c->about.name[strlen(c->about.name) - 4] = 0;
		c->about.events = c->about.reminders = s->kind == SVC_CALENDARS;
		if (!c->is_folder)
			take_file(c, path, NULL);
		else
		{
			for (i = 0; i < count; i++)
				if (ends_with(names[i], extension(s)))
				{
					char* file = join(path, names[i]);

					if (file != NULL)
						take_file(c, file, names[i]);
					free(file);
				}
			if ((text = small_text(path, "displayname")) != NULL)
			{
				free(c->about.name);
				c->about.name = text;
			}
			if ((text = small_text(path, "color")) != NULL)
			{
				c->about.color = tidy_color(text);
				free(text);
			}
			if ((text = small_text(path, ".darling-for")) != NULL)
			{
				c->about.events = strstr(text, "VEVENT") != NULL;
				c->about.reminders = strstr(text, "VTODO") != NULL;
				free(text);
			}
		}
	}
	free_names(names, count);
	free(path);
	return differs;
}

int svc_store_refresh(struct svc_store* s)
{
	char** names;
	int count = 0, i, k, differs = 0;

	names = names_in(s->folder, &count);
	for (k = 0; k < s->count; k++)
		s->list[k].seen = 0;
	for (i = 0; i < count; i++)
	{
		char* path = join(s->folder, names[i]);
		struct stat about;
		int fine = path != NULL && stat(path, &about) == 0 && (S_ISDIR(about.st_mode) || (S_ISREG(about.st_mode) && ends_with(names[i], extension(s))));
		struct collection* more;

		free(path);
		if (!fine)
			continue;
		for (k = 0; k < s->count && strcmp(s->list[k].about.id, names[i]) != 0; k++) {}
		if (k == s->count)
		{
			if ((more = realloc(s->list, (size_t) (s->count + 1) * sizeof(*more))) == NULL)
				continue;
			s->list = more;
			memset(&more[k], 0, sizeof(*more));
			more[k].about.id = strdup(names[i]);
			s->count++;
			differs = 1;
		}
		s->list[k].seen = 1;
		differs |= take_collection(s, &s->list[k]);
	}
	free_names(names, count);
	for (k = 0; k < s->count; )
		if (s->list[k].seen)
			k++;
		else
		{
			clear_collection(&s->list[k]);
			memmove(s->list + k, s->list + k + 1, (size_t) (--s->count - k) * sizeof(*s->list));
			differs = 1;
		}
	return differs;
}

struct svc_store* svc_store_open(enum svc_store_kind kind, const char* folder, const char* home)
{
	struct svc_store* s = calloc(1, sizeof(*s));
	const char *named = getenv(kind == SVC_CALENDARS ? "DARLING_CALENDARS" : "DARLING_CONTACTS"), *data = getenv("XDG_DATA_HOME");
	const char* last = kind == SVC_CALENDARS ? "calendars" : "contacts";

	if (s == NULL)
		return NULL;
	s->kind = kind;
	if (folder != NULL || (named != NULL && named[0] == '/'))
		s->folder = strdup(folder != NULL ? folder : named);
	else if (data != NULL && data[0] == '/' && home == NULL)
		s->folder = join(data, last);
	else if (home != NULL || getenv("HOME") != NULL)
	{
		char* share = join(home != NULL ? home : getenv("HOME"), ".local/share");

		s->folder = share != NULL ? join(share, last) : NULL;
		free(share);
	}
	if (s->folder == NULL)
	{
		free(s);
		return NULL;
	}
	svc_store_refresh(s);
	return s;
}

void svc_store_close(struct svc_store* s)
{
	int k;

	if (s == NULL)
		return;
	for (k = 0; k < s->count; k++)
		clear_collection(&s->list[k]);
	free(s->list);
	free(s->folder);
	free(s);
}

const char* svc_store_folder(const struct svc_store* s) { return s->folder; }
int svc_store_count(struct svc_store* s) { return s->count; }
const struct svc_collection* svc_store_collection(struct svc_store* s, int i) { return i >= 0 && i < s->count ? &s->list[i].about : NULL; }

int svc_store_index(struct svc_store* s, const char* id)
{
	int k;

	for (k = 0; id != NULL && k < s->count; k++)
		if (strcmp(s->list[k].about.id, id) == 0)
			return k;
	return -1;
}

int svc_store_objects(struct svc_store* s, int c) { return c >= 0 && c < s->count ? s->list[c].count : 0; }

const struct svc_component* svc_store_object(struct svc_store* s, int c, int i, const char** uid)
{
	if (c < 0 || c >= s->count || i < 0 || i >= s->list[c].count)
		return NULL;
	if (uid != NULL)
		*uid = s->list[c].entries[i].uid;
	return s->list[c].entries[i].object;
}

const struct svc_component* svc_store_find(struct svc_store* s, const char* uid, int* collection)
{
	int c, i;

	for (c = 0; uid != NULL && c < s->count; c++)
		for (i = 0; i < s->list[c].count; i++)
			if (strcmp(s->list[c].entries[i].uid, uid) == 0)
			{
				if (collection != NULL)
					*collection = c;
				return s->list[c].entries[i].object;
			}
	return NULL;
}

/* ---- writing ---- */

static struct svc_component* new_calendar(void)
{
	struct svc_component* c = svc_component_new("VCALENDAR");

	if (c != NULL)
	{
		svc_line_add(c, "VERSION", "2.0");
		svc_line_add(c, "PRODID", "-//Darling//EventKit//EN");
	}
	return c;
}

static int write_card(const char* path, const struct svc_component* c)
{
	size_t length = 0;
	char* text = svc_card_write(c, &length);
	int r = text != NULL ? write_file(path, text, length) : -1;

	free(text);
	return r;
}

/* The items of the UID out of a file as it is now, and the new ones in. */
static int change_file(struct svc_store* s, const char* path, const char* uid, const struct svc_component* object,
	void (*add_zones)(struct svc_component*, const struct svc_component*, const void*), const void* context)
{
	size_t length = 0;
	char* text = read_file(path, &length);
	struct svc_component *root = svc_card_parse(text != NULL ? text : "", length), *into = root;
	int i, r;

	if (text == NULL && errno != ENOENT)
	{
		svc_component_free(root);
		return -1;
	}
	free(text);
	if (root == NULL)
		return -1;
	if (s->kind == SVC_CALENDARS && (into = svc_component_find(root, "VCALENDAR", 0)) == NULL && (into = new_calendar()) != NULL)
		svc_component_add(root, into);
	if (into == NULL)
	{
		svc_component_free(root);
		return -1;
	}
	for (i = into->child_count - 1; i >= 0; i--)
		if (is_item(into->children[i]))
		{
			char* its = uid_of(into->children[i]);

			if (its != NULL && strcmp(its, uid) == 0)
				svc_component_free(svc_component_take(into, i));
			free(its);
		}
	if (object != NULL && add_zones != NULL)
		add_zones(into, object, context);
	for (i = 0; object != NULL && i < object->child_count; i++)
		svc_component_add(into, svc_component_copy(object->children[i]));
	r = write_card(path, root);
	svc_component_free(root);
	return r;
}

static int change(struct svc_store* s, const char* id, const char* uid, const struct svc_component* object,
	void (*add_zones)(struct svc_component*, const struct svc_component*, const void*), const void* context)
{
	int lock = lock_store(s), c, i, r = -1;
	char *path = NULL, *file = NULL;

	if (lock < 0)
		return -1;
	svc_store_refresh(s);
	if ((c = svc_store_index(s, id)) < 0)
		errno = ENOENT;
	else if ((path = join(s->folder, id)) != NULL)
	{
		if (!s->list[c].is_folder)
			r = change_file(s, path, uid, object, add_zones, context);
		else
		{
			char name[300];

			for (i = 0; i < s->list[c].count && strcmp(s->list[c].entries[i].uid, uid) != 0; i++) {}
			if (i < s->list[c].count)
				file = join(path, s->list[c].entries[i].file);
			else
			{
				size_t n = strlen(uid);

				/* The UID names the file if it can be a name */
				if (n < 200 && n > 0 && uid[0] != '.' && strspn(uid, "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_.@+") == n)
					snprintf(name, sizeof(name), "%s%s", uid, extension(s));
				else
					snprintf(name, sizeof(name), "%016llx%s", mix(14695981039346656037ULL, uid, n), extension(s));
				file = join(path, name);
			}
			if (file != NULL && object == NULL)
				r = unlink(file);
			else if (file != NULL)
				r = change_file(s, file, uid, object, add_zones, context);
		}
	}
	free(file);
	free(path);
	if (r == 0)
		svc_store_refresh(s);
	i = errno;
	close(lock);
	errno = i;
	return r;
}

int svc_store_put(struct svc_store* s, const char* id, const char* uid, const struct svc_component* object,
	void (*add_zones)(struct svc_component*, const struct svc_component*, const void*), const void* context)
{
	return change(s, id, uid, object, add_zones, context);
}

int svc_store_remove(struct svc_store* s, const char* id, const char* uid)
{
	return change(s, id, uid, NULL, NULL, NULL);
}

static void set_look(struct svc_component* calendar, const char* name, const char* color)
{
	if (name != NULL)
	{
		svc_text_set(calendar, "NAME", name);
		svc_text_set(calendar, "X-WR-CALNAME", name);
	}
	if (color != NULL)
	{
		svc_line_remove(calendar, "X-APPLE-CALENDAR-COLOR");
		svc_line_add(calendar, "X-APPLE-CALENDAR-COLOR", color);
	}
}

int svc_store_make(struct svc_store* s, const char* name, const char* color, int events, int reminders, char* id)
{
	int lock = lock_store(s), i, n = 0, r = -1;
	char base[200], *path;

	if (lock < 0)
		return -1;
	for (i = 0; name[i] != 0 && n < 100; i++, n++)
		base[n] = name[i] == '/' || (unsigned char) name[i] < ' ' || (n == 0 && name[i] == '.') ? '_' : name[i];
	while (n > 0 && ((unsigned char) base[n - 1] & 0xc0) == 0x80 && name[i] != 0)  /* not half a character */
		n--;
	if (n > 0 && name[i] != 0 && (unsigned char) base[n - 1] >= 0xc0)
		n--;
	base[n] = 0;
	for (i = 1; i < 1000; i++)
	{
		struct stat there;

		if (i == 1)
			snprintf(id, 256, "%s%s", n > 0 ? base : "Untitled", extension(s));
		else
			snprintf(id, 256, "%s %d%s", n > 0 ? base : "Untitled", i, extension(s));
		if ((path = join(s->folder, id)) == NULL)
			break;
		if (stat(path, &there) == 0)
		{
			free(path);
			continue;
		}
		if (s->kind == SVC_CONTACTS)
			r = write_file(path, "", 0);
		else
		{
			struct svc_component* c = new_calendar();

			if (c != NULL)
			{
				set_look(c, name, color);
				svc_line_add(c, "X-DARLING-FOR", events && reminders ? "VEVENT,VTODO" : reminders ? "VTODO" : "VEVENT");
				r = write_card(path, c);
			}
			svc_component_free(c);
		}
		free(path);
		break;
	}
	svc_store_refresh(s);
	close(lock);
	return r;
}

int svc_store_describe(struct svc_store* s, const char* id, const char* name, const char* color)
{
	int lock = lock_store(s), c, r = -1;
	char *path, *file, *text;
	size_t length = 0;

	if (lock < 0)
		return -1;
	svc_store_refresh(s);
	c = svc_store_index(s, id);
	path = join(s->folder, id);
	if (c >= 0 && path != NULL && s->list[c].is_folder)
	{
		r = 0;
		if (name != NULL && (file = join(path, "displayname")) != NULL)
		{
			r = write_file(file, name, strlen(name));
			free(file);
		}
		if (color != NULL && (file = join(path, "color")) != NULL)
		{
			r = write_file(file, color, strlen(color)) != 0 ? -1 : r;
			free(file);
		}
	}
	else if (c >= 0 && path != NULL && s->kind == SVC_CALENDARS && (text = read_file(path, &length)) != NULL)
	{
		struct svc_component *root = svc_card_parse(text, length), *calendar = svc_component_find(root, "VCALENDAR", 0);

		free(text);
		if (calendar != NULL)
		{
			set_look(calendar, name, color);
			r = write_card(path, root);
		}
		svc_component_free(root);
	}
	free(path);
	svc_store_refresh(s);
	close(lock);
	return r;
}

/* Out of sight, not out of the world: a calendar is years of a life. It stays in the folder .removed. */
int svc_store_discard(struct svc_store* s, const char* id)
{
	int lock = lock_store(s), r = -1;
	char *path, *bin, *to = NULL, name[300], uid[37];

	if (lock < 0)
		return -1;
	path = join(s->folder, id);
	bin = join(s->folder, ".removed");
	if (path != NULL && bin != NULL && id[0] != '.' && strchr(id, '/') == NULL && (mkdir(bin, 0700) == 0 || errno == EEXIST))
	{
		svc_new_uid(uid);
		snprintf(name, sizeof(name), "%.8s %s", uid, id);
		if ((to = join(bin, name)) != NULL)
			r = rename(path, to);
	}
	free(to); free(bin); free(path);
	svc_store_refresh(s);
	close(lock);
	return r;
}

void svc_new_uid(char out[37])
{
	unsigned char b[16];
	int fd = open("/dev/urandom", O_RDONLY | O_CLOEXEC), i, n = 0;

	if (fd < 0 || read(fd, b, sizeof(b)) != (ssize_t) sizeof(b))
		for (i = 0; i < 16; i++)
			b[i] = (unsigned char) (rand() >> 4);
	if (fd >= 0)
		close(fd);
	b[6] = (unsigned char) ((b[6] & 0x0f) | 0x40);
	b[8] = (unsigned char) ((b[8] & 0x3f) | 0x80);
	for (i = 0; i < 16; i++)
		n += sprintf(out + n, i == 4 || i == 6 || i == 8 || i == 10 ? "-%02X" : "%02X", b[i]);
}
