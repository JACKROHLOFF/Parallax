/* svc_language.c. Without arguments: what macOS 27 answered in factory/objc/learned, and rules of our own. With language=file...: how many of the file's lines are told right (tests/language-rate.sh). */
#include "svc_language.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static int failures, checks;
#define CHECK(c) do { checks++; if (!(c)) { printf("FAIL %s:%d %s\n", __FILE__, __LINE__, #c); failures++; } } while (0)

static long widen(const char* text, uint16_t* to, long room)
{
	const unsigned char* p = (const unsigned char*) text;
	long n = 0;

	while (*p != 0 && n + 2 < room)
	{
		unsigned c = *p++, more = c < 0x80 ? 0 : c < 0xe0 ? 1 : c < 0xf0 ? 2 : 3;
		if (more) c &= 0x3fu >> more;
		while (more-- > 0) c = c << 6 | (*p++ & 0x3f);
		if (c >= 0x10000) { to[n++] = (uint16_t) (0xd800 + ((c - 0x10000) >> 10)); to[n++] = (uint16_t) (0xdc00 + (c & 0x3ff)); }
		else to[n++] = (uint16_t) c;
	}
	return n;
}
static const char* told(const char* text, const char* const* only)
{
	static uint16_t wide[65536];
	struct svc_language_state s = { 0 };
	struct svc_language_guess g[3];
	svc_language_add(&s, wide, widen(text, wide, 65536));
	return svc_language_guess(&s, only, NULL, NULL, g, 3) > 0 ? g[0].language : "none";
}
static double like(void* context, const char* language) { return strcmp(language, context) == 0 ? 1e9 : 1; }

int main(int argc, char** argv)
{
	static const char* french_german[] = { "fr", "de", NULL };
	struct svc_language_state s = { 0 };
	struct svc_language_guess g[80];
	uint16_t wide[256];
	double sum = 0;
	int i, n;

	if (argc > 1)
	{
		int all = 0, right = 0;
		for (i = 1; i < argc; i++)
		{
			static char line[65536];
			char* file = strchr(argv[i], '=');
			int here = 0, good = 0;
			FILE* f;
			*file++ = 0;
			if ((f = fopen(file, "r")) == NULL) return 2;
			while (fgets(line, sizeof(line), f)) if (line[0] != '\n') { here++; good += strncmp(told(line, NULL), argv[i], strlen(argv[i])) == 0; }
			fclose(f);
			printf("%s %.1f  ", argv[i], 100.0 * good / here);
			all += here; right += good;
		}
		printf("\nall %.2f of %d lines\n", 100.0 * right / all, all);
		return 0;
	}
	/* macOS's answers */
	CHECK(!strcmp(told("text 1", NULL), "en") && !strcmp(told("text 2", NULL), "en") && !strcmp(told("two\nlines", NULL), "en"));
	CHECK(!strcmp(told("com.example.App", NULL), "en") && !strcmp(told("https://example.com/a?b=c", NULL), "en"));
	CHECK(!strcmp(told("42", NULL), "none") && !strcmp(told("", NULL), "none") && !strcmp(told(" ?!", NULL), "none"));
	/* ours */
	CHECK(!strcmp(told("Das ist ein Haus.", NULL), "de") && !strcmp(told("O\xc3\xb9 est la gare, s'il vous pla\xc3\xaet ?", NULL), "fr") && !strcmp(told("DIES IST GROSS GESCHRIEBEN", NULL), "de"));
	CHECK(!strcmp(told("\xe3\x81\x93\xe3\x82\x93\xe3\x81\xab\xe3\x81\xa1\xe3\x81\xaf\xe4\xb8\x96\xe7\x95\x8c", NULL), "ja") && !strcmp(told("\xec\x95\x88\xeb\x85\x95\xed\x95\x98\xec\x84\xb8\xec\x9a\x94", NULL), "ko"));
	CHECK(!strcmp(told("\xe8\xbf\x99\xe4\xb8\xaa\xe8\xbd\xaf\xe4\xbb\xb6\xe5\xbe\x88\xe5\xa5\xbd", NULL), "zh-Hans") && !strcmp(told("\xe9\x80\x99\xe5\x80\x8b\xe8\xbb\x9f\xe9\xab\x94\xe5\xbe\x88\xe5\xa5\xbd", NULL), "zh-Hant"));
	CHECK(!strcmp(told("\xce\x9a\xce\xb1\xce\xbb\xce\xb7\xce\xbc\xce\xad\xcf\x81\xce\xb1", NULL), "el") && !strcmp(told("\xd7\xa9\xd7\x9c\xd7\x95\xd7\x9d", NULL), "he") && !strcmp(told("\xe0\xb8\xaa\xe0\xb8\xa7\xe0\xb8\xb1\xe0\xb8\xaa\xe0\xb8\x94\xe0\xb8\xb5", NULL), "th"));
	CHECK(!strcmp(told("This is plainly English", french_german), "fr") || !strcmp(told("This is plainly English", french_german), "de"));
	CHECK(!strcmp(told("\xd7\xa9\xd7\x9c\xd7\x95\xd7\x9d", french_german), "none"));
	svc_language_add(&s, wide, widen("Hello there", wide, 256));
	n = svc_language_guess(&s, NULL, NULL, NULL, g, 80);
	for (i = 0; i < n; i++) sum += g[i].probability;
	CHECK(n > 5 && sum > 0.999 && sum < 1.001 && g[0].probability >= g[1].probability && !strcmp(g[0].language, "en"));
	n = svc_language_guess(&s, NULL, like, "it", g, 1);
	CHECK(n == 1 && !strcmp(g[0].language, "it"));
	svc_language_add(&s, wide, widen(" und das ist nun wirklich kein Englisch mehr", wide, 256));
	CHECK(svc_language_guess(&s, NULL, NULL, NULL, g, 1) == 1 && !strcmp(g[0].language, "de"));
	printf("%d checks, %d failed\n", checks, failures);
	return failures != 0;
}
