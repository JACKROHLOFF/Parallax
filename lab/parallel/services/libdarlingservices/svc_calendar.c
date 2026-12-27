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
#include "svc_calendar.h"

#include <ctype.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <strings.h>
#include <time.h>

/* ---- days ---- */

static int leap(int y) { return (y % 4 == 0 && y % 100 != 0) || y % 400 == 0; }
static int month_length(int y, int m) { static const int n[] = { 31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31 }; return m == 2 && leap(y) ? 29 : n[m - 1]; }

/* Howard Hinnant's days_from_civil and civil_from_days (public domain) */
int64_t svc_when_days(int y, int m, int d)
{
	int64_t era, yoe, doy, doe;

	y -= m <= 2;
	era = (y >= 0 ? y : y - 399) / 400;
	yoe = y - era * 400;
	doy = (153 * (m + (m > 2 ? -3 : 9)) + 2) / 5 + d - 1;
	doe = yoe * 365 + yoe / 4 - yoe / 100 + doy;
	return era * 146097 + doe - 719468;
}

void svc_when_from_days(int64_t z, struct svc_when* w)
{
	int64_t era, doe, yoe, doy, mp;

	z += 719468;
	era = (z >= 0 ? z : z - 146096) / 146097;
	doe = z - era * 146097;
	yoe = (doe - doe / 1460 + doe / 36524 - doe / 146096) / 365;
	doy = doe - (365 * yoe + yoe / 4 - yoe / 100);
	mp = (5 * doy + 2) / 153;
	w->day = (int) (doy - (153 * mp + 2) / 5 + 1);
	w->month = (int) (mp < 10 ? mp + 3 : mp - 9);
	w->year = (int) (yoe + era * 400 + (w->month <= 2));
}

static int weekday(int64_t days) { return (int) (((days + 3) % 7 + 7) % 7); }  /* 0 is Monday */

int svc_when_compare(const struct svc_when* a, const struct svc_when* b)
{
	int64_t x = svc_when_days(a->year, a->month, a->day) * 86400 + (a->date_only ? 0 : a->hour * 3600 + a->minute * 60 + a->second);
	int64_t y = svc_when_days(b->year, b->month, b->day) * 86400 + (b->date_only ? 0 : b->hour * 3600 + b->minute * 60 + b->second);

	return x < y ? -1 : x > y;
}

/* ---- line values ---- */

static int read_when(const char* text, struct svc_when* w)
{
	char t = 0, z = 0;
	int n;

	memset(w, 0, sizeof(*w));
	n = sscanf(text, "%4d%2d%2d%c%2d%2d%2d%c", &w->year, &w->month, &w->day, &t, &w->hour, &w->minute, &w->second, &z);
	if (n < 3 || w->month < 1 || w->month > 12 || w->day < 1 || w->day > month_length(w->year, w->month) || w->hour > 23 || w->minute > 59 || w->second > 60)
		return -1;
	w->date_only = n < 7 || t != 'T';
	if (w->date_only)
		w->hour = w->minute = w->second = 0;
	else if (z == 'Z')
		strcpy(w->zone, "UTC");
	return 0;
}

int svc_when_read(const struct svc_line* line, struct svc_when* w)
{
	const char* zone;

	if (line == NULL || read_when(line->value, w) != 0)
		return -1;
	zone = svc_line_parameter(line, "TZID");
	if (!w->date_only && w->zone[0] == 0 && zone != NULL)
	{
		/* "/freedesktop.org/Tzfile/Europe/Berlin", "/citadel.org/20250101_1/Europe/Berlin": the name is at the end */
		const char *p, *area = zone;
		static const char* const areas[] = { "Africa/", "America/", "Antarctica/", "Arctic/", "Asia/", "Atlantic/", "Australia/", "Europe/", "Indian/", "Pacific/", "Etc/" };
		size_t i;

		for (i = 0; zone[0] == '/' && i < sizeof(areas) / sizeof(areas[0]); i++)
			if ((p = strstr(zone, areas[i])) != NULL)
			{
				area = p;
				break;
			}
		snprintf(w->zone, sizeof(w->zone), "%s", area);
	}
	return 0;
}

static void when_text(const struct svc_when* w, char out[32])
{
	if (w->date_only)
		snprintf(out, 32, "%04d%02d%02d", w->year % 10000, w->month % 100, w->day % 100);
	else
		snprintf(out, 32, "%04d%02d%02dT%02d%02d%02d%s", w->year % 10000, w->month % 100, w->day % 100, w->hour % 100, w->minute % 100, w->second % 100, strcmp(w->zone, "UTC") == 0 ? "Z" : "");
}

static struct svc_line* when_line(struct svc_component* c, const char* name, const struct svc_when* w)
{
	char text[32];
	struct svc_line* line;

	when_text(w, text);
	line = svc_line_add(c, name, text);
	if (w->date_only)
		svc_line_put(line, "VALUE", "DATE");
	else if (w->zone[0] != 0 && strcmp(w->zone, "UTC") != 0)
		svc_line_put(line, "TZID", w->zone);
	return line;
}

void svc_when_write(struct svc_component* c, const char* name, const struct svc_when* w)
{
	svc_line_remove(c, name);
	when_line(c, name, w);
}

int64_t svc_duration_read(const char* text)
{
	int64_t all = 0, number = 0;
	int minus = *text == '-';

	for (; *text != 0; text++)
	{
		if (isdigit((unsigned char) *text))
			number = number * 10 + (*text - '0');
		else
		{
			all += *text == 'W' ? number * 604800 : *text == 'D' ? number * 86400 : *text == 'H' ? number * 3600 : *text == 'M' ? number * 60 : *text == 'S' ? number : 0;
			number = 0;
		}
	}
	return minus ? -all : all;
}

static void duration_text(int64_t seconds, char out[48])
{
	int64_t s = seconds < 0 ? -seconds : seconds;

	if (s % 86400 == 0 && s != 0)
		snprintf(out, 48, "%sP%lldD", seconds < 0 ? "-" : "", (long long) (s / 86400));
	else if (s % 3600 == 0 && s != 0)
		snprintf(out, 48, "%sPT%lldH", seconds < 0 ? "-" : "", (long long) (s / 3600));
	else if (s % 60 == 0)
		snprintf(out, 48, "%sPT%lldM", seconds < 0 ? "-" : "", (long long) (s / 60));
	else
		snprintf(out, 48, "%sPT%lldS", seconds < 0 ? "-" : "", (long long) s);
}

