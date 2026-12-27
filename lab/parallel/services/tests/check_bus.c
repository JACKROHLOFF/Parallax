/* The bus and the generated calls against tests/check_bus.py's mock: values of every type there and back, faults, signals, portal requests, threads. */
#include "svc_bus.h"
#include "svc_echo.h"
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

static int failures, checks;
#define CHECK(c) do { checks++; if (!(c)) { printf("FAIL %s:%d %s\n", __FILE__, __LINE__, #c); failures++; } } while (0)
#define WAIT(c) do { int w; for (w = 0; w < 300 && !(c); w++) usleep(10000); CHECK(c); } while (0)

static volatile int ticks, last, nested, prop_count, answered, answer_code;
static char said[64], changed_to[64];
static unsigned tick_watch;

static void on_tick(void* context, const char* path, uint32_t count, const char* text)
{
	uint32_t twice = 0;
	(void) path;
	CHECK(context == &ticks);
	last = (int) count;
	snprintf(said, sizeof(said), "%s", text);
	if (svc_echo_twice(count, &twice, 0, NULL) == 0)  /* a call from inside a handler */
		nested = (int) twice;
	ticks++;
}
static void on_props(void* context, const char* path, const struct svc_value* changed, const struct svc_value* invalidated)
{
	(void) context; (void) path; (void) invalidated;
	snprintf(changed_to, sizeof(changed_to), "%s", svc_str(svc_get(changed, "Name")));
	prop_count++;
}
static void on_portal(void* context, int response, const struct svc_value* results, const struct svc_fault* fault)
{
	(void) fault;
	answer_code = response;
	snprintf(context, 64, "%s", svc_str(svc_get(results, "colour")));
	answered++;
}
static void* many(void* unused)
{
	int i, bad = 0;
	(void) unused;
	for (i = 1; i <= 200; i++)
	{
		uint32_t twice = 0;
		if (svc_echo_twice((uint32_t) i, &twice, 0, NULL) != 0 || twice != (uint32_t) i * 2)
			bad++;
	}
	return (void*) (long) bad;
}

int main(void)
{
	struct svc_fault fault;
	const char* in[] = { "one", "", "drei \xc3\xa4" };
	char **out = NULL, *text = NULL, *path = NULL, result[64] = "";
	int count = 0, length = 0, i, yes = 0;
	uint8_t *bytes = NULL, small = 0;
	int16_t n = 0; uint16_t q = 0; int32_t whole = 0; int64_t x = 0; uint64_t t = 0; double d = 0;
	struct svc_value *answer = NULL, *dict;
	struct svc_echo_props props;
	pthread_t threads[4];

	CHECK(svc_bus_available(SVC_SESSION_BUS));
	CHECK(svc_bus_has_service(SVC_SESSION_BUS, "org.darlinghq.Echo"));
	CHECK(!svc_bus_has_service(SVC_SESSION_BUS, "org.darlinghq.Nobody"));
	CHECK(svc_echo_all(200, 1, -3, 65535, -70000, -5000000000LL, 18446744073709551615ULL, 2.5, "h\xc3\xa9llo", "/a/b", &small, &yes, &n, &q, &whole, &x, &t, &d, &text, &path, 0, &fault) == 0);
	CHECK(small == 200 && yes == 1 && n == -3 && q == 65535 && whole == -70000 && x == -5000000000LL && t == 18446744073709551615ULL && d == 2.5);
	CHECK(text && !strcmp(text, "h\xc3\xa9llo") && path && !strcmp(path, "/a/b"));
	free(text); free(path);
	CHECK(svc_echo_lists(in, 3, "ab\0c", 4, &out, &count, &bytes, &length, 0, &fault) == 0);
	CHECK(count == 3 && !strcmp(out[2], in[2]) && length == 4 && !memcmp(bytes, "ab\0c", 4));
	svc_free_strings(out, count); free(bytes);

	dict = svc_array("{sv}");
	svc_put(dict, "deep", svc_strings('s', in, 2));
	svc_put(dict, "number", svc_int('u', 7));
	CHECK(svc_echo_free(dict, &answer, 0, &fault) == 0);
	CHECK(svc_num(svc_get(svc_item(answer, 0), "number")) == 7 && !strcmp(svc_str(svc_item(svc_get(svc_item(answer, 0), "deep"), 0)), "one"));
	CHECK(svc_get(svc_item(answer, 0), "none") == NULL);
	svc_value_free(answer);
	CHECK(svc_echo_free(NULL, &answer, 0, &fault) == 0);  /* the empty dictionary */
	svc_value_free(answer);

	CHECK(svc_echo_fail(0, &fault) == -1 && !strcmp(fault.name, "org.darlinghq.Echo.Refused") && !strcmp(fault.message, "no"));
	CHECK(svc_echo_child_open("/nobody/here", 0, &fault) == -1 && fault.name[0] != 0);
	CHECK(svc_text('s', "\xff\xfe") == NULL && svc_text('s', "\xed\xa0\x80") == NULL && svc_text('o', "a//b") == NULL && svc_text('o', "/a/") == NULL);
	CHECK(svc_echo_child_open("not a path", 0, &fault) == -1);  /* libdbus would end the process here */
	{   /* an element of another type than the array */
		struct svc_value* wrong = svc_array("{sv}");
		svc_add(wrong, svc_int('u', 1));
		CHECK(svc_echo_free(wrong, &answer, 0, &fault) == -1);
	}

	CHECK(svc_echo_get_props(&props, &fault) == 0 && !strcmp(props.name, "first") && props.level == 3 && props.tags_count == 2 && !strcmp(props.tags[1], "b"));
	svc_echo_free_props(&props);
	CHECK(svc_echo_on_props(NULL, on_props, NULL) != 0);
	CHECK(svc_echo_set_name("second", &fault) == 0);
	WAIT(prop_count == 1);
	CHECK(!strcmp(changed_to, "second"));

	tick_watch = svc_echo_on_tick(NULL, on_tick, (void*) &ticks);
	CHECK(svc_echo_please_tick(5, 0, NULL) == 0);
	WAIT(ticks == 5);
	CHECK(last == 5 && !strcmp(said, "tick 5") && nested == 10);
	svc_unwatch(tick_watch);
	CHECK(svc_echo_please_tick(1, 0, NULL) == 0);
	usleep(100000);
	CHECK(ticks == 5);

	for (i = 0; i < 4; i++) pthread_create(&threads[i], NULL, many, NULL);
	for (i = 0; i < 4; i++) { void* bad = NULL; pthread_join(threads[i], &bad); CHECK(bad == NULL); }

	{   /* the portal: done, cancelled, an old portal's own handle, and a refusal */
		static const char* ways[] = { "red", "cancel", "old", "refuse" };
		int want[] = { 0, 1, 0, -1 };
		for (i = 0; i < 4; i++)
		{
			struct svc_value* arguments = svc_struct();
			svc_add(arguments, svc_text('s', ""));
			svc_add(arguments, svc_text('s', ways[i]));
			svc_portal_request("org.freedesktop.portal.OpenURI", "OpenURI", arguments, NULL, on_portal, result);
			WAIT(answered == i + 1);
			CHECK(answer_code == want[i]);
			CHECK(want[i] != 0 || !strcmp(result, ways[i]));
		}
	}
	CHECK(svc_portal_version("org.freedesktop.portal.OpenURI") == 4 && svc_portal_version("org.freedesktop.portal.Nothing") == 0);
	printf("%d checks, %d failed\n", checks, failures);
	return failures != 0;
}
