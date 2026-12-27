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
 * A person or a company as a vCard has them, in the parts and with the labels that the Contacts framework speaks of.
 * Reads vCard 3 and 4 and most of 2.1; writes 3.0 with the additions of macOS's own cards, which desktop programs read too.
 */
#ifndef DARLING_SVC_CONTACT_H_
#define DARLING_SVC_CONTACT_H_

#include <stdint.h>
#include "svc_card.h"

#ifdef __cplusplus
extern "C" {
#endif

enum svc_contact_text {
	SVC_NAME_PREFIX, SVC_GIVEN_NAME, SVC_MIDDLE_NAME, SVC_FAMILY_NAME, SVC_PREVIOUS_NAME, SVC_NAME_SUFFIX, SVC_NICKNAME, SVC_ORGANIZATION, SVC_DEPARTMENT, SVC_JOB_TITLE,
	SVC_PHONETIC_GIVEN, SVC_PHONETIC_MIDDLE, SVC_PHONETIC_FAMILY, SVC_PHONETIC_ORGANIZATION, SVC_NOTE, SVC_FULL_NAME, SVC_CONTACT_TEXTS
};
enum svc_contact_list { SVC_PHONES, SVC_EMAILS, SVC_URLS, SVC_ADDRESSES, SVC_DATES, SVC_RELATIONS, SVC_PROFILES, SVC_MESSAGES, SVC_CONTACT_LISTS };
/* The parts of a list's entry. Phones, mails, urls, dates (yyyy-mm-dd or --mm-dd) and relations have one. */
enum { SVC_STREET, SVC_SUBLOCALITY, SVC_CITY, SVC_SUBADMINISTRATIVE, SVC_STATE, SVC_POSTAL_CODE, SVC_COUNTRY, SVC_COUNTRY_CODE, SVC_PARTS };
enum { SVC_PROFILE_URL, SVC_PROFILE_NAME, SVC_PROFILE_ID, SVC_PROFILE_SERVICE };
enum { SVC_MESSAGE_NAME, SVC_MESSAGE_SERVICE };

struct svc_labeled { char* label; char* part[SVC_PARTS]; int preferred; };   /* label as Contacts has it: _$!<Home>!$_ or the person's own word */

struct svc_contact {
	char* uid;
	char* text[SVC_CONTACT_TEXTS];
	struct svc_labeled* list[SVC_CONTACT_LISTS];
	int count[SVC_CONTACT_LISTS];
	int is_company, is_group;
	int birth_year, birth_month, birth_day;   /* month 0: none; year 0: not told */
	uint8_t* image;
	int image_length;
	char** members;                            /* a group's: UIDs */
	int member_count;
};

int svc_contact_read(const struct svc_component* card, struct svc_contact* contact);     /* svc_contact_clear */
/* Lines that nothing here stands for stay */
void svc_contact_write(struct svc_component* card, const struct svc_contact* contact);
void svc_contact_clear(struct svc_contact* contact);
/* Adds an empty entry to a list; NULL without memory */
struct svc_labeled* svc_contact_add(struct svc_contact* contact, enum svc_contact_list list, const char* label);

#ifdef __cplusplus
}
#endif
#endif