/* ---- repeating ---- */

struct rule {
	char frequency;  /* D W M Y */
	int interval, count, week_start;
	int has_until;
	struct svc_when until;
	int months, plain_days;               /* bits */
	int numbered[64], numbered_count;     /* nth * 8 + day, from BYDAY=2MO */
	int month_days[64], month_day_count;
	int year_days[64], year_day_count;
	int weeks[64], week_count;
	int positions[64], position_count;
};

static int numbers(const char* text, int* list, int limit)
{
	int n = 0;
	char* end;

	while (n < limit)
	{
		long x = strtol(text, &end, 10);
		if (end == text)
			break;
		if (x != 0)
			list[n++] = (int) x;
		if (*end != ',')
			break;
		text = end + 1;
	}
	return n;
}

static int day_number(const char* text)
{
	static const char names[] = "MOTUWETHFRSASU";
	int i;

	for (i = 0; i < 7; i++)
		if (strncasecmp(text, names + 2 * i, 2) == 0)
			return i;
	return -1;
}

static int read_rule(const char* text, struct rule* r)
{
	char copy[1024], *part, *save = NULL;

	memset(r, 0, sizeof(*r));
	r->interval = 1;
	if (text == NULL || strlen(text) >= sizeof(copy))
		return -1;
	strcpy(copy, text);
	for (part = strtok_r(copy, ";", &save); part != NULL; part = strtok_r(NULL, ";", &save))
	{
		char* value = strchr(part, '=');

		if (value == NULL)
			continue;
		*value++ = 0;
		if (strcasecmp(part, "FREQ") == 0)
			r->frequency = strcasecmp(value, "DAILY") == 0 ? 'D' : strcasecmp(value, "WEEKLY") == 0 ? 'W' : strcasecmp(value, "MONTHLY") == 0 ? 'M' : strcasecmp(value, "YEARLY") == 0 ? 'Y' : 0;
		else if (strcasecmp(part, "INTERVAL") == 0)
			r->interval = atoi(value) > 0 ? atoi(value) : 1;
		else if (strcasecmp(part, "COUNT") == 0)
			r->count = atoi(value);
		else if (strcasecmp(part, "UNTIL") == 0)
			r->has_until = read_when(value, &r->until) == 0;
		else if (strcasecmp(part, "WKST") == 0)
			r->week_start = day_number(value) >= 0 ? day_number(value) : 0;
		else if (strcasecmp(part, "BYMONTH") == 0)
		{
			int list[12], n = numbers(value, list, 12);
			while (n-- > 0)
				if (list[n] >= 1 && list[n] <= 12)
					r->months |= 1 << list[n];
		}
		else if (strcasecmp(part, "BYMONTHDAY") == 0)
			r->month_day_count = numbers(value, r->month_days, 64);
		else if (strcasecmp(part, "BYYEARDAY") == 0)
			r->year_day_count = numbers(value, r->year_days, 64);
		else if (strcasecmp(part, "BYWEEKNO") == 0)
			r->week_count = numbers(value, r->weeks, 64);
		else if (strcasecmp(part, "BYSETPOS") == 0)
			r->position_count = numbers(value, r->positions, 64);
		else if (strcasecmp(part, "BYDAY") == 0)
			while (*value != 0)
			{
				char* end;
				long nth = strtol(value, &end, 10);
				int day = day_number(end);

				if (day >= 0 && nth == 0)
					r->plain_days |= 1 << day;
				else if (day >= 0 && r->numbered_count < 64)
					r->numbered[r->numbered_count++] = (int) nth * 8 + day;
				value = end + strcspn(end, ",");
				value += *value == ',';
			}
	}
	return r->frequency != 0 ? 0 : -1;
}

static int has(const int* list, int count, int x)
{
	while (count-- > 0)
		if (list[count] == x)
			return 1;
	return 0;
}

/* The first day of the year's week 1: the first week with four days in the year */
static int64_t first_week(int year, int week_start)
{
	int64_t january = svc_when_days(year, 1, 1);
	int into = (weekday(january) - week_start + 7) % 7;

	return into <= 3 ? january - into : january + 7 - into;
}

/* Whether a day is one that the rule's BY parts name. The rule has been completed from the start (complete). */
static int fits(const struct rule* r, int64_t days, const struct svc_when* w)
{
	int length = month_length(w->year, w->month), k, day = weekday(days);

	if (r->months != 0 && !(r->months >> w->month & 1))
		return 0;
	if (r->week_count > 0)
	{
		int year = w->year;
		int64_t first = first_week(year, r->week_start);
		int week, all;

		if (days < first)
			first = first_week(--year, r->week_start);
		else if (days >= first_week(year + 1, r->week_start))
			first = first_week(++year, r->week_start);
		week = (int) ((days - first) / 7) + 1;
		all = (int) ((first_week(year + 1, r->week_start) - first) / 7);
		if (!has(r->weeks, r->week_count, week) && !has(r->weeks, r->week_count, week - all - 1))
			return 0;
	}
	if (r->year_day_count > 0)
	{
		int n = (int) (days - svc_when_days(w->year, 1, 1)) + 1;

		if (!has(r->year_days, r->year_day_count, n) && !has(r->year_days, r->year_day_count, n - (leap(w->year) ? 366 : 365) - 1))
			return 0;
	}
	if (r->month_day_count > 0 && !has(r->month_days, r->month_day_count, w->day) && !has(r->month_days, r->month_day_count, w->day - length - 1))
		return 0;
	if (r->plain_days != 0 || r->numbered_count > 0)
	{
		int ok = r->plain_days >> day & 1;

		for (k = 0; !ok && k < r->numbered_count; k++)
		{
			int nth = r->numbered[k] >= 0 ? r->numbered[k] / 8 : -((-r->numbered[k] + 7) / 8), from, to, n;

			if (((r->numbered[k] % 8) + 8) % 8 != day)
				continue;
			if (r->frequency == 'M' || (r->frequency == 'Y' && r->months != 0))
			{
				from = w->day;
				to = length;
			}
			else if (r->frequency == 'Y')
			{
				from = (int) (days - svc_when_days(w->year, 1, 1)) + 1;
				to = leap(w->year) ? 366 : 365;
			}
			else  /* a number says nothing in a day or a week */
			{
				ok = 1;
				break;
			}
			n = nth > 0 ? (from - 1) / 7 + 1 : -((to - from) / 7 + 1);
			ok = n == nth;
		}
		if (!ok)
			return 0;
	}
	return 1;
}

