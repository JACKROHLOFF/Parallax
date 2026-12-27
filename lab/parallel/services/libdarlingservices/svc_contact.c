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
#include "svc_contact.h"

#include <ctype.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <strings.h>

static const char* const line_names[SVC_CONTACT_LISTS] = { "TEL", "EMAIL", "URL", "ADR", "X-ABDATE", "X-ABRELATEDNAMES", "X-SOCIALPROFILE", "IMPP" };
static const struct { enum svc_contact_text text; const char* line; } plain[] = {
	{ SVC_PREVIOUS_NAME, "X-MAIDENNAME" }, { SVC_NICKNAME, "NICKNAME" }, { SVC_JOB_TITLE, "TITLE" }, { SVC_PHONETIC_GIVEN, "X-PHONETIC-FIRST-NAME" },
	{ SVC_PHONETIC_MIDDLE, "X-PHONETIC-MIDDLE-NAME" }, { SVC_PHONETIC_FAMILY, "X-PHONETIC-LAST-NAME" }, { SVC_PHONETIC_ORGANIZATION, "X-PHONETIC-ORG" }, { SVC_NOTE, "NOTE" }, { SVC_FULL_NAME, "FN" },
};
/* Both kinds of a type before its single ones */
static const struct { const char *label, *one, *two; } labels[] = {
	{ "_$!<HomeFAX>!$_", "HOME", "FAX" }, { "_$!<WorkFAX>!$_", "WORK", "FAX" }, { "_$!<OtherFAX>!$_", "OTHER", "FAX" }, { "iPhone", "IPHONE", NULL }, { "_$!<Mobile>!$_", "CELL", NULL },
	{ "_$!<Main>!$_", "MAIN", NULL }, { "_$!<Pager>!$_", "PAGER", NULL }, { "_$!<Home>!$_", "HOME", NULL }, { "_$!<Work>!$_", "WORK", NULL }, { "_$!<Other>!$_", "OTHER", NULL },
};

static char* twin(const char* s) { return s != NULL ? strdup(s) : NULL; }

void svc_contact_clear(struct svc_contact* c)
{
	int l, i, p;

	free(c->uid);
	for (i = 0; i < SVC_CONTACT_TEXTS; i++)
		free(c->text[i]);
	for (l = 0; l < SVC_CONTACT_LISTS; l++)
	{
		for (i = 0; i < c->count[l]; i++)
		{
			free(c->list[l][i].label);
			for (p = 0; p < SVC_PARTS; p++)
				free(c->list[l][i].part[p]);
		}
		free(c->list[l]);
	}
	for (i = 0; i < c->member_count; i++)
		free(c->members[i]);
	free(c->members);
	free(c->image);
	memset(c, 0, sizeof(*c));
}

struct svc_labeled* svc_contact_add(struct svc_contact* c, enum svc_contact_list l, const char* label)
{
	struct svc_labeled* more = realloc(c->list[l], (size_t) (c->count[l] + 1) * sizeof(*more));

	if (more == NULL)
		return NULL;
	c->list[l] = more;
	memset(&more[c->count[l]], 0, sizeof(*more));
	more[c->count[l]].label = twin(label);
	return &more[c->count[l]++];
}

/* ---- base64 ---- */

static uint8_t* from_base64(const char* text, int* length)
{
	uint8_t* bytes = malloc(strlen(text) / 4 * 3 + 4);
	unsigned long word = 0;
	int bits = 0, n = 0;

	for (; bytes != NULL && *text != 0 && *text != '='; text++)
	{
		int v = isupper((unsigned char) *text) ? *text - 'A' : islower((unsigned char) *text) ? *text - 'a' + 26 : isdigit((unsigned char) *text) ? *text - '0' + 52
			: *text == '+' || *text == '-' ? 62 : *text == '/' || *text == '_' ? 63 : -1;

		if (v < 0)
			continue;
		word = (word << 6 | (unsigned long) v) & 0xffffff;
		if ((bits += 6) >= 8)
			bytes[n++] = (uint8_t) (word >> (bits -= 8));
	}
	*length = n;
	return bytes;
}

