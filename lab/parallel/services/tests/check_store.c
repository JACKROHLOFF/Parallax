/* Calendars and contacts: svc_card, svc_calendar, svc_contact and svc_store. Nothing outside a folder in /tmp is touched.
 * With "repeat" it reads lines RULE|START|FROM|TO and answers the days: tests/repeat-against-dateutil.py compares them with python-dateutil's. */
#include "svc_calendar.h"
#include "svc_contact.h"
#include "svc_store.h"
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <time.h>
#include <unistd.h>

static int failures, checks;
#define CHECK(c) do { checks++; if (!(c)) { printf("FAIL %s:%d %s\n", __FILE__, __LINE__, #c); failures++; } } while (0)
#define SAME(a, b) do { const char *x_ = (a), *y_ = (b); checks++; if (x_ == NULL || strcmp(x_, y_) != 0) { printf("FAIL %s:%d %s is \"%s\", not \"%s\"\n", __FILE__, __LINE__, #a, x_ ? x_ : "(null)", y_); failures++; } } while (0)

/* The C library's zones; the tests that use them run on one thread. */
static void use(const char* zone) { setenv("TZ", zone[0] ? zone : "America/Los_Angeles", 1); tzset(); }
static int64_t epoch_of(void* context, const struct svc_when* w)
{
	struct tm t = { .tm_year = w->year - 1900, .tm_mon = w->month - 1, .tm_mday = w->day, .tm_hour = w->hour, .tm_min = w->minute, .tm_sec = w->second, .tm_isdst = -1 };
	(void) context;
	use(w->zone);
	return mktime(&t);
}
static void wall_of(void* context, int64_t epoch, const char* zone, struct svc_when* w)
{
	time_t e = (time_t) epoch;
	struct tm t;
	(void) context;
	use(zone);
	localtime_r(&e, &t);
	w->year = t.tm_year + 1900; w->month = t.tm_mon + 1; w->day = t.tm_mday; w->hour = t.tm_hour; w->minute = t.tm_min; w->second = t.tm_sec;
	snprintf(w->zone, sizeof(w->zone), "%s", zone);
}
static const struct svc_zones zones = { epoch_of, wall_of, NULL };

static int say(void* context, const struct svc_when* w, int64_t epoch) { (void) context; (void) epoch; printf("%04d%02d%02d ", w->year, w->month, w->day); return 1; }

static char list[4096];
static void event(void* context, const struct svc_item* item, int64_t start, int64_t end, const struct svc_when* occurrence, int detached)
{
	struct svc_when w = { 0 };
	size_t n = strlen(list);
	(void) context; (void) occurrence;
	wall_of(NULL, start, "Europe/Berlin", &w);
	snprintf(list + n, sizeof(list) - n, "%02d%02dT%02d%02d+%d%s%s ", w.month, w.day, w.hour, w.minute, (int) (end - start) / 60, detached ? "!" : "", detached ? item->title : "");
}
static const char* events(const struct svc_component* object, const char* from, const char* to)
{
	struct svc_when a = { .zone = "UTC" }, b = { .zone = "UTC" };
	sscanf(from, "%4d%2d%2d", &a.year, &a.month, &a.day);
	sscanf(to, "%4d%2d%2d", &b.year, &b.month, &b.day);
	list[0] = 0;
	svc_object_events(object, epoch_of(NULL, &a), epoch_of(NULL, &b), &zones, event, NULL);
	return list;
}
static struct svc_component* object_of(const char* text)
{
	struct svc_component *root = svc_card_parse(text, strlen(text)), *object = svc_component_new(""), *calendar = svc_component_find(root, "VCALENDAR", 0);
	int i;
	for (i = 0; i < calendar->child_count; )
		if (strcmp(calendar->children[i]->name, "VEVENT") == 0) svc_component_add(object, svc_component_take(calendar, i)); else i++;
	svc_component_free(root);
	return object;
}