struct walk {
	const struct svc_when* start;
	const struct svc_zones* zones;
	int64_t from, to, until, start_days;
	int given, limit, done;
	int (*each)(void* context, const struct svc_when* when, int64_t epoch);
	void* context;
};

static void offer(struct walk* w, const struct rule* r, int64_t days)
{
	struct svc_when when = *w->start;
	int64_t epoch;

	if (days < w->start_days || w->done)
		return;
	if (w->limit > 0 && w->given >= w->limit)
	{
		w->done = 1;
		return;
	}
	svc_when_from_days(days, &when);
	epoch = w->zones->epoch(w->zones->context, &when);
	if (r->has_until && (r->until.date_only ? svc_when_compare(&(struct svc_when) { when.year, when.month, when.day, 0, 0, 0, 1, "" }, &r->until) > 0 : epoch > w->until))
	{
		w->done = 1;
		return;
	}
	w->given++;
	if (epoch >= w->to)
		w->done = 1;
	else if (epoch >= w->from && !w->each(w->context, &when, epoch))
		w->done = 1;
}

void svc_repeat(const char* text, const struct svc_when* start, int64_t from, int64_t to, const struct svc_zones* zones,
	int (*each)(void* context, const struct svc_when* when, int64_t epoch), void* context)
{
	struct rule r;
	struct walk w = { .start = start, .zones = zones, .from = from, .to = to, .each = each, .context = context, .start_days = svc_when_days(start->year, start->month, start->day) };
	int64_t period, last = to / 86400 + 2, days, empty_since;
	int year = start->year, month = start->month;

	if (read_rule(text, &r) != 0)
	{
		int64_t epoch = zones->epoch(zones->context, start);

		if (epoch >= from && epoch < to)
			each(context, start, epoch);
		return;
	}
	w.limit = r.count;
	if (r.has_until && !r.until.date_only)
	{
		if (r.until.zone[0] == 0)
			memcpy(r.until.zone, start->zone, sizeof(r.until.zone));
		w.until = zones->epoch(zones->context, &r.until);
	}
	/* What the rule leaves open comes from the start */
	if (r.week_count == 0 && r.year_day_count == 0 && r.month_day_count == 0 && r.plain_days == 0 && r.numbered_count == 0)
	{
		if (r.frequency == 'Y')
		{
			if (r.months == 0)
				r.months = 1 << start->month;
			r.month_days[r.month_day_count++] = start->day;
		}
		else if (r.frequency == 'M')
			r.month_days[r.month_day_count++] = start->day;
		else if (r.frequency == 'W')
			r.plain_days = 1 << weekday(w.start_days);
	}
	/* Far away from the start of a rule without a number of times, begin near what is asked for */
	period = r.frequency == 'W' ? w.start_days - (weekday(w.start_days) - r.week_start + 7) % 7 : w.start_days;
	if (r.count == 0)
	{
		int64_t near = from / 86400 - 2, step = (r.frequency == 'W' ? 7 : 1) * (int64_t) r.interval;

		if ((r.frequency == 'D' || r.frequency == 'W') && near - step > period)
			period += (near - step - period) / step * step;
		else if (r.frequency == 'M' || r.frequency == 'Y')
		{
			struct svc_when n;
			int64_t months, unit = r.frequency == 'M' ? r.interval : 12 * (int64_t) r.interval;

			svc_when_from_days(near, &n);
			months = (n.year - year) * 12LL + (n.month - month) - unit;
			if (months > 0)
			{
				months = months / unit * unit + (month - 1);
				year += (int) (months / 12);
				month = (int) (months % 12) + 1;
			}
		}
	}
	empty_since = period;
	while (!w.done)
	{
		int64_t first, end, set[366];
		int n = 0, k;
		struct svc_when d;

		switch (r.frequency)
		{
		case 'D': first = period; end = period + 1; break;
		case 'W': first = period; end = period + 7; break;
		case 'M': first = svc_when_days(year, month, 1); end = first + month_length(year, month); break;
		default: first = svc_when_days(year, 1, 1); end = svc_when_days(year + 1, 1, 1); break;
		}
		if (first > last)
			break;
		for (days = first; days < end && n < 366; days++)
		{
			svc_when_from_days(days, &d);
			if (fits(&r, days, &d))
				set[n++] = days;
		}
		if (n > 0)
			empty_since = first;
		else if (first - empty_since > 366 * 60)  /* 30 February */
			break;
		if (r.position_count > 0)
		{
			for (k = 0; k < n; k++)
				if (has(r.positions, r.position_count, k + 1) || has(r.positions, r.position_count, k - n))
					offer(&w, &r, set[k]);
		}
		else
			for (k = 0; k < n; k++)
				offer(&w, &r, set[k]);
		switch (r.frequency)
		{
		case 'D': period += r.interval; break;
		case 'W': period += 7 * (int64_t) r.interval; break;
		case 'M': month += r.interval; year += (month - 1) / 12; month = (month - 1) % 12 + 1; break;
		default: year += r.interval; break;
		}
	}
}

/* ---- items ---- */

static void person_clear(struct svc_person* p) { free(p->name); free(p->address); memset(p, 0, sizeof(*p)); }

void svc_item_clear(struct svc_item* i)
{
	int k;

	free(i->uid); free(i->title); free(i->location); free(i->notes); free(i->url); free(i->rule); free(i->except);
	for (k = 0; k < i->alarm_count; k++)
	{
		free(i->alarms[k].sound);
		free(i->alarms[k].mail);
	}
	free(i->alarms);
	for (k = 0; k < i->people_count; k++)
		person_clear(&i->people[k]);
	free(i->people);
	person_clear(&i->organizer);
	memset(i, 0, sizeof(*i));
}

