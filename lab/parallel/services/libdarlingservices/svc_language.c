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
#include "svc_language.h"

#include <math.h>
#include <stdlib.h>
#include <string.h>

#ifndef ENGLISH
#define ENGLISH 25
#endif

#include "generated/svc_language_data.inc"

enum script {
	NONE, LATIN, CYRILLIC, ARABIC, DEVANAGARI, HAN, KANA, HANGUL, GREEK, HEBREW, ARMENIAN, GEORGIAN, THAI, LAO, KHMER, MYANMAR, TIBETAN, GUJARATI, GURMUKHI,
	BENGALI, TAMIL, TELUGU, KANNADA, MALAYALAM, ORIYA, SINHALA, ETHIOPIC, CHEROKEE, MONGOLIAN, SCRIPTS
};

/* Scripts that stand for one language */
static const char* const alone[SCRIPTS] = {
	[HANGUL] = "ko", [GREEK] = "el", [HEBREW] = "he", [ARMENIAN] = "hy", [GEORGIAN] = "ka", [THAI] = "th", [LAO] = "lo", [KHMER] = "km", [MYANMAR] = "my",
	[TIBETAN] = "bo", [GUJARATI] = "gu", [GURMUKHI] = "pa", [BENGALI] = "bn", [TAMIL] = "ta", [TELUGU] = "te", [KANNADA] = "kn", [MALAYALAM] = "ml", [ORIYA] = "or",
	[SINHALA] = "si", [ETHIOPIC] = "am", [CHEROKEE] = "chr", [MONGOLIAN] = "mn",
};

static const struct { uint32_t from, to; uint8_t script; } ranges[] = {
	{ 'A', 'Z', LATIN }, { 'a', 'z', LATIN }, { 0xaa, 0xaa, LATIN }, { 0xba, 0xba, LATIN }, { 0xc0, 0xd6, LATIN }, { 0xd8, 0xf6, LATIN }, { 0xf8, 0x24f, LATIN }, { 0x250, 0x2af, LATIN },
	{ 0x370, 0x373, GREEK }, { 0x376, 0x377, GREEK }, { 0x37b, 0x37d, GREEK }, { 0x37f, 0x37f, GREEK }, { 0x386, 0x386, GREEK }, { 0x388, 0x3ff, GREEK }, { 0x400, 0x481, CYRILLIC }, { 0x48a, 0x52f, CYRILLIC },
	{ 0x531, 0x556, ARMENIAN }, { 0x560, 0x588, ARMENIAN }, { 0x5d0, 0x5f2, HEBREW }, { 0x620, 0x65f, ARABIC }, { 0x66e, 0x6d3, ARABIC }, { 0x6d5, 0x6ef, ARABIC }, { 0x6fa, 0x6ff, ARABIC }, { 0x750, 0x77f, ARABIC },
	{ 0x900, 0x963, DEVANAGARI }, { 0x971, 0x97f, DEVANAGARI }, { 0x980, 0x9e3, BENGALI }, { 0x9f0, 0x9f1, BENGALI }, { 0xa01, 0xa5e, GURMUKHI }, { 0xa70, 0xa75, GURMUKHI }, { 0xa81, 0xae3, GUJARATI },
	{ 0xb01, 0xb63, ORIYA }, { 0xb82, 0xbd7, TAMIL }, { 0xc00, 0xc63, TELUGU }, { 0xc80, 0xce3, KANNADA }, { 0xd00, 0xd63, MALAYALAM }, { 0xd7a, 0xd7f, MALAYALAM }, { 0xd81, 0xdf3, SINHALA },
	{ 0xe01, 0xe3a, THAI }, { 0xe40, 0xe4e, THAI }, { 0xe81, 0xecd, LAO }, { 0xedc, 0xedf, LAO }, { 0xf00, 0xf00, TIBETAN }, { 0xf40, 0xfbc, TIBETAN }, { 0x1000, 0x103f, MYANMAR }, { 0x1050, 0x109f, MYANMAR },
	{ 0x10a0, 0x10ff, GEORGIAN }, { 0x1100, 0x11ff, HANGUL }, { 0x1200, 0x139f, ETHIOPIC }, { 0x13a0, 0x13fd, CHEROKEE }, { 0x1780, 0x17d3, KHMER }, { 0x1820, 0x18aa, MONGOLIAN }, { 0x1c80, 0x1c88, CYRILLIC },
	{ 0x1c90, 0x1cbf, GEORGIAN }, { 0x1e00, 0x1eff, LATIN }, { 0x1f00, 0x1ffc, GREEK }, { 0x3005, 0x3007, HAN }, { 0x3041, 0x3096, KANA }, { 0x309d, 0x309f, KANA }, { 0x30a1, 0x30fa, KANA }, { 0x30fc, 0x30ff, KANA },
	{ 0x3131, 0x318e, HANGUL }, { 0x31f0, 0x31ff, KANA }, { 0x3400, 0x4dbf, HAN }, { 0x4e00, 0x9fff, HAN }, { 0xab70, 0xabbf, CHEROKEE }, { 0xac00, 0xd7a3, HANGUL }, { 0xf900, 0xfaff, HAN }, { 0xfb00, 0xfb06, LATIN },
	{ 0xfb1d, 0xfb4f, HEBREW }, { 0xfb50, 0xfdff, ARABIC }, { 0xfe70, 0xfefc, ARABIC }, { 0xff21, 0xff3a, LATIN }, { 0xff41, 0xff5a, LATIN }, { 0xff66, 0xff9d, KANA }, { 0x20000, 0x3134f, HAN },
};