static void cards(void)
{
	static const char text[] = "BEGIN:VCARD\r\nVERSION:3.0\r\nN:M\xc3\xbcller\\, jr;Zo\xc3\xab;;;\r\nitem1.TEL;type=pref:+1 555\r\nitem1.X-ABLabel:boat\r\nX-ODD;P=\"a:b;c\";Q=^nx:keep \r\n this\\n\r\nTEL;HOME;FAX:1\nEND:VCARD\r\nEND:NOTHING\r\nrubbish\r\nBEGIN:VCARD\r\nFN:open";
	struct svc_component *root = svc_card_parse(text, sizeof(text) - 1), *card = svc_component_find(root, "VCARD", 0), *again;
	char *out, *twice, *part;
	size_t length = 0;
	char longer[400] = "NOTE:";
	int i;

	CHECK(root != NULL && card != NULL && svc_component_find(root, "VCARD", 1) != NULL && root->child_count == 2);
	part = svc_text_part(svc_line_find(card, "N", 0)->value, ';', 0); SAME(part, "M\xc3\xbcller, jr"); free(part);
	SAME(svc_line_find(card, "TEL", 0)->group, "item1");
	CHECK(svc_line_has(svc_line_find(card, "TEL", 1), "TYPE", "home") && svc_line_has(svc_line_find(card, "TEL", 1), "TYPE", "FAX"));
	SAME(svc_line_parameter(svc_line_find(card, "X-ODD", 0), "P"), "a:b;c"); SAME(svc_line_parameter(svc_line_find(card, "X-ODD", 0), "Q"), "\nx");
	SAME(svc_line_find(card, "X-ODD", 0)->value, "keep this\\n");
	out = svc_card_write(root, &length);
	again = svc_card_parse(out, length);
	twice = svc_card_write(again, NULL);
	SAME(twice, out);
	svc_component_free(again); free(twice); free(out);
	svc_component_free(root);
	for (i = 0; i < 60; i++) strcat(longer, "\xc3\xa4\xe2\x82\xac");  /* folds may not cut a character */
	root = svc_card_parse(longer, strlen(longer));
	out = svc_card_write(root, &length);
	for (part = strtok(out, "\r\n"); part != NULL; part = strtok(NULL, "\r\n")) CHECK(strlen(part) <= 75 && ((unsigned char) part[1] & 0xc0) != 0x80);
	free(out);
	svc_component_free(root);
	part = svc_text_written("a,b;c\\d\r\ne\nf"); SAME(part, "a\\,b\\;c\\\\d\\ne\\nf"); free(part);
	{   /* anything at all may come in */
		unsigned seed = 7;
		for (i = 0; i < 3000; i++)
		{
			char noise[200];
			static const char* bits[] = { "BEGIN:VCARD\n", "END:VCARD\r\n", "TEL", ";", ":", "=", "\"", "\n ", "\r\n", "\\", "^", ".", "TYPE=HOME", "ADR", "BDAY:1990-02-31", "\xc3", "RRULE:FREQ=DAILY;BYDAY=", "PHOTO;ENCODING=b:QUJD" };
			size_t n = 0;
			while (n < 150) n += (size_t) snprintf(noise + n, sizeof(noise) - n, "%s", bits[rand_r(&seed) % 18]);
			root = svc_card_parse(noise, n);
			if ((card = svc_component_find(root, "VCARD", 0)) != NULL) { struct svc_contact c; svc_contact_read(card, &c); svc_contact_write(card, &c); svc_contact_clear(&c); }
			out = svc_card_write(root, NULL);
			free(out);
			svc_component_free(root);
		}
	}
}