static char* twin(const char* s) { return s != NULL ? strdup(s) : NULL; }

void svc_item_copy(struct svc_item* to, const struct svc_item* from)
{
	int k;

	*to = *from;
	to->uid = twin(from->uid); to->title = twin(from->title); to->location = twin(from->location); to->notes = twin(from->notes); to->url = twin(from->url); to->rule = twin(from->rule);
	to->organizer.name = twin(from->organizer.name); to->organizer.address = twin(from->organizer.address);
	to->except = calloc((size_t) from->except_count + 1, sizeof(*to->except));
	to->alarms = calloc((size_t) from->alarm_count + 1, sizeof(*to->alarms));
	to->people = calloc((size_t) from->people_count + 1, sizeof(*to->people));
	if (to->except == NULL) to->except_count = 0;
	if (to->alarms == NULL) to->alarm_count = 0;
	if (to->people == NULL) to->people_count = 0;
	for (k = 0; k < to->except_count; k++)
		to->except[k] = from->except[k];
	for (k = 0; k < to->alarm_count; k++)
	{
		to->alarms[k] = from->alarms[k];
		to->alarms[k].sound = twin(from->alarms[k].sound);
		to->alarms[k].mail = twin(from->alarms[k].mail);
	}
	for (k = 0; k < to->people_count; k++)
	{
		to->people[k] = from->people[k];
		to->people[k].name = twin(from->people[k].name);
		to->people[k].address = twin(from->people[k].address);
	}
}

static int64_t utc_of(const struct svc_component* c, const char* name)
{
	struct svc_when w;

	if (svc_when_read(svc_line_find(c, name, 0), &w) != 0)
		return 0;
	return svc_when_days(w.year, w.month, w.day) * 86400 + w.hour * 3600 + w.minute * 60 + w.second;
}

static void set_utc(struct svc_component* c, const char* name, int64_t epoch)
{
	struct svc_when w = { .zone = "UTC" };
	int64_t days = epoch >= 0 ? epoch / 86400 : -((-epoch + 86399) / 86400);
	int rest = (int) (epoch - days * 86400);

	if (epoch == 0)
	{
		svc_line_remove(c, name);
		return;
	}
	svc_when_from_days(days, &w);
	w.hour = rest / 3600; w.minute = rest / 60 % 60; w.second = rest % 60;
	svc_when_write(c, name, &w);
}

static const char* const roles[] = { NULL, "REQ-PARTICIPANT", "OPT-PARTICIPANT", "CHAIR", "NON-PARTICIPANT" };
static const char* const statuses[] = { NULL, "NEEDS-ACTION", "ACCEPTED", "DECLINED", "TENTATIVE", "DELEGATED", "COMPLETED", "IN-PROCESS" };
static const char* const kinds[] = { NULL, "INDIVIDUAL", "ROOM", "RESOURCE", "GROUP" };

static int place_in(const char* const* list, int count, const char* text)
{
	int i;

	for (i = 1; text != NULL && i < count; i++)
		if (strcasecmp(list[i], text) == 0)
			return i;
	return 0;
}

static void read_person(const struct svc_line* line, struct svc_person* p)
{
	p->name = twin(svc_line_parameter(line, "CN"));
	p->address = strdup(line->value);
	p->role = place_in(roles, 5, svc_line_parameter(line, "ROLE"));
	p->status = place_in(statuses, 8, svc_line_parameter(line, "PARTSTAT"));
	p->type = place_in(kinds, 5, svc_line_parameter(line, "CUTYPE"));
	if (p->role == 0) p->role = 1;  /* the standard's defaults */
	if (p->status == 0) p->status = 1;
	if (p->type == 0) p->type = 1;
}