static char* to_base64(const uint8_t* b, int length)
{
	static const char letters[] = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
	char *text = malloc((size_t) length / 3 * 4 + 8), *out = text;
	int i;

	for (i = 0; text != NULL && i < length; i += 3)
	{
		unsigned long word = (unsigned long) b[i] << 16 | (i + 1 < length ? (unsigned long) b[i + 1] << 8 : 0) | (i + 2 < length ? b[i + 2] : 0);

		*out++ = letters[word >> 18];
		*out++ = letters[word >> 12 & 63];
		*out++ = i + 1 < length ? letters[word >> 6 & 63] : '=';
		*out++ = i + 2 < length ? letters[word & 63] : '=';
	}
	if (text != NULL)
		*out = 0;
	return text;
}

/* ---- reading ---- */

static char* label_of(const struct svc_component* card, const struct svc_line* line)
{
	size_t k;
	int i;

	for (i = 0; line->group != NULL && i < card->line_count; i++)
		if (card->lines[i]->group != NULL && strcasecmp(card->lines[i]->group, line->group) == 0 && strcmp(card->lines[i]->name, "X-ABLABEL") == 0)
			return svc_text_plain(card->lines[i]->value);
	for (k = 0; k < sizeof(labels) / sizeof(labels[0]); k++)
		if (svc_line_has(line, "TYPE", labels[k].one) && (labels[k].two == NULL || svc_line_has(line, "TYPE", labels[k].two)))
			return strdup(labels[k].label);
	return NULL;
}

static char* grouped(const struct svc_component* card, const struct svc_line* line, const char* name)
{
	int i;

	for (i = 0; line->group != NULL && i < card->line_count; i++)
		if (card->lines[i]->group != NULL && strcasecmp(card->lines[i]->group, line->group) == 0 && strcmp(card->lines[i]->name, name) == 0)
			return svc_text_plain(card->lines[i]->value);
	return NULL;
}

/* 1990-02-28, 19900228, 1990-02-28T00:00:00Z, --0228 */
static int read_date(const char* text, int* year, int* month, int* day)
{
	*year = 0;
	if (strncmp(text, "--", 2) == 0)
		return (sscanf(text + 2, "%2d-%2d", month, day) == 2 || sscanf(text + 2, "%2d%2d", month, day) == 2) && *month >= 1 && *month <= 12 && *day >= 1 && *day <= 31;
	return (sscanf(text, "%4d-%2d-%2d", year, month, day) == 3 || sscanf(text, "%4d%2d%2d", year, month, day) == 3) && *month >= 1 && *month <= 12 && *day >= 1 && *day <= 31;
}

static char* date_text(int year, int month, int day)
{
	char text[40];

	if (year > 0)
		snprintf(text, sizeof(text), "%04d-%02d-%02d", year, month, day);
	else
		snprintf(text, sizeof(text), "--%02d-%02d", month, day);
	return strdup(text);
}