static void contacts(void)
{
	static const char text[] = "BEGIN:VCARD\nVERSION:4.0\nUID:urn:uuid:ABC\nFN:Dr. Ada K. Lovelace\nN:Lovelace;Ada;K.;Dr.;\nORG:Engines Ltd;Mathematics\nTEL;TYPE=cell,pref:+44 1\nTEL;TYPE=work;TYPE=fax:+44 2\nitem1.EMAIL:ada@example.org\nitem1.X-ABLabel:poetry\n"
		"ADR;TYPE=home:;Flat 2;1 Main St;London;;W1;UK\nBDAY:--12-10\nX-SOCIALPROFILE;TYPE=twitter;x-user=ada:https://twitter.com/ada\nIMPP:xmpp:ada@jabber.org\nPHOTO:data:image/png;base64,iVBORw0KGgo=\nX-KEEP;A=B:me\nCATEGORIES:friends\nEND:VCARD\n";
	struct svc_component *root = svc_card_parse(text, sizeof(text) - 1), *card = svc_component_find(root, "VCARD", 0), *written;
	struct svc_contact c, d;
	char* out;
	int l, i, p;

	CHECK(svc_contact_read(card, &c) == 0);
	SAME(c.uid, "ABC"); SAME(c.text[SVC_GIVEN_NAME], "Ada"); SAME(c.text[SVC_NAME_PREFIX], "Dr."); SAME(c.text[SVC_DEPARTMENT], "Mathematics");
	CHECK(c.count[SVC_PHONES] == 2 && c.list[SVC_PHONES][0].preferred && c.count[SVC_EMAILS] == 1 && c.birth_month == 12 && c.birth_day == 10 && c.birth_year == 0 && c.image_length == 8);
	SAME(c.list[SVC_PHONES][0].label, "_$!<Mobile>!$_"); SAME(c.list[SVC_PHONES][1].label, "_$!<WorkFAX>!$_"); SAME(c.list[SVC_EMAILS][0].label, "poetry");
	SAME(c.list[SVC_ADDRESSES][0].part[SVC_STREET], "1 Main St\nFlat 2"); SAME(c.list[SVC_PROFILES][0].part[SVC_PROFILE_NAME], "ada"); SAME(c.list[SVC_MESSAGES][0].part[SVC_MESSAGE_SERVICE], "Jabber");
	free(c.text[SVC_FAMILY_NAME]); c.text[SVC_FAMILY_NAME] = strdup("Byron; King"); free(c.text[SVC_FULL_NAME]); c.text[SVC_FULL_NAME] = NULL;
	c.list[SVC_ADDRESSES][0].part[SVC_COUNTRY_CODE] = strdup("gb");
	svc_contact_add(&c, SVC_DATES, "_$!<Anniversary>!$_")->part[0] = strdup("1835-07-08");
	svc_contact_add(&c, SVC_RELATIONS, "_$!<Child>!$_")->part[0] = strdup("Ralph");
	svc_contact_write(card, &c);
	SAME(card->lines[0]->name, "VERSION"); SAME(svc_line_find(card, "X-KEEP", 0)->value, "me"); SAME(svc_line_find(card, "FN", 0)->value, "Dr. Ada K. Byron\\; King");
	out = svc_card_write(card, NULL);
	written = svc_card_parse(out, strlen(out));
	CHECK(svc_contact_read(svc_component_find(written, "VCARD", 0), &d) == 0);
	for (l = 0; l < SVC_CONTACT_LISTS; l++)
	{
		CHECK(c.count[l] == d.count[l]);
		for (i = 0; i < c.count[l] && i < d.count[l]; i++)
		{
			CHECK(c.list[l][i].label == NULL || l == SVC_PROFILES || (d.list[l][i].label && strcmp(c.list[l][i].label, d.list[l][i].label) == 0));
			for (p = 0; p < SVC_PARTS; p++) CHECK((c.list[l][i].part[p] == NULL || c.list[l][i].part[p][0] == 0) || (d.list[l][i].part[p] && strcmp(c.list[l][i].part[p], d.list[l][i].part[p]) == 0));
		}
	}
	CHECK(d.birth_year == 0 && d.birth_month == 12 && d.image_length == 8 && memcmp(c.image, d.image, 8) == 0);
	svc_contact_write(card, &d);  /* a second time nothing piles up */
	free(out); out = svc_card_write(card, NULL);
	{ int labels = 0; const char* q; for (q = out; (q = strstr(q, "X-ABLABEL")) != NULL; q++) labels++; CHECK(labels == 3); if (labels != 3) printf("%s\n", out); }
	free(out);
	svc_contact_clear(&c); svc_contact_clear(&d);
	svc_component_free(written); svc_component_free(root);
}

