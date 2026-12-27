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
 * Events and reminders as iCalendar has them: what one says, when it happens (repeating rules included), and what becomes of a
 * series when one day or all days from one on are changed. Works on svc_card.h's components; what it doesn't know stays in them.
 */
#ifndef DARLING_SVC_CALENDAR_H_
#define DARLING_SVC_CALENDAR_H_

#include <stdint.h>
#include "svc_card.h"

#ifdef __cplusplus
extern "C" {
#endif

/* A wall clock's time. zone: "" floats, "UTC", or a name such as Europe/Berlin */
struct svc_when {
	int year, month, day, hour, minute, second;
	int date_only;
	char zone[64];
};

/* The system's time zones. An unknown name counts as the local one. */
struct svc_zones {
	int64_t (*epoch)(void* context, const struct svc_when* when);
	void (*wall)(void* context, int64_t epoch, const char* zone, struct svc_when* when);  /* sets everything but date_only */
	void* context;
};

int svc_when_compare(const struct svc_when* a, const struct svc_when* b);                  /* the clocks, not the zones */
int64_t svc_when_days(int year, int month, int day);                                       /* since 1 January 1970 */
void svc_when_from_days(int64_t days, struct svc_when* when);                              /* the date only */

/* Calls each with every time of the series between from and to (epoch, from inclusive), in order, until it answers 0. rule may be
 * NULL. RFC 5545's daily to yearly rules with every BY part of a day or longer; a rule by the hour gives its first time only. */
void svc_repeat(const char* rule, const struct svc_when* start, int64_t from, int64_t to, const struct svc_zones* zones,
	int (*each)(void* context, const struct svc_when* when, int64_t epoch), void* context);

struct svc_alarm { int absolute; int64_t when; int from_end; char* sound; char* mail; };   /* seconds from the start, or an epoch */
struct svc_person { char *name, *address; int role, status, type, is_self; };              /* the numbers are EventKit's: EKParticipantRole, -Status, -Type */

struct svc_item {
	int is_reminder;
	char *uid, *title, *location, *notes, *url, *rule;
	int has_start, has_end;
	struct svc_when start, end;             /* a reminder's end is when it is due */
	int64_t created, modified, completed_at;/* epoch, 0: not known */
	int completed, priority, status, availability;  /* EKEventStatus: 0 none 1 confirmed 2 tentative 3 cancelled; EKEventAvailability: 0 busy 1 free */
	struct svc_when *except; int except_count;      /* EXDATE */
	struct svc_alarm* alarms; int alarm_count;
	struct svc_person* people; int people_count;
	struct svc_person organizer; int has_organizer;
	double latitude, longitude; int has_place;
	int has_occurrence; struct svc_when occurrence; /* RECURRENCE-ID: a day of a series that differs */
	int new_alarms;                                 /* set by whoever changes them: only then svc_item_write touches them */
};

int svc_item_read(const struct svc_component* component, struct svc_item* item);           /* VEVENT or VTODO; svc_item_clear */
/* Puts what the item says into the component; the lines that nothing here stands for stay */
void svc_item_write(struct svc_component* component, const struct svc_item* item);
void svc_item_clear(struct svc_item* item);
void svc_item_copy(struct svc_item* to, const struct svc_item* from);

/* An object is a component "" with the VEVENTs of one UID: the series and the days of it that differ. */
enum svc_span { SVC_THIS = 0, SVC_FUTURE = 1 };
/* Calls each with every occurrence that touches [from, to), overlapping it by more than nothing, or beginning in it. item is that day's. */
void svc_object_events(const struct svc_component* object, int64_t from, int64_t to, const struct svc_zones* zones,
	void (*each)(void* context, const struct svc_item* item, int64_t start, int64_t end, const struct svc_when* occurrence, int detached), void* context);
/*
 * Saves a changed item whose day in the series was occurrence (NULL: it has none, or the whole is meant). SVC_THIS makes or changes the one day;
 * SVC_FUTURE ends the series before that day and answers, in *next, a new object with the rest, under next_uid. 0 or -1.
 */
int svc_object_save(struct svc_component* object, const struct svc_item* item, const struct svc_when* occurrence, enum svc_span span,
	const char* next_uid, const struct svc_zones* zones, struct svc_component** next);
/* Takes a day, or the days from one on, out of the series. 1 when nothing is left of it. */
int svc_object_remove(struct svc_component* object, const struct svc_when* occurrence, enum svc_span span, const struct svc_zones* zones);
/* Adds the VTIMEZONEs that the object's times speak of and it doesn't have: a file must bring its own. */
void svc_object_add_zones(struct svc_component* calendar, const struct svc_component* object, const struct svc_zones* zones);

/* Line values */
int svc_when_read(const struct svc_line* line, struct svc_when* when);
void svc_when_write(struct svc_component* component, const char* name, const struct svc_when* when);
int64_t svc_duration_read(const char* text);

#ifdef __cplusplus
}
#endif
#endif