static void read_entry(struct svc_contact* c, enum svc_contact_list l, const struct svc_component* card, const struct svc_line* line)
{
	char* label = label_of(card, line);
	struct svc_labeled* e = svc_contact_add(c, l, label);
	const char* p;
	int year, month, day;

	free(label);
	if (e == NULL)
		return;
	e->preferred = svc_line_has(line, "TYPE", "PREF") || svc_line_parameter(line, "PREF") != NULL;
	switch (l)
	{
	case SVC_ADDRESSES:
	{
		char *box = svc_text_part(line->value, ';', 0), *more = svc_text_part(line->value, ';', 1);
		static const int at[][2] = { { SVC_STREET, 2 }, { SVC_CITY, 3 }, { SVC_STATE, 4 }, { SVC_POSTAL_CODE, 5 }, { SVC_COUNTRY, 6 } };
		size_t i;

		for (i = 0; i < 5; i++)
			e->part[at[i][0]] = svc_text_part(line->value, ';', at[i][1]);
		for (i = 0; i < 2; i++)  /* a post box or a flat: Contacts has no place of their own for them */
		{
			char *extra = i == 0 ? more : box, *street = e->part[SVC_STREET], *both;

			if (extra == NULL || extra[0] == 0 || (both = malloc(strlen(extra) + (street != NULL ? strlen(street) : 0) + 2)) == NULL)
				continue;
			sprintf(both, "%s%s%s", street != NULL ? street : "", street != NULL && street[0] != 0 ? "\n" : "", extra);
			free(street);
			e->part[SVC_STREET] = both;
		}
		free(box);
		free(more);
		e->part[SVC_SUBLOCALITY] = twin(svc_line_parameter(line, "X-APPLE-SUBLOCALITY"));
		e->part[SVC_SUBADMINISTRATIVE] = twin(svc_line_parameter(line, "X-APPLE-SUBADMINISTRATIVEAREA"));
		e->part[SVC_COUNTRY_CODE] = grouped(card, line, "X-ABADR");
		break;
	}
	case SVC_PROFILES:
		e->part[SVC_PROFILE_URL] = strncasecmp(line->value, "x-apple:", 8) == 0 ? NULL : svc_text_plain(line->value);
		e->part[SVC_PROFILE_NAME] = twin(svc_line_parameter(line, "X-USER"));
		if (e->part[SVC_PROFILE_NAME] == NULL && e->part[SVC_PROFILE_URL] == NULL)
			e->part[SVC_PROFILE_NAME] = svc_text_plain(line->value + 8);
		e->part[SVC_PROFILE_ID] = twin(svc_line_parameter(line, "X-USERID"));
		e->part[SVC_PROFILE_SERVICE] = twin((p = svc_line_parameter(line, "TYPE")) != NULL ? p : svc_line_parameter(line, "SERVICE-TYPE"));
		break;
	case SVC_MESSAGES:
	{
		size_t scheme = strspn(line->value, "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789+-.");

		p = svc_line_parameter(line, "X-SERVICE-TYPE");
		if (p == NULL)
			p = svc_line_parameter(line, "SERVICE-TYPE");
		if (line->value[scheme] == ':')
		{
			e->part[SVC_MESSAGE_NAME] = svc_text_plain(line->value + scheme + 1);
			e->part[SVC_MESSAGE_SERVICE] = p != NULL ? strdup(p) : strndup(line->value, scheme);
			if (p == NULL && strcasecmp(e->part[SVC_MESSAGE_SERVICE], "xmpp") == 0)
			{
				free(e->part[SVC_MESSAGE_SERVICE]);
				e->part[SVC_MESSAGE_SERVICE] = strdup("Jabber");
			}
		}
		else
		{
			e->part[SVC_MESSAGE_NAME] = svc_text_plain(line->value);
			e->part[SVC_MESSAGE_SERVICE] = twin(p);
		}
		break;
	}
	case SVC_DATES:
		if (read_date(line->value, &year, &month, &day))
			e->part[0] = date_text(year, month, day);
		break;
	case SVC_PHONES:
		e->part[0] = svc_text_plain(strncasecmp(line->value, "tel:", 4) == 0 ? line->value + 4 : line->value);
		break;
	default:
		e->part[0] = svc_text_plain(line->value);
	}
}