#define WEEKLY "BEGIN:VCALENDAR\nBEGIN:VEVENT\nUID:w\nDTSTART;TZID=Europe/Berlin:20270105T090000\nDTEND;TZID=Europe/Berlin:20270105T100000\nRRULE:FREQ=WEEKLY;COUNT=20\nEXDATE;TZID=Europe/Berlin:20270119T090000\nSUMMARY:Standup\nX-KEEP:yes\nBEGIN:VALARM\nACTION:DISPLAY\nTRIGGER:-PT15M\nEND:VALARM\nEND:VEVENT\nEND:VCALENDAR\n"

static void calendars(void)
{
	struct svc_component *o = object_of(WEEKLY), *next = NULL, *day;
	struct svc_item item;
	struct svc_when when = { 2027, 1, 12, 9, 0, 0, 0, "Europe/Berlin" }, later = { 2027, 4, 6, 9, 0, 0, 0, "Europe/Berlin" };
	const struct svc_line* line;

	SAME(events(o, "20270101", "20270201"), "0105T0900+60 0112T0900+60 0126T0900+60 ");
	SAME(events(o, "20270325", "20270408"), "0330T0900+60 0406T0900+60 ");  /* nine o'clock stays nine when the clocks change */
	SAME(events(o, "20271001", "20280101"), "");
	CHECK(svc_item_read(o->children[0], &item) == 0 && item.alarm_count == 1 && item.alarms[0].when == -900);
	/* without a day, the whole is meant */
	free(item.title); item.title = strdup("Renamed");
	CHECK(svc_object_save(o, &item, NULL, SVC_THIS, NULL, &zones, NULL) == 0);
	SAME(svc_text_of(o->children[0], "SUMMARY"), "Renamed");
	free(item.title); item.title = strdup("W");
	CHECK(svc_object_save(o, &item, NULL, SVC_THIS, NULL, &zones, NULL) == 0);
	/* one day moves */
	item.start = when; item.start.hour = 11; item.end = item.start; item.end.hour = 13;
	free(item.title); item.title = strdup("Late");
	CHECK(svc_object_save(o, &item, &when, SVC_THIS, NULL, &zones, NULL) == 0);
	SAME(events(o, "20270101", "20270201"), "0105T0900+60 0126T0900+60 0112T1100+120!Late ");
	day = svc_component_find(o, "VEVENT", 1);
	CHECK(svc_line_find(day, "RRULE", 0) == NULL && svc_line_find(day, "EXDATE", 0) == NULL && svc_line_find(day, "RECURRENCE-ID", 0) != NULL && svc_component_find(day, "VALARM", 0) != NULL);
	/* the same day again */
	item.start.hour = 12; item.end.hour = 14;
	CHECK(svc_object_save(o, &item, &when, SVC_THIS, NULL, &zones, NULL) == 0 && o->child_count == 2);
	SAME(events(o, "20270110", "20270114"), "0112T1200+120!Late ");
	/* from April on at ten: two series */
	svc_item_clear(&item);
	svc_item_read(o->children[0], &item);
	item.start = later; item.start.hour = 10; item.end = item.start; item.end.hour = 11;
	CHECK(svc_object_save(o, &item, &later, SVC_FUTURE, "w2", &zones, &next) == 0 && next != NULL);
	SAME(events(o, "20270325", "20270601"), "0330T0900+60 ");
	SAME(events(next, "20270325", "20270601"), "0406T1000+60 0413T1000+60 0420T1000+60 0427T1000+60 0504T1000+60 0511T1000+60 0518T1000+60 ");  /* 20 in all, with the one that was taken out */
	SAME(svc_line_find(next->children[0], "UID", 0)->value, "w2"); SAME(svc_line_find(next->children[0], "X-KEEP", 0)->value, "yes");
	svc_component_free(next);
	svc_item_clear(&item);
	/* taking out: a day that differs, then all from one on, then the rest */
	CHECK(svc_object_remove(o, &when, SVC_THIS, &zones) == 0);
	SAME(events(o, "20270101", "20270201"), "0105T0900+60 0126T0900+60 ");
	when.day = 26;
	CHECK(svc_object_remove(o, &when, SVC_FUTURE, &zones) == 0);
	SAME(events(o, "20270101", "20270601"), "0105T0900+60 ");
	when.day = 5;
	CHECK(svc_object_remove(o, &when, SVC_FUTURE, &zones) == 1);
	svc_component_free(o);

	o = object_of("BEGIN:VCALENDAR\nBEGIN:VEVENT\nUID:d\nDTSTART;VALUE=DATE:20270228\nRRULE:FREQ=YEARLY;UNTIL=20300301\nSUMMARY:all day\nEND:VEVENT\nBEGIN:VEVENT\nUID:e\nDTSTART:20270301T230000Z\nDURATION:P1DT2H\nEND:VEVENT\nEND:VCALENDAR\n");
	CHECK(svc_item_read(o->children[1], &item) == 0 && item.end.day == 3 && item.end.hour == 1);
	svc_item_clear(&item);
	CHECK(svc_item_read(o->children[0], &item) == 0 && item.start.date_only && item.end.date_only && item.end.month == 3 && item.end.day == 1);
	item.status = 2; item.availability = 1; item.has_place = 1; item.latitude = 52.5; item.longitude = -13.25; item.notes = strdup("line\nend"); item.new_alarms = 1;
	item.alarms = calloc(2, sizeof(*item.alarms)); item.alarm_count = 2; item.alarms[0].when = -86400; item.alarms[1].absolute = 1; item.alarms[1].when = 1800000000;
	svc_item_write(o->children[0], &item);
	SAME(svc_line_find(o->children[0], "DTSTART", 0)->value, "20270228"); SAME(svc_line_parameter(svc_line_find(o->children[0], "DTSTART", 0), "VALUE"), "DATE"); SAME(svc_line_find(o->children[0], "DESCRIPTION", 0)->value, "line\\nend");
	svc_item_clear(&item);
	CHECK(svc_item_read(o->children[0], &item) == 0 && item.status == 2 && item.availability == 1 && item.latitude == 52.5 && item.longitude == -13.25 && item.alarm_count == 2 && item.alarms[0].when == -86400 && item.alarms[1].absolute && item.alarms[1].when == 1800000000);
	svc_item_clear(&item);
	svc_component_free(o);

	/* a time zone brought along says what the system's says */
	o = object_of(WEEKLY);
	next = svc_component_new("VCALENDAR");
	svc_object_add_zones(next, o, &zones); svc_object_add_zones(next, o, &zones);
	CHECK(next->child_count == 1 && next->children[0]->child_count == 2);
	line = svc_line_find(svc_component_find(next->children[0], "DAYLIGHT", 0), "RRULE", 0); SAME(line->value, "FREQ=YEARLY;BYMONTH=3;BYDAY=-1SU");
	SAME(svc_line_find(svc_component_find(next->children[0], "DAYLIGHT", 0), "DTSTART", 0)->value, "20270328T020000"); SAME(svc_line_find(svc_component_find(next->children[0], "STANDARD", 0), "DTSTART", 0)->value, "20271031T030000");
	SAME(svc_line_find(svc_component_find(next->children[0], "STANDARD", 0), "TZOFFSETTO", 0)->value, "+0100");
	svc_component_free(next); svc_component_free(o);
}