static int script_of(uint32_t c)
{
	int low = 0, high = (int) (sizeof(ranges) / sizeof(ranges[0])) - 1;

	while (low <= high)
	{
		int middle = (low + high) / 2;

		if (c < ranges[middle].from) high = middle - 1;
		else if (c > ranges[middle].to) low = middle + 1;
		else return ranges[middle].script;
	}
	return NONE;
}

/* The scripts of the table only; towlower would go by the program's locale. */
static uint32_t lower(uint32_t c)
{
	if (c < 0x80) return c >= 'A' && c <= 'Z' ? c + 32 : c;
	if (c >= 0xc0 && c <= 0xde && c != 0xd7) return c + 32;
	if (c == 0x130) return 'i';
	if (c == 0x178) return 0xff;
	if ((c >= 0x139 && c <= 0x148) || (c >= 0x179 && c <= 0x17e) || (c >= 0x4c1 && c <= 0x4ce)) return c & 1 ? c + 1 : c;
	if ((c >= 0x100 && c <= 0x177 && c != 0x138) || c == 0x1a0 || (c >= 0x218 && c <= 0x21f) || (c >= 0x1e00 && c <= 0x1e95) || (c >= 0x1ea0 && c <= 0x1eff) || (c >= 0x460 && c <= 0x481)
		|| (c >= 0x48a && c <= 0x4bf) || (c >= 0x4d0 && c <= 0x52f)) return c | 1;
	if (c == 0x1af) return 0x1b0;
	if (c >= 0x410 && c <= 0x42f) return c + 32;
	if (c >= 0x400 && c <= 0x40f) return c + 80;
	return c;
}

static int listed(const uint16_t* list, int count, uint32_t c)
{
	int low = 0, high = count - 1;

	while (low <= high)
	{
		int middle = (low + high) / 2;

		if (list[middle] == c) return 1;
		if (c < list[middle]) high = middle - 1;
		else low = middle + 1;
	}
	return 0;
}

static void score(float* sums, const uint32_t* table, int count, int languages, const uint32_t run[4], int length)
{
	static const float weights[5] = { 0, 0.5f, 0.7f, 1.0f, 1.2f };
	int stride = 1 + (languages + 7) / 8, low = 0, high = count - 1, k;
	uint32_t hash = 2166136261u;

	for (k = 0; k < length; k++)
		hash = (hash ^ run[k]) * 16777619u;
	hash ^= (uint32_t) length;
	while (low <= high)
	{
		int middle = (low + high) / 2;
		const uint32_t* entry = table + (long) middle * stride;

		if (entry[0] == hash)
		{
			for (k = 0; k < languages; k++)
				sums[k] += weights[length] * (float) (entry[1 + k / 8] >> (4 * (k % 8)) & 15);
			return;
		}
		if (hash < entry[0]) high = middle - 1;
		else low = middle + 1;
	}
}

void svc_language_add(struct svc_language_state* state, const uint16_t* text, long length)
{
	uint32_t last[4] = { 0, 0, 0, 0 };  /* the word's last letters, the newest at the end */
	int have = 0, before = NONE, n;
	long i;

	for (i = 0; i < length; i++)
	{
		uint32_t c = text[i];
		int script;

		if (c >= 0xd800 && c < 0xdc00 && i + 1 < length && text[i + 1] >= 0xdc00 && text[i + 1] < 0xe000)
			c = 0x10000 + ((c - 0xd800) << 10) + (text[++i] - 0xdc00u);
		if (c >= 0x300 && c <= 0x36f)  /* an accent by itself: neither a letter nor the end of a word */
			continue;
		script = script_of(c);
		if (script != before || script == NONE)
			have = 0;
		before = script;
		if (script == NONE)
			continue;
		state->letters[script]++;
		if (script == HAN)
		{
			state->simplified += (uint32_t) listed(ONLY_SIMPLIFIED, sizeof(ONLY_SIMPLIFIED) / 2, c);
			state->traditional += (uint32_t) listed(ONLY_TRADITIONAL, sizeof(ONLY_TRADITIONAL) / 2, c);
		}
		if (script > DEVANAGARI)
			continue;
		memmove(last, last + 1, sizeof(last) - sizeof(last[0]));
		last[3] = lower(c);
		if (have < 4)
			have++;
		for (n = 1; n <= have; n++)
			switch (script)
			{
			case LATIN: score(state->latin, LATIN_RUNS, LATIN_COUNT, sizeof(LATIN_LANGUAGES) / sizeof(char*), last + 4 - n, n); break;
			case CYRILLIC: score(state->cyrillic, CYRILLIC_RUNS, CYRILLIC_COUNT, sizeof(CYRILLIC_LANGUAGES) / sizeof(char*), last + 4 - n, n); break;
			case ARABIC: score(state->arabic, ARABIC_RUNS, ARABIC_COUNT, sizeof(ARABIC_LANGUAGES) / sizeof(char*), last + 4 - n, n); break;
			case DEVANAGARI: score(state->devanagari, DEVANAGARI_RUNS, DEVANAGARI_COUNT, sizeof(DEVANAGARI_LANGUAGES) / sizeof(char*), last + 4 - n, n); break;
			}
	}
}