int svc_contact_read(const struct svc_component* card, struct svc_contact* c)
{
	const struct svc_line* line;
	char* text;
	size_t i;
	int l, n;

	memset(c, 0, sizeof(*c));
	if (card == NULL || strcmp(card->name, "VCARD") != 0)
		return -1;
	c->uid = svc_text_of(card, "UID");
	if (c->uid != NULL && strncasecmp(c->uid, "urn:uuid:", 9) == 0)
		memmove(c->uid, c->uid + 9, strlen(c->uid + 9) + 1);
	for (i = 0; i < sizeof(plain) / sizeof(plain[0]); i++)
		c->text[plain[i].text] = svc_text_of(card, plain[i].line);
	if ((line = svc_line_find(card, "N", 0)) != NULL)
	{
		c->text[SVC_FAMILY_NAME] = svc_text_part(line->value, ';', 0);
		c->text[SVC_GIVEN_NAME] = svc_text_part(line->value, ';', 1);
		c->text[SVC_MIDDLE_NAME] = svc_text_part(line->value, ';', 2);
		c->text[SVC_NAME_PREFIX] = svc_text_part(line->value, ';', 3);
		c->text[SVC_NAME_SUFFIX] = svc_text_part(line->value, ';', 4);
	}
	if ((line = svc_line_find(card, "ORG", 0)) != NULL)
	{
		c->text[SVC_ORGANIZATION] = svc_text_part(line->value, ';', 0);
		c->text[SVC_DEPARTMENT] = svc_text_part(line->value, ';', 1);
	}
	if (((text = svc_text_of(card, "KIND")) != NULL || (text = svc_text_of(card, "X-ADDRESSBOOKSERVER-KIND")) != NULL))
	{
		c->is_group = strcasecmp(text, "group") == 0;
		c->is_company = strcasecmp(text, "org") == 0;
		free(text);
	}
	if ((line = svc_line_find(card, "X-ABSHOWAS", 0)) != NULL && strcasecmp(line->value, "COMPANY") == 0)
		c->is_company = 1;
	if ((line = svc_line_find(card, "BDAY", 0)) != NULL && !read_date(line->value, &c->birth_year, &c->birth_month, &c->birth_day))
		c->birth_year = c->birth_month = c->birth_day = 0;
	if (line != NULL && svc_line_parameter(line, "X-APPLE-OMIT-YEAR") != NULL && atoi(svc_line_parameter(line, "X-APPLE-OMIT-YEAR")) == c->birth_year)
		c->birth_year = 0;
	if ((line = svc_line_find(card, "PHOTO", 0)) != NULL)
	{
		const char* data = strncasecmp(line->value, "data:", 5) == 0 ? strstr(line->value, "base64,") : NULL;

		if (data != NULL)
			c->image = from_base64(data + 7, &c->image_length);
		else if (svc_line_has(line, "ENCODING", "b") || svc_line_has(line, "ENCODING", "BASE64"))
			c->image = from_base64(line->value, &c->image_length);
		if (c->image_length == 0)
		{
			free(c->image);
			c->image = NULL;
		}
	}
	for (l = 0; l < SVC_CONTACT_LISTS; l++)
	{
		for (n = 0; (line = svc_line_find(card, line_names[l], n)) != NULL; n++)
			read_entry(c, (enum svc_contact_list) l, card, line);
		if (l == SVC_DATES)
			for (n = 0; (line = svc_line_find(card, "ANNIVERSARY", n)) != NULL; n++)
			{
				struct svc_labeled* e;
				int y, m, d;

				if (read_date(line->value, &y, &m, &d) && (e = svc_contact_add(c, SVC_DATES, "_$!<Anniversary>!$_")) != NULL)
					e->part[0] = date_text(y, m, d);
			}
	}
	for (l = 0; l < 2; l++)
		for (n = 0; (line = svc_line_find(card, l == 0 ? "MEMBER" : "X-ADDRESSBOOKSERVER-MEMBER", n)) != NULL; n++)
		{
			char** more = realloc(c->members, (size_t) (c->member_count + 1) * sizeof(*more));

			if (more == NULL)
				break;
			c->members = more;
			more[c->member_count++] = strdup(strncasecmp(line->value, "urn:uuid:", 9) == 0 ? line->value + 9 : line->value);
		}
	return 0;
}

/* ---- writing ---- */