static char folder[] = "/tmp/storeXXXXXX";
static void* writer(void* number)
{
	struct svc_store* s = svc_store_open(SVC_CALENDARS, folder, NULL);
	int i, bad = 0;
	for (i = 0; i < 20; i++)
	{
		char text[200], uid[40];
		struct svc_component* o;
		snprintf(uid, sizeof(uid), "u-%ld-%d", (long) number, i);
		snprintf(text, sizeof(text), "BEGIN:VEVENT\nUID:%s\nDTSTART:20270101T000000Z\nEND:VEVENT\n", uid);
		o = svc_card_parse(text, strlen(text));
		bad |= svc_store_put(s, "Home.ics", uid, o, NULL, NULL) != 0;
		svc_component_free(o);
	}
	svc_store_close(s);
	return (void*) (long) bad;
}
static void put_file(const char* name, const char* text) { char path[300]; FILE* f; snprintf(path, sizeof(path), "%s/%s", folder, name); f = fopen(path, "w"); fputs(text, f); fclose(f); }
static void zones_for(struct svc_component* file, const struct svc_component* object, const void* context) { svc_object_add_zones(file, object, context); }

static void stores(void)
{
	struct svc_store *s, *other;
	struct svc_component *o = object_of(WEEKLY), *root;
	const struct svc_component* found;
	char id[256], uid[37], path[300], *text;
	pthread_t threads[4];
	int c = -1;
	long i;
	FILE* f;

	CHECK(mkdtemp(folder) != NULL);
	snprintf(path, sizeof(path), "%s/none/yet", folder);
	s = svc_store_open(SVC_CALENDARS, path, NULL);
	CHECK(s != NULL && svc_store_count(s) == 0 && access(path, F_OK) != 0);  /* looking makes nothing */
	svc_store_close(s);
	s = svc_store_open(SVC_CALENDARS, folder, NULL);
	CHECK(svc_store_make(s, "Home", "#ff8800", 1, 0, id) == 0 && strcmp(id, "Home.ics") == 0);
	CHECK(svc_store_make(s, "Home", NULL, 0, 1, id) == 0 && strcmp(id, "Home 2.ics") == 0 && svc_store_make(s, "../x/.y", NULL, 1, 0, id) == 0 && strcmp(id, "_._x_.y.ics") == 0);
	c = svc_store_index(s, "Home.ics");
	CHECK(svc_store_count(s) == 3 && c >= 0); SAME(svc_store_collection(s, c)->name, "Home"); SAME(svc_store_collection(s, c)->color, "#ff8800");
	CHECK(svc_store_collection(s, c)->events && !svc_store_collection(s, c)->reminders && svc_store_collection(s, svc_store_index(s, "Home 2.ics"))->reminders);
	CHECK(svc_store_put(s, "Home.ics", "w", o, zones_for, &zones) == 0);
	other = svc_store_open(SVC_CALENDARS, folder, NULL);
	found = svc_store_find(other, "w", &c);
	CHECK(found != NULL); SAME(events(found, "20270101", "20270110"), "0105T0900+60 ");
	CHECK(svc_store_refresh(other) == 0);
	CHECK(svc_store_remove(s, "Home.ics", "nobody") == 0 && svc_store_describe(s, "Home.ics", "Zuhause", "#112233") == 0);
	CHECK(svc_store_refresh(other) == 1); SAME(svc_store_collection(other, svc_store_index(other, "Home.ics"))->name, "Zuhause");
	CHECK(svc_store_put(s, "None.ics", "w", o, NULL, NULL) == -1);
	/* another program's folder, one file for each event */
	snprintf(path, sizeof(path), "%s/work", folder); CHECK(mkdir(path, 0700) == 0);
	put_file("work/displayname", "Work\n"); put_file("work/color", "#00ff00ff"); put_file("work/a.ics", "BEGIN:VCALENDAR\nX-THEIRS:1\nBEGIN:VEVENT\nUID:strange/uid\nDTSTART:20270102T000000Z\nX-MINE:1\nEND:VEVENT\nEND:VCALENDAR\n"); put_file("work/junk.txt", "BEGIN:VEVENT");
	CHECK(svc_store_refresh(s) == 1); c = svc_store_index(s, "work");
	SAME(svc_store_collection(s, c)->name, "Work"); SAME(svc_store_collection(s, c)->color, "#00ff00"); CHECK(svc_store_objects(s, c) == 1);
	root = svc_component_copy(svc_store_find(s, "strange/uid", NULL)); svc_text_set(root->children[0], "SUMMARY", "changed");
	CHECK(svc_store_put(s, "work", "strange/uid", root, NULL, NULL) == 0); svc_component_free(root);
	snprintf(path, sizeof(path), "%s/work/a.ics", folder); f = fopen(path, "r"); text = calloc(1, 5000); CHECK(f != NULL && fread(text, 1, 4999, f) > 0); if (f) fclose(f);
	CHECK(strstr(text, "X-THEIRS:1") && strstr(text, "X-MINE:1") && strstr(text, "SUMMARY:changed")); free(text);
	CHECK(svc_store_put(s, "work", "../../evil", o, NULL, NULL) == 0 && svc_store_objects(s, svc_store_index(s, "work")) == 2);
	CHECK(svc_store_remove(s, "work", "strange/uid") == 0 && access(path, F_OK) != 0);
	/* four at once lose nothing */
	for (i = 0; i < 4; i++) pthread_create(&threads[i], NULL, writer, (void*) i);
	for (i = 0; i < 4; i++) { void* bad; pthread_join(threads[i], &bad); CHECK(bad == NULL); }
	svc_store_refresh(s); CHECK(svc_store_objects(s, svc_store_index(s, "Home.ics")) == 81);
	CHECK(svc_store_discard(s, "work") == 0 && svc_store_index(s, "work") == -1); snprintf(path, sizeof(path), "ls %s/.removed | grep -q work", folder); CHECK(system(path) == 0);
	svc_store_close(other); svc_store_close(s); svc_component_free(o);

	s = svc_store_open(SVC_CONTACTS, folder, NULL);
	put_file("People.vcf", "BEGIN:VCARD\nFN:No name\nEND:VCARD\nBEGIN:VCARD\nUID:1\nFN:One\nEND:VCARD\n");
	CHECK(svc_store_refresh(s) == 1 && svc_store_count(s) >= 1); c = svc_store_index(s, "People.vcf"); CHECK(svc_store_objects(s, c) == 2);
	{ const char* its = NULL; svc_store_object(s, c, 0, &its); snprintf(path, sizeof(path), "%s", its); CHECK(strncmp(path, "no-uid-", 7) == 0 && svc_store_remove(s, "People.vcf", path) == 0 && svc_store_objects(s, svc_store_index(s, "People.vcf")) == 1); }
	svc_store_close(s);
	svc_new_uid(uid); CHECK(strlen(uid) == 36 && uid[14] == '4' && uid[23] == '-');
	snprintf(path, sizeof(path), "rm -r /tmp/%s", folder + 5); CHECK(system(path) == 0);
}

int main(int argc, char** argv)
{
	if (argc > 1 && strcmp(argv[1], "repeat") == 0)
	{
		char line[1000];
		setenv("TZ", "UTC", 1);
		while (fgets(line, sizeof(line), stdin))
		{
			char rule[600];
			struct svc_when start = { .date_only = 1, .zone = "UTC" }, from = start, to = start;
			if (sscanf(line, "%599[^|]|%4d%2d%2d|%4d%2d%2d|%4d%2d%2d", rule, &start.year, &start.month, &start.day, &from.year, &from.month, &from.day, &to.year, &to.month, &to.day) != 10) return 2;
			svc_repeat(rule, &start, svc_when_days(from.year, from.month, from.day) * 86400, svc_when_days(to.year, to.month, to.day) * 86400, &zones, say, NULL);
			printf("\n");
		}
		return 0;
	}
	cards(); contacts(); calendars(); stores();
	printf("%d checks, %d failed\n", checks, failures);
	return failures != 0;
}