struct guessing {
	const char* const* only;
	double (*favour)(void* context, const char* language);
	void* context;
	struct svc_language_guess all[96];
	int count;
};

static void put(struct guessing* g, const char* language, double weight)
{
	const char* const* o;

	for (o = g->only; o != NULL && *o != NULL && strcmp(*o, language) != 0; o++) {}
	if ((o != NULL && *o == NULL) || g->count >= (int) (sizeof(g->all) / sizeof(g->all[0])))
		return;
	if (g->favour != NULL)
		weight *= g->favour(g->context, language);
	if (weight > 0)
	{
		g->all[g->count].language = language;
		g->all[g->count++].probability = weight;
	}
}

/* Shares out a script's part among its languages: the sums are half logarithms that overlapping runs count more than once. */
static void share(struct guessing* g, double part, const char* const* languages, int count, const float* sums)
{
	double weights[24], best = -1, all = 0;
	int i;

	for (i = 0; i < count; i++)
		best = sums[i] > best ? sums[i] : best;
	for (i = 0; i < count; i++)
	{
		weights[i] = exp((sums[i] - best) * 0.5 * 0.5);
		if (strcmp(languages[i], "en") == 0)  /* what a computer shows of a word or two is English more often than all the others are */
			weights[i] *= ENGLISH;
		all += weights[i];
	}
	for (i = 0; i < count; i++)
		put(g, languages[i], part * weights[i] / all);
}

static int likelier(const void* a, const void* b)
{
	double x = ((const struct svc_language_guess*) a)->probability, y = ((const struct svc_language_guess*) b)->probability;

	return x < y ? 1 : x > y ? -1 : strcmp(((const struct svc_language_guess*) a)->language, ((const struct svc_language_guess*) b)->language);
}

int svc_language_guess(const struct svc_language_state* state, const char* const* only, double (*favour)(void* context, const char* language),
	void* context, struct svc_language_guess* guesses, int most)
{
	struct guessing g = { .only = only, .favour = favour, .context = context };
	double all = 0, east = 3.0 * state->letters[HAN] + state->letters[KANA];  /* one character of Chinese is about a word's worth */
	int i;

	for (i = LATIN; i < SCRIPTS; i++)
		all += state->letters[i];
	all += 2.0 * state->letters[HAN];
	if (all == 0)
		return 0;
	share(&g, state->letters[LATIN] / all, LATIN_LANGUAGES, sizeof(LATIN_LANGUAGES) / sizeof(char*), state->latin);
	share(&g, state->letters[CYRILLIC] / all, CYRILLIC_LANGUAGES, sizeof(CYRILLIC_LANGUAGES) / sizeof(char*), state->cyrillic);
	share(&g, state->letters[ARABIC] / all, ARABIC_LANGUAGES, sizeof(ARABIC_LANGUAGES) / sizeof(char*), state->arabic);
	share(&g, state->letters[DEVANAGARI] / all, DEVANAGARI_LANGUAGES, sizeof(DEVANAGARI_LANGUAGES) / sizeof(char*), state->devanagari);
	if (state->letters[KANA] * 20 > state->letters[HAN])  /* Japanese is never long without kana */
		put(&g, "ja", east / all);
	else if (east > 0)
	{
		double old = (state->traditional + 0.4) / (state->traditional + state->simplified + 1.0);
		double japanese = state->letters[HAN] <= 4 ? 0.15 : 0.02;

		put(&g, "zh-Hans", (1 - japanese) * (1 - old) * east / all);
		put(&g, "zh-Hant", (1 - japanese) * old * east / all);
		put(&g, "ja", japanese * east / all);
	}
	for (i = 0; i < SCRIPTS; i++)
		if (alone[i] != NULL && state->letters[i] > 0)
			put(&g, alone[i], state->letters[i] / all);
	for (all = 0, i = 0; i < g.count; i++)
		all += g.all[i].probability;
	if (g.count == 0 || all <= 0)
		return 0;
	qsort(g.all, (size_t) g.count, sizeof(g.all[0]), likelier);
	for (i = 0; i < g.count && i < most; i++)
	{
		guesses[i] = g.all[i];
		guesses[i].probability /= all;
	}
	return i;
}