static void put_joined(struct svc_component* card, const char* name, char* const* parts, int count, int always)
{
	size_t room = (size_t) count + 1;
	char *value, *one;
	int i, some = 0;

	for (i = 0; i < count; i++)
	{
		room += parts[i] != NULL ? strlen(parts[i]) * 2 : 0;
		some |= parts[i] != NULL && parts[i][0] != 0;
	}
	svc_line_remove(card, name);
	if ((!some && !always) || (value = calloc(1, room)) == NULL)
		return;
	for (i = 0; i < count; i++)
	{
		if (i > 0)
			strcat(value, ";");
		if (parts[i] != NULL && (one = svc_text_written(parts[i])) != NULL)
		{
			strcat(value, one);
			free(one);
		}
	}
	svc_line_add(card, name, value);
	free(value);
}

static void remove_list(struct svc_component* card, const char* name)
{
	struct svc_line* line;
	int i;

	while ((line = svc_line_find(card, name, 0)) != NULL)
	{
		for (i = card->line_count - 1; line->group != NULL && i >= 0; i--)  /* its label goes with it */
		{
			struct svc_line* other = card->lines[i];

			if (other != line && other->group != NULL && strcasecmp(other->group, line->group) == 0 && (strcmp(other->name, "X-ABLABEL") == 0 || strcmp(other->name, "X-ABADR") == 0))
				svc_line_remove_one(card, other);
		}
		svc_line_remove_one(card, line);
	}
}

static void put_grouped(struct svc_component* card, struct svc_line* line, const char* name, const char* text)
{
	char group[24], *written = svc_text_written(text);
	struct svc_line* added;
	static const char prefix[] = "item";
	int n = 1, i;

	if (line->group == NULL)
	{
		for (i = 0; i < card->line_count; i++)
			if (card->lines[i]->group != NULL && strncasecmp(card->lines[i]->group, prefix, 4) == 0 && atoi(card->lines[i]->group + 4) >= n)
				n = atoi(card->lines[i]->group + 4) + 1;
		snprintf(group, sizeof(group), "%s%d", prefix, n);
		line->group = strdup(group);
	}
	if (written != NULL && line->group != NULL && (added = svc_line_add(card, name, written)) != NULL)
		added->group = strdup(line->group);
	free(written);
}

static void put_label(struct svc_component* card, struct svc_line* line, enum svc_contact_list l, const struct svc_labeled* e)
{
	size_t k;

	if (l == SVC_EMAILS)
		svc_line_put(line, "TYPE", "INTERNET");
	for (k = 0; e->label != NULL && l != SVC_PROFILES && k < sizeof(labels) / sizeof(labels[0]); k++)
		if (strcmp(labels[k].label, e->label) == 0 && strcmp(labels[k].one, "OTHER") != 0)
		{
			svc_line_put(line, "TYPE", labels[k].one);
			if (labels[k].two != NULL)
				svc_line_put(line, "TYPE", labels[k].two);
			break;
		}
	if (l == SVC_PHONES && (e->label == NULL || strstr(e->label, "FAX") == NULL))
		svc_line_put(line, "TYPE", "VOICE");
	if (e->preferred)
		svc_line_put(line, "TYPE", "PREF");
	if (e->label != NULL && e->label[0] != 0 && (l == SVC_PROFILES || k == sizeof(labels) / sizeof(labels[0])))
		put_grouped(card, line, "X-ABLABEL", e->label);
}