int svc_item_read(const struct svc_component* c, struct svc_item* i)
{
	const struct svc_line* line;
	const struct svc_component* alarm;
	int n;
	char* text;

	memset(i, 0, sizeof(*i));
	if (c == NULL || (strcmp(c->name, "VEVENT") != 0 && strcmp(c->name, "VTODO") != 0))
		return -1;
	i->is_reminder = strcmp(c->name, "VTODO") == 0;
	i->uid = svc_text_of(c, "UID");
	i->title = svc_text_of(c, "SUMMARY");
	i->location = svc_text_of(c, "LOCATION");
	i->notes = svc_text_of(c, "DESCRIPTION");
	if ((line = svc_line_find(c, "URL", 0)) != NULL)
		i->url = strdup(line->value);
	if ((line = svc_line_find(c, "RRULE", 0)) != NULL)
		i->rule = strdup(line->value);
	i->has_start = svc_when_read(svc_line_find(c, "DTSTART", 0), &i->start) == 0;
	i->has_end = svc_when_read(svc_line_find(c, i->is_reminder ? "DUE" : "DTEND", 0), &i->end) == 0;
	if (!i->has_end && i->has_start)
	{
		int64_t seconds = (line = svc_line_find(c, "DURATION", 0)) != NULL ? svc_duration_read(line->value) : i->start.date_only && !i->is_reminder ? 86400 : 0;

		if (line != NULL || !i->is_reminder)  /* the wall clock's: a day is a day */
		{
			int64_t at = svc_when_days(i->start.year, i->start.month, i->start.day) * 86400 + i->start.hour * 3600 + i->start.minute * 60 + i->start.second + seconds;
			int64_t days = at >= 0 ? at / 86400 : -((-at + 86399) / 86400);

			i->end = i->start;
			svc_when_from_days(days, &i->end);
			at -= days * 86400;
			i->end.hour = (int) (at / 3600); i->end.minute = (int) (at / 60 % 60); i->end.second = (int) (at % 60);
			i->has_end = 1;
		}
	}
	i->created = utc_of(c, "CREATED");
	i->modified = utc_of(c, "LAST-MODIFIED");
	if (i->modified == 0)
		i->modified = utc_of(c, "DTSTAMP");
	i->completed_at = utc_of(c, "COMPLETED");
	if ((text = svc_text_of(c, "STATUS")) != NULL)
	{
		i->status = strcasecmp(text, "CONFIRMED") == 0 ? 1 : strcasecmp(text, "TENTATIVE") == 0 ? 2 : strcasecmp(text, "CANCELLED") == 0 ? 3 : 0;
		i->completed = strcasecmp(text, "COMPLETED") == 0;
		free(text);
	}
	i->completed |= i->completed_at != 0;
	if ((line = svc_line_find(c, "PRIORITY", 0)) != NULL)
		i->priority = atoi(line->value);
	if ((line = svc_line_find(c, "TRANSP", 0)) != NULL)
		i->availability = strcasecmp(line->value, "TRANSPARENT") == 0;
	if ((line = svc_line_find(c, "GEO", 0)) != NULL)
		i->has_place = sscanf(line->value, "%lf;%lf", &i->latitude, &i->longitude) == 2;
	i->has_occurrence = svc_when_read(svc_line_find(c, "RECURRENCE-ID", 0), &i->occurrence) == 0;
	for (n = 0; (line = svc_line_find(c, "EXDATE", n)) != NULL; n++)
	{
		struct svc_line one = *line;
		char* list = strdup(line->value), *part, *save = NULL;

		for (part = list != NULL ? strtok_r(list, ",", &save) : NULL; part != NULL; part = strtok_r(NULL, ",", &save))
		{
			struct svc_when* more = realloc(i->except, (size_t) (i->except_count + 1) * sizeof(*more));

			if (more == NULL)
				break;
			i->except = more;
			one.value = part;
			if (svc_when_read(&one, &more[i->except_count]) == 0)
				i->except_count++;
		}
		free(list);
	}
	if ((line = svc_line_find(c, "ORGANIZER", 0)) != NULL)
	{
		read_person(line, &i->organizer);
		i->has_organizer = 1;
	}
	for (n = 0; svc_line_find(c, "ATTENDEE", n) != NULL; n++) {}
	if (n > 0 && (i->people = calloc((size_t) n, sizeof(*i->people))) != NULL)
		for (; i->people_count < n; i->people_count++)
			read_person(svc_line_find(c, "ATTENDEE", i->people_count), &i->people[i->people_count]);
	for (n = 0; svc_component_find(c, "VALARM", n) != NULL; n++) {}
	if (n > 0 && (i->alarms = calloc((size_t) n, sizeof(*i->alarms))) != NULL)
		for (n = 0; (alarm = svc_component_find(c, "VALARM", n)) != NULL; n++)
		{
			struct svc_alarm* a = &i->alarms[i->alarm_count];
			const char* related;
			struct svc_when w;

			if ((line = svc_line_find(alarm, "TRIGGER", 0)) == NULL)
				continue;
			if (svc_line_has(line, "VALUE", "DATE-TIME") && read_when(line->value, &w) == 0)
			{
				a->absolute = 1;
				a->when = svc_when_days(w.year, w.month, w.day) * 86400 + w.hour * 3600 + w.minute * 60 + w.second;
			}
			else
				a->when = svc_duration_read(line->value);
			related = svc_line_parameter(line, "RELATED");
			a->from_end = related != NULL && strcasecmp(related, "END") == 0;
			i->alarm_count++;
		}
	return 0;
}

static struct svc_line* write_person(struct svc_component* c, const char* name, const struct svc_person* p)
{
	struct svc_line* line = svc_line_add(c, name, p->address != NULL ? p->address : "");

	if (p->name != NULL)
		svc_line_put(line, "CN", p->name);
	if (strcmp(name, "ATTENDEE") == 0)
	{
		if (p->role > 1 && p->role < 5) svc_line_put(line, "ROLE", roles[p->role]);
		if (p->status > 0 && p->status < 8) svc_line_put(line, "PARTSTAT", statuses[p->status]);
		if (p->type > 1 && p->type < 5) svc_line_put(line, "CUTYPE", kinds[p->type]);
	}
	return line;
}

static void set_plain(struct svc_component* c, const char* name, const char* value)
{
	struct svc_line* line = svc_line_find(c, name, 0);

	if (line != NULL && value != NULL && strcmp(line->value, value) == 0)
		return;
	svc_line_remove(c, name);
	if (value != NULL && value[0] != 0)
		svc_line_add(c, name, value);
}

void svc_item_write(struct svc_component* c, const struct svc_item* i)
{
	char text[64];
	int k;

	svc_text_set(c, "UID", i->uid);
	svc_text_set(c, "SUMMARY", i->title);
	svc_text_set(c, "LOCATION", i->location);
	svc_text_set(c, "DESCRIPTION", i->notes);
	set_plain(c, "URL", i->url);
	set_plain(c, "RRULE", i->rule);
	set_utc(c, "DTSTAMP", i->modified != 0 ? i->modified : (int64_t) time(NULL));
	set_utc(c, "CREATED", i->created);
	set_utc(c, "LAST-MODIFIED", i->modified);
	svc_line_remove(c, "DTSTART");
	svc_line_remove(c, "DURATION");
	svc_line_remove(c, i->is_reminder ? "DUE" : "DTEND");
	if (i->has_start)
		when_line(c, "DTSTART", &i->start);
	if (i->has_end)
		when_line(c, i->is_reminder ? "DUE" : "DTEND", &i->end);
	svc_line_remove(c, "RECURRENCE-ID");
	if (i->has_occurrence)
		when_line(c, "RECURRENCE-ID", &i->occurrence);
	svc_line_remove(c, "EXDATE");
	for (k = 0; k < i->except_count; k++)
		when_line(c, "EXDATE", &i->except[k]);
	if (i->is_reminder)
	{
		set_utc(c, "COMPLETED", i->completed ? i->completed_at != 0 ? i->completed_at : (int64_t) time(NULL) : 0);
		set_plain(c, "STATUS", i->completed ? "COMPLETED" : "NEEDS-ACTION");
		set_plain(c, "PERCENT-COMPLETE", i->completed ? "100" : NULL);
		snprintf(text, sizeof(text), "%d", i->priority);
		set_plain(c, "PRIORITY", i->priority > 0 ? text : NULL);
	}
	else
	{
		set_plain(c, "STATUS", i->status == 1 ? "CONFIRMED" : i->status == 2 ? "TENTATIVE" : i->status == 3 ? "CANCELLED" : NULL);
		set_plain(c, "TRANSP", i->availability == 1 ? "TRANSPARENT" : "OPAQUE");
	}
	snprintf(text, sizeof(text), "%.6f;%.6f", i->latitude, i->longitude);
	set_plain(c, "GEO", i->has_place ? text : NULL);
	svc_line_remove(c, "ORGANIZER");
	if (i->has_organizer)
		write_person(c, "ORGANIZER", &i->organizer);
	svc_line_remove(c, "ATTENDEE");
	for (k = 0; k < i->people_count; k++)
		write_person(c, "ATTENDEE", &i->people[k]);
	if (!i->new_alarms)
		return;
	for (k = c->child_count - 1; k >= 0; k--)
		if (strcmp(c->children[k]->name, "VALARM") == 0)
			svc_component_free(svc_component_take(c, k));
	for (k = 0; k < i->alarm_count; k++)
	{
		const struct svc_alarm* a = &i->alarms[k];
		struct svc_component* alarm = svc_component_new("VALARM");
		struct svc_line* line;

		if (alarm == NULL)
			return;
		svc_line_add(alarm, "ACTION", a->mail != NULL ? "EMAIL" : a->sound != NULL ? "AUDIO" : "DISPLAY");
		if (a->absolute)
		{
			set_utc(alarm, "TRIGGER", a->when);
			svc_line_put(svc_line_find(alarm, "TRIGGER", 0), "VALUE", "DATE-TIME");
		}
		else
		{
			duration_text(a->when, text);
			line = svc_line_add(alarm, "TRIGGER", text);
			if (a->from_end)
				svc_line_put(line, "RELATED", "END");
		}
		svc_text_set(alarm, "DESCRIPTION", i->title != NULL && i->title[0] != 0 ? i->title : "Reminder");
		if (a->mail != NULL)
		{
			svc_text_set(alarm, "SUMMARY", i->title != NULL && i->title[0] != 0 ? i->title : "Reminder");
			snprintf(text, sizeof(text), "mailto:%s", a->mail);
			svc_line_add(alarm, "ATTENDEE", text);
		}
		svc_component_add(c, alarm);
	}
}

