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
 * The person's calendars and address books as ordinary files of the desktop: a collection is one .ics or .vcf file, which GNOME
 * Calendar, KOrganizer and Thunderbird can open and keep an eye on, or a folder with one file for each item ("vdir", as vdirsyncer, khal and
 * khard keep them, which brings CalDAV and CardDAV). Both kinds lie side by side in one folder and are read and written alike.
 *
 * A change takes the store's lock, reads the file again, changes the one item and puts the new file in the old one's place, so that
 * neither another program of ours nor the item that a desktop program has just saved gets lost.
 */
#ifndef DARLING_SVC_STORE_H_
#define DARLING_SVC_STORE_H_

#include "svc_card.h"

#ifdef __cplusplus
extern "C" {
#endif

enum svc_store_kind { SVC_CALENDARS = 0, SVC_CONTACTS = 1 };

struct svc_collection {
	char* id;        /* the file's or folder's name: it stays when the collection gets another name */
	char* name;
	char* color;     /* #rrggbb, or NULL */
	int writable;
	int events, reminders;   /* what it is for (calendars) */
};

struct svc_store;
/* folder NULL: $DARLING_CALENDARS or $DARLING_CONTACTS, else calendars or contacts in $XDG_DATA_HOME or ~/.local/share of the Linux
 * home, home being that home's path as this process sees it. It is made when the first thing is saved. */
struct svc_store* svc_store_open(enum svc_store_kind kind, const char* folder, const char* home);
void svc_store_close(struct svc_store* store);
const char* svc_store_folder(const struct svc_store* store);

/* Looks at the folder again. 1 if anything differs from what was known, whoever changed it. The calls below that change something do it first;
 * those that read don't, so that what they gave stays. */
int svc_store_refresh(struct svc_store* store);

/* Belong to the store and stay until the next call that changes or refreshes it */
int svc_store_count(struct svc_store* store);
const struct svc_collection* svc_store_collection(struct svc_store* store, int index);
int svc_store_index(struct svc_store* store, const char* id);   /* -1 */

/* What is in a collection: one object for each UID, a component "" with its VEVENTs, VTODOs or VCARD. */
int svc_store_objects(struct svc_store* store, int collection);
const struct svc_component* svc_store_object(struct svc_store* store, int collection, int index, const char** uid);
const struct svc_component* svc_store_find(struct svc_store* store, const char* uid, int* collection);

/* 0 or -1 (errno says why). zones may be NULL. put: a new object, or in place of the one with the UID; it is copied. */
int svc_store_put(struct svc_store* store, const char* collection_id, const char* uid, const struct svc_component* object,
	void (*add_zones)(struct svc_component* file, const struct svc_component* object, const void* context), const void* context);
int svc_store_remove(struct svc_store* store, const char* collection_id, const char* uid);
/* A new collection; its id in id[256] */
int svc_store_make(struct svc_store* store, const char* name, const char* color, int events, int reminders, char* id);
int svc_store_describe(struct svc_store* store, const char* collection_id, const char* name, const char* color);
int svc_store_discard(struct svc_store* store, const char* collection_id);

/* A new UID, in capitals as macOS writes them: 37 bytes with the end */
void svc_new_uid(char out[37]);

#ifdef __cplusplus
}
#endif
#endif