static void put_entry(struct svc_component* card, enum svc_contact_list l, const struct svc_labeled* e)
{
	struct svc_line* line;
	char *value = NULL, *both;

	switch (l)
	{
	case SVC_ADDRESSES:
	{
		char* parts[] = { NULL, NULL, e->part[SVC_STREET], e->part[SVC_CITY], e->part[SVC_STATE], e->part[SVC_POSTAL_CODE], e->part[SVC_COUNTRY] };
		struct svc_component* aside = svc_component_new("");

		if (aside == NULL)
			return;
		put_joined(aside, "ADR", parts, 7, 1);
		line = svc_line_find(aside, "ADR", 0);
		line = line != NULL ? svc_line_add(card, "ADR", line->value) : NULL;
		svc_component_free(aside);
		if (e->part[SVC_SUBLOCALITY] != NULL && e->part[SVC_SUBLOCALITY][0] != 0)
			svc_line_put(line, "X-APPLE-SUBLOCALITY", e->part[SVC_SUBLOCALITY]);
		if (e->part[SVC_SUBADMINISTRATIVE] != NULL && e->part[SVC_SUBADMINISTRATIVE][0] != 0)
			svc_line_put(line, "X-APPLE-SUBADMINISTRATIVEAREA", e->part[SVC_SUBADMINISTRATIVE]);
		if (line != NULL && e->part[SVC_COUNTRY_CODE] != NULL && e->part[SVC_COUNTRY_CODE][0] != 0)
			put_grouped(card, line, "X-ABADR", e->part[SVC_COUNTRY_CODE]);
		break;
	}
	case SVC_PROFILES:
		if (e->part[SVC_PROFILE_URL] != NULL)
			line = svc_line_add(card, line_names[l], e->part[SVC_PROFILE_URL]);
		else
		{
			const char* name = e->part[SVC_PROFILE_NAME] != NULL ? e->part[SVC_PROFILE_NAME] : "";

			if ((both = malloc(strlen(name) + 16)) == NULL)
				return;
			sprintf(both, "x-apple:%s", name);
			line = svc_line_add(card, line_names[l], both);
			free(both);
		}
		if (e->part[SVC_PROFILE_SERVICE] != NULL) svc_line_put(line, "TYPE", e->part[SVC_PROFILE_SERVICE]);
		if (e->part[SVC_PROFILE_NAME] != NULL) svc_line_put(line, "X-USER", e->part[SVC_PROFILE_NAME]);
		if (e->part[SVC_PROFILE_ID] != NULL) svc_line_put(line, "X-USERID", e->part[SVC_PROFILE_ID]);
		break;
	case SVC_MESSAGES:
	{
		const char *name = e->part[SVC_MESSAGE_NAME] != NULL ? e->part[SVC_MESSAGE_NAME] : "", *service = e->part[SVC_MESSAGE_SERVICE];

		if ((both = malloc(strlen(name) + 16)) == NULL)
			return;
		sprintf(both, "%s%s", service == NULL || strcasecmp(service, "Jabber") == 0 ? "xmpp:" : "x-apple:", name);
		line = svc_line_add(card, line_names[l], both);
		free(both);
		if (service != NULL)
			svc_line_put(line, "X-SERVICE-TYPE", service);
		break;
	}
	default:
		if (e->part[0] == NULL)
			return;
		value = l == SVC_URLS || l == SVC_DATES ? strdup(e->part[0]) : svc_text_written(e->part[0]);
		line = value != NULL ? svc_line_add(card, line_names[l], value) : NULL;
		free(value);
	}
	if (line != NULL)
		put_label(card, line, l, e);
}