/* ---- series ---- */

static const char* kind_of(const struct svc_component* object) { return svc_component_find(object, "VTODO", 0) != NULL ? "VTODO" : "VEVENT"; }

/* The component of the series itself (NULL), or of the day that differs. */
static struct svc_component* part_of(const struct svc_component* object, const struct svc_when* occurrence, const struct svc_zones* zones)
{
	struct svc_component* c;
	struct svc_when w;
	int i;

	for (i = 0; (c = svc_component_find(object, kind_of(object), i)) != NULL; i++)
	{
		int there = svc_when_read(svc_line_find(c, "RECURRENCE-ID", 0), &w) == 0;

		if (occurrence == NULL ? !there : there && zones->epoch(zones->context, &w) == zones->epoch(zones->context, occurrence))
			return c;
	}
	return NULL;
}

struct listing {
	const struct svc_component* object;
	const struct svc_item* series;
	const struct svc_zones* zones;
	int64_t from, to, length;
	void (*each)(void* context, const struct svc_item* item, int64_t start, int64_t end, const struct svc_when* occurrence, int detached);
	void* context;
};

/* The end of a day of the series: as long after it by the wall clock as the first day's */
static int64_t end_after(const struct listing* l, const struct svc_when* when, int64_t start)
{
	const struct svc_item* s = l->series;
	struct svc_when end;
	int64_t seconds;

	if (!s->has_end || strcmp(s->start.zone, s->end.zone) != 0)
		return start + l->length;
	seconds = (svc_when_days(s->end.year, s->end.month, s->end.day) - svc_when_days(s->start.year, s->start.month, s->start.day)) * 86400
		+ (s->end.hour - s->start.hour) * 3600 + (s->end.minute - s->start.minute) * 60 + s->end.second - s->start.second;
	if (seconds < 86400)
		return start + l->length;
	seconds += svc_when_days(when->year, when->month, when->day) * 86400 + when->hour * 3600 + when->minute * 60 + when->second;
	end = *when;
	svc_when_from_days(seconds / 86400, &end);
	end.hour = (int) (seconds % 86400 / 3600); end.minute = (int) (seconds / 60 % 60); end.second = (int) (seconds % 60);
	return l->zones->epoch(l->zones->context, &end);
}

static int touches(const struct listing* l, int64_t start, int64_t end)
{
	return start < l->to && (end > l->from || start >= l->from);
}

static int list_one(void* context, const struct svc_when* when, int64_t start)
{
	struct listing* l = context;
	int64_t end = end_after(l, when, start);
	int k;

	for (k = 0; k < l->series->except_count; k++)
	{
		const struct svc_when* x = &l->series->except[k];

		if (x->date_only && !when->date_only ? x->year == when->year && x->month == when->month && x->day == when->day : l->zones->epoch(l->zones->context, x) == start)
			return 1;
	}
	if (part_of(l->object, when, l->zones) == NULL && touches(l, start, end))
		l->each(l->context, l->series, start, end, l->series->rule != NULL ? when : NULL, 0);
	return 1;
}

void svc_object_events(const struct svc_component* object, int64_t from, int64_t to, const struct svc_zones* zones,
	void (*each)(void* context, const struct svc_item* item, int64_t start, int64_t end, const struct svc_when* occurrence, int detached), void* context)
{
	struct listing l = { .object = object, .zones = zones, .from = from, .to = to, .each = each, .context = context };
	struct svc_component* c;
	struct svc_item item;
	int i;

	for (i = 0; (c = svc_component_find(object, "VEVENT", i)) != NULL; i++)
	{
		int64_t start;

		if (svc_item_read(c, &item) != 0 || !item.has_start)
		{
			svc_item_clear(&item);
			continue;
		}
		start = zones->epoch(zones->context, &item.start);
		l.length = item.has_end ? zones->epoch(zones->context, &item.end) - start : 0;
		if (l.length < 0)
			l.length = 0;
		l.series = &item;
		if (item.has_occurrence)
		{
			if (touches(&l, start, start + l.length))
				each(context, &item, start, start + l.length, &item.occurrence, 1);
		}
		else
		{
			int k;
			const struct svc_line* line;

			svc_repeat(item.rule, &item.start, from - l.length - 7200, to, zones, list_one, &l);
			for (k = 0; (line = svc_line_find(c, "RDATE", k)) != NULL; k++)
			{
				struct svc_line one = *line;
				char *list = strdup(line->value), *part, *save = NULL;
				struct svc_when w;

				for (part = list != NULL ? strtok_r(list, ",", &save) : NULL; part != NULL; part = strtok_r(NULL, ",", &save))
				{
					one.value = part;
					if (svc_when_read(&one, &w) == 0 && svc_when_compare(&w, &item.start) != 0)
						list_one(&l, &w, zones->epoch(zones->context, &w));
				}
				free(list);
			}
		}
		svc_item_clear(&item);
	}
}

