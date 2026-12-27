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
 * Which language a text is in: the script first, then, where several languages share one, how often its runs of one to
 * four letters are in each. The table is gen/langgen.py's. No service is asked, nothing leaves the process.
 */
#ifndef DARLING_SVC_LANGUAGE_H_
#define DARLING_SVC_LANGUAGE_H_

#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

struct svc_language_guess {
	const char* language;  /* as macOS's NLLanguage has it: en, zh-Hans; it stays */
	double probability;    /* all together 1, or none */
};

/* What is counted while a text comes in, possibly in pieces that each end with a word. All 0 to begin. */
struct svc_language_state {
	uint32_t letters[32];  /* by script */
	uint32_t simplified, traditional;
	float latin[24], cyrillic[8], arabic[4], devanagari[2];
};

void svc_language_add(struct svc_language_state* state, const uint16_t* text, long length);
/*
 * The guesses, best first, into guesses[most]; how many. Nothing with letters means none.
 * only: if not NULL, a list (ended by NULL) of the languages that may come out. favour, if not NULL, gives a factor for a language (1 if it has no wish).
 */
int svc_language_guess(const struct svc_language_state* state, const char* const* only, double (*favour)(void* context, const char* language),
	void* context, struct svc_language_guess* guesses, int most);

#ifdef __cplusplus
}
#endif
#endif