void svc_contact_write(struct svc_component* card, const struct svc_contact* c)
{
	char *name[] = { c->text[SVC_FAMILY_NAME], c->text[SVC_GIVEN_NAME], c->text[SVC_MIDDLE_NAME], c->text[SVC_NAME_PREFIX], c->text[SVC_NAME_SUFFIX] };
	char *organization[] = { c->text[SVC_ORGANIZATION], c->text[SVC_DEPARTMENT] }, *text;
	struct svc_line* version;
	size_t i;
	int l, k;

	/* A card of version 4 becomes one of 3: what is written below is that version's */
	svc_line_remove(card, "VERSION");
	version = svc_line_add(card, "VERSION", "3.0");
	if (version == NULL)
		return;
	memmove(card->lines + 1, card->lines, (size_t) (card->line_count - 1) * sizeof(version));  /* it has to be the first */
	card->lines[0] = version;
	/* A server knows the card by its UID, so urn:uuid:X stays as it is written */
	if ((text = svc_text_of(card, "UID")) == NULL || c->uid == NULL || strncasecmp(text, "urn:uuid:", 9) != 0 || strcmp(text + 9, c->uid) != 0)
		svc_text_set(card, "UID", c->uid);
	free(text);
	put_joined(card, "N", name, 5, 1);
	for (i = 0; i < sizeof(plain) / sizeof(plain[0]); i++)
		if (plain[i].text != SVC_FULL_NAME)
			svc_text_set(card, plain[i].line, c->text[plain[i].text]);
	if (c->text[SVC_FULL_NAME] != NULL && c->text[SVC_FULL_NAME][0] != 0)
		svc_text_set(card, "FN", c->text[SVC_FULL_NAME]);
	else
	{
		static const int order[] = { SVC_NAME_PREFIX, SVC_GIVEN_NAME, SVC_MIDDLE_NAME, SVC_FAMILY_NAME, SVC_NAME_SUFFIX };
		char full[1024] = "";

		for (i = 0; i < 5; i++)
			if (c->text[order[i]] != NULL && c->text[order[i]][0] != 0 && strlen(full) + strlen(c->text[order[i]]) + 2 < sizeof(full))
				strcat(strcat(full, full[0] != 0 ? " " : ""), c->text[order[i]]);
		if (full[0] == 0 || (c->is_company && c->text[SVC_ORGANIZATION] != NULL && c->text[SVC_ORGANIZATION][0] != 0))
			snprintf(full, sizeof(full), "%s", c->text[SVC_ORGANIZATION] != NULL ? c->text[SVC_ORGANIZATION] : "");
		if (full[0] != 0)
			svc_text_set(card, "FN", full);
		else
		{
			svc_line_remove(card, "FN");
			svc_line_add(card, "FN", "");
		}
	}
	put_joined(card, "ORG", organization, organization[1] != NULL && organization[1][0] != 0 ? 2 : 1, 0);
	svc_line_remove(card, "X-ABSHOWAS");
	svc_line_remove(card, "KIND");
	if (c->is_company)
		svc_line_add(card, "X-ABSHOWAS", "COMPANY");
	svc_line_remove(card, "BDAY");
	if (c->birth_month > 0)
	{
		/* Version 3 knows no birthday without a year: macOS writes 1604 and says so */
		struct svc_line* line;

		text = date_text(c->birth_year > 0 ? c->birth_year : 1604, c->birth_month, c->birth_day);
		line = svc_line_add(card, "BDAY", text != NULL ? text : "");
		free(text);
		if (c->birth_year <= 0)
			svc_line_put(line, "X-APPLE-OMIT-YEAR", "1604");
	}
	svc_line_remove(card, "PHOTO");
	if (c->image != NULL && c->image_length > 4 && (text = to_base64(c->image, c->image_length)) != NULL)
	{
		struct svc_line* line = svc_line_add(card, "PHOTO", text);

		svc_line_put(line, "ENCODING", "b");
		svc_line_put(line, "TYPE", c->image[0] == 0x89 ? "PNG" : c->image[0] == 'G' ? "GIF" : c->image[0] == 'I' || c->image[0] == 'M' ? "TIFF" : "JPEG");
		free(text);
	}
	svc_line_remove(card, "ANNIVERSARY");
	for (l = 0; l < SVC_CONTACT_LISTS; l++)
	{
		remove_list(card, line_names[l]);
		for (k = 0; k < c->count[l]; k++)
			put_entry(card, (enum svc_contact_list) l, &c->list[l][k]);
	}
	svc_line_remove(card, "MEMBER");
	svc_line_remove(card, "X-ADDRESSBOOKSERVER-MEMBER");
	svc_line_remove(card, "X-ADDRESSBOOKSERVER-KIND");
	if (c->is_group)
		svc_line_add(card, "X-ADDRESSBOOKSERVER-KIND", "group");
	for (k = 0; k < c->member_count; k++)
		if (c->members[k] != NULL && (text = malloc(strlen(c->members[k]) + 16)) != NULL)
		{
			sprintf(text, "urn:uuid:%s", c->members[k]);
			svc_line_add(card, "X-ADDRESSBOOKSERVER-MEMBER", text);
			free(text);
		}
}