static int count_one(void* context, const struct svc_when* when, int64_t epoch) { (void) when; (void) epoch; ++*(int*) context; return 1; }

/* Ends the rule before the day. *rest gets the rule of what comes after: without the times that are over. */
static char* end_rule(const char* rule, const struct svc_when* start, const struct svc_when* before, const struct svc_zones* zones, char** rest)
{
	int64_t at = zones->epoch(zones->context, before);
	char *ended = malloc(strlen(rule) + 64), *copy = strdup(rule), *part, *save = NULL, *tail = malloc(strlen(rule) + 64);
	struct svc_when until = { .zone = "UTC" };
	char text[32];
	int gone = 0;

	if (ended == NULL || copy == NULL || tail == NULL)
	{
		free(ended); free(copy); free(tail);
		return NULL;
	}
	svc_repeat(rule, start, zones->epoch(zones->context, start), at, zones, count_one, &gone);
	ended[0] = tail[0] = 0;
	for (part = strtok_r(copy, ";", &save); part != NULL; part = strtok_r(NULL, ";", &save))
	{
		if (strncasecmp(part, "COUNT=", 6) != 0 && strncasecmp(part, "UNTIL=", 6) != 0)
		{
			strcat(strcat(ended, ended[0] != 0 ? ";" : ""), part);
			strcat(strcat(tail, tail[0] != 0 ? ";" : ""), part);
		}
		else if (strncasecmp(part, "UNTIL=", 6) == 0)
			strcat(strcat(tail, ";"), part);
		else
			sprintf(tail + strlen(tail), ";COUNT=%d", atoi(part + 6) > gone ? atoi(part + 6) - gone : 1);
	}
	if (before->date_only)
	{
		until = *before;
		svc_when_from_days(svc_when_days(before->year, before->month, before->day) - 1, &until);
	}
	else
	{
		int64_t end = at - 1, days = end >= 0 ? end / 86400 : -((-end + 86399) / 86400);

		svc_when_from_days(days, &until);
		end -= days * 86400;
		until.hour = (int) (end / 3600); until.minute = (int) (end / 60 % 60); until.second = (int) (end % 60);
	}
	when_text(&until, text);
	strcat(strcat(ended, ";UNTIL="), text);
	free(copy);
	if (rest != NULL)
		*rest = tail;
	else
		free(tail);
	return ended;
}

/* The days that differ, from the given one on (NULL: all) */
static void drop_parts(struct svc_component* object, const struct svc_when* from, const struct svc_zones* zones)
{
	struct svc_when w;
	int i;

	for (i = object->child_count - 1; i >= 0; i--)
		if (svc_when_read(svc_line_find(object->children[i], "RECURRENCE-ID", 0), &w) == 0
			&& (from == NULL || zones->epoch(zones->context, &w) >= zones->epoch(zones->context, from)))
			svc_component_free(svc_component_take(object, i));
}

int svc_object_save(struct svc_component* object, const struct svc_item* item, const struct svc_when* occurrence, enum svc_span span,
	const char* next_uid, const struct svc_zones* zones, struct svc_component** next)
{
	struct svc_component *series = part_of(object, NULL, zones), *c;
	struct svc_item old, changed;
	int first;

	if (next != NULL)
		*next = NULL;
	if (series == NULL || svc_item_read(series, &old) != 0)
	{
		if (series == NULL && (series = svc_component_new(item->is_reminder ? "VTODO" : "VEVENT")) != NULL && svc_component_add(object, series) != 0)
			return -1;
		if (series == NULL)
			return -1;
		svc_item_write(series, item);
		return 0;
	}
	first = occurrence == NULL || old.rule == NULL || zones->epoch(zones->context, occurrence) <= zones->epoch(zones->context, &old.start);
	if (old.rule == NULL || occurrence == NULL || (first && span == SVC_FUTURE))
	{
		/* The whole. When its time moves, the days that differed have lost what they stood for. */
		if (old.rule != NULL && (item->rule == NULL || strcmp(old.rule, item->rule) != 0 || svc_when_compare(&old.start, &item->start) != 0))
			drop_parts(object, NULL, zones);
		svc_item_write(series, item);
		svc_item_clear(&old);
		return 0;
	}
	svc_item_copy(&changed, item);
	if (span == SVC_THIS)
	{
		if ((c = part_of(object, occurrence, zones)) == NULL)
		{
			c = svc_component_copy(series);
			if (c != NULL)
				svc_line_remove(c, "RDATE");
			if (svc_component_add(object, c) != 0)
				c = NULL;
		}
		free(changed.rule);
		changed.rule = NULL;
		changed.except_count = 0;
		changed.has_occurrence = 1;
		changed.occurrence = *occurrence;
		if (c != NULL)
			svc_item_write(c, &changed);
	}
	else
	{
		char *rest = NULL, *ended = end_rule(old.rule, &old.start, occurrence, zones, &rest);
		struct svc_component *more = svc_component_new("");

		c = svc_component_copy(series);
		if (ended == NULL || more == NULL || c == NULL || next == NULL || next_uid == NULL)
		{
			svc_component_free(c);
			svc_component_free(more);
			c = NULL;
		}
		else
		{
			if (changed.rule != NULL && strcmp(changed.rule, old.rule) == 0)
			{
				free(changed.rule);
				changed.rule = rest;
				rest = NULL;
			}
			free(changed.uid);
			changed.uid = strdup(next_uid);
			changed.has_occurrence = 0;
			svc_item_write(c, &changed);
			svc_component_add(more, c);
			*next = more;
			drop_parts(object, occurrence, zones);
			free(old.rule);
			old.rule = ended;
			ended = NULL;
			svc_item_write(series, &old);
		}
		free(ended);
		free(rest);
	}
	svc_item_clear(&changed);
	svc_item_clear(&old);
	return c != NULL ? 0 : -1;
}

int svc_object_remove(struct svc_component* object, const struct svc_when* occurrence, enum svc_span span, const struct svc_zones* zones)
{
	struct svc_component *series = part_of(object, NULL, zones), *part;
	struct svc_item item;
	int left = 1;

	if (series == NULL || svc_item_read(series, &item) != 0)
	{
		if (occurrence != NULL && (part = part_of(object, occurrence, zones)) != NULL)
			drop_parts(object, occurrence, zones);
		return svc_component_find(object, "VEVENT", 0) == NULL && svc_component_find(object, "VTODO", 0) == NULL;
	}
	if (item.rule == NULL || occurrence == NULL || (span == SVC_FUTURE && zones->epoch(zones->context, occurrence) <= zones->epoch(zones->context, &item.start)))
		left = 0;
	else if (span == SVC_THIS)
	{
		struct svc_when* more = realloc(item.except, (size_t) (item.except_count + 1) * sizeof(*more));
		int i;

		if (more != NULL)
		{
			item.except = more;
			more[item.except_count++] = *occurrence;
			if ((part = part_of(object, occurrence, zones)) != NULL)
				for (i = 0; i < object->child_count; i++)
					if (object->children[i] == part)
					{
						svc_component_free(svc_component_take(object, i));
						break;
					}
			svc_item_write(part_of(object, NULL, zones), &item);
		}
	}
	else
	{
		char* ended = end_rule(item.rule, &item.start, occurrence, zones, NULL);

		if (ended != NULL)
		{
			free(item.rule);
			item.rule = ended;
			drop_parts(object, occurrence, zones);
			svc_item_write(part_of(object, NULL, zones), &item);
		}
	}
	svc_item_clear(&item);
	return !left;
}

/* ---- time zones ---- */

static int offset_at(const struct svc_zones* zones, const char* zone, int64_t epoch)
{
	struct svc_when w = { 0 };

	zones->wall(zones->context, epoch, zone, &w);
	return (int) (svc_when_days(w.year, w.month, w.day) * 86400 + w.hour * 3600 + w.minute * 60 + w.second - epoch);
}

static void add_half(struct svc_component* zone, const char* kind, int before, int after, const struct svc_when* wall, int yearly)
{
	static const char days[] = "MOTUWETHFRSASU";
	struct svc_component* half = svc_component_new(kind);
	char text[64];

	if (half == NULL)
		return;
	snprintf(text, sizeof(text), "%c%02d%02d", before < 0 ? '-' : '+', abs(before) / 3600, abs(before) / 60 % 60);
	svc_line_add(half, "TZOFFSETFROM", text);
	snprintf(text, sizeof(text), "%c%02d%02d", after < 0 ? '-' : '+', abs(after) / 3600, abs(after) / 60 % 60);
	svc_line_add(half, "TZOFFSETTO", text);
	when_text(wall, text);
	svc_line_add(half, "DTSTART", text);
	if (yearly)
	{
		int last = wall->day + 7 > month_length(wall->year, wall->month), nth = (wall->day - 1) / 7 + 1, d = weekday(svc_when_days(wall->year, wall->month, wall->day));

		snprintf(text, sizeof(text), "FREQ=YEARLY;BYMONTH=%d;BYDAY=%d%.2s", wall->month, last ? -1 : nth, days + 2 * d);
		svc_line_add(half, "RRULE", text);
	}
	svc_component_add(zone, half);
}

static void add_zone(struct svc_component* calendar, const char* name, int year, const struct svc_zones* zones)
{
	struct svc_component* zone = svc_component_new("VTIMEZONE");
	int64_t at = svc_when_days(year, 1, 1) * 86400, end = at + 366 * 86400LL, low, high;
	int before = offset_at(zones, name, at), after, found = 0;

	if (zone == NULL)
		return;
	svc_line_add(zone, "TZID", name);
	for (; at < end; at += 86400, before = after)
	{
		after = offset_at(zones, name, at + 86400);
		if (after == before)
			continue;
		for (low = at, high = at + 86400; high - low > 1; )
		{
			int64_t middle = (low + high) / 2;

			if (offset_at(zones, name, middle) == before) low = middle;
			else high = middle;
		}
		{   /* the clock as it stood when it was put forward or back */
			struct svc_when wall = { 0 };
			int64_t local = high + before, days = local >= 0 ? local / 86400 : -((-local + 86399) / 86400);

			svc_when_from_days(days, &wall);
			local -= days * 86400;
			wall.hour = (int) (local / 3600); wall.minute = (int) (local / 60 % 60); wall.second = (int) (local % 60);
			add_half(zone, after > before ? "DAYLIGHT" : "STANDARD", before, after, &wall, 1);
		}
		found++;
	}
	if (found == 0)
		add_half(zone, "STANDARD", before, before, &(struct svc_when) { 1970, 1, 1, 0, 0, 0, 0, "" }, 0);
	/* before the events: some readers look only once */
	if (svc_component_add(calendar, zone) == 0)
	{
		memmove(calendar->children + 1, calendar->children, (size_t) (calendar->child_count - 1) * sizeof(zone));
		calendar->children[0] = zone;
	}
}

void svc_object_add_zones(struct svc_component* calendar, const struct svc_component* object, const struct svc_zones* zones)
{
	int i, k, z;

	for (i = 0; i < object->child_count; i++)
		for (k = 0; k < object->children[i]->line_count; k++)
		{
			const struct svc_line* line = object->children[i]->lines[k];
			const char* name = svc_line_parameter(line, "TZID");
			struct svc_component* there;
			struct svc_when w;
			char* id = NULL;

			if (name == NULL || svc_when_read(line, &w) != 0)
				continue;
			for (z = 0; (there = svc_component_find(calendar, "VTIMEZONE", z)) != NULL; z++)
			{
				int same;

				id = svc_text_of(there, "TZID");
				same = id != NULL && strcmp(id, name) == 0;
				free(id);
				if (same)
					break;
			}
			if (there == NULL)
				add_zone(calendar, name, w.year, zones);
		}
}
