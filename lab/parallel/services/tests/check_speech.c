/* svc_speech.c against tests/check_speech.py, which speaks speech-dispatcher's protocol. */
#include "svc_speech.h"
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

static int failures, checks;
#define CHECK(c) do { checks++; if (!(c)) { printf("FAIL %s:%d %s\n", __FILE__, __LINE__, #c); failures++; } } while (0)
#define WAIT(c) do { int w; for (w = 0; w < 500 && !(c); w++) usleep(10000); CHECK(c); } while (0)

static char trace[4096];
static volatile int ended, lost, chain, cancelled;
static struct svc_speech* speech;

static void hear(void* context, enum svc_speech_event event, int message, int start, int length)
{
	static const char* names[] = { "began", "word", "ended", "cancelled", "paused", "resumed", "lost" };
	size_t used = strlen(trace);

	CHECK(context == &chain);
	if (event == SVC_SPEECH_WORD)
		snprintf(trace + used, sizeof(trace) - used, "%d-%d ", start, length);
	else
		snprintf(trace + used, sizeof(trace) - used, "%s ", names[event]);
	if (event == SVC_SPEECH_ENDED)
	{
		if (chain > 0)
		{
			struct svc_utterance next = { .text = "next" };
			chain--;
			CHECK(svc_speech_say(speech, &next) > message);  /* from inside the handler */
		}
		ended++;
	}
	if (event == SVC_SPEECH_CANCELLED) cancelled++;
	if (event == SVC_SPEECH_LOST) lost++;
}
static void* hammer(void* unused) { int i; for (i = 0; i < 100; i++) svc_speech_resume(speech); return unused; }

int main(void)
{
	struct svc_voice* voices;
	struct svc_utterance hello = { .text = "Hi, J\xc3\xbcrgen's <3 & \xf0\x9f\x98\x80 you!\n.\n..dots", .voice = "German (Best)", .rate = -20, .pitch = 5, .volume = 100 };
	struct svc_utterance slow = { .text = "slow words here", .language = "de" };
	pthread_t other;
	char* markup;
	int count = 0, i;

	CHECK(svc_speech_rate_from_words(170) == 0 && svc_speech_rate_from_words(80) == -100 && svc_speech_rate_from_words(449) == 100 && svc_speech_rate_from_words(1e9) == 100 && svc_speech_rate_from_words(0) == -100);
	CHECK(svc_speech_pitch_from_factor(1) == 0 && svc_speech_pitch_from_factor(2) == 100 && svc_speech_pitch_from_factor(0.5) == -100 && svc_speech_pitch_from_factor(0) == 0);
	markup = svc_speech_markup("a \xf0\x9f\x98\x80 b<c\x01");
	CHECK(markup && !strcmp(markup, "<speak><mark name=\"0:1\"/>a \xf0\x9f\x98\x80 <mark name=\"5:1\"/>b&lt;<mark name=\"7:1\"/>c </speak>"));
	free(markup);
	markup = svc_speech_markup("");
	CHECK(markup && !strcmp(markup, "<speak></speak>"));
	free(markup);

	CHECK(svc_speech_available());  /* the mock's systemd starts it: nothing listened before */
	voices = svc_speech_voices(&count);
	CHECK(count == 3 && !strcmp(voices[0].name, "English (America)") && !strcmp(voices[0].language, "en-US") && !strcmp(voices[2].language, "zh-Hant-TW"));
	svc_speech_free_voices(voices, count);

	speech = svc_speech_open("My App/1.0", hear, (void*) &chain);
	CHECK(speech != NULL);
	if (speech == NULL)
		return 1;
	CHECK(svc_speech_say(speech, &hello) > 0);
	WAIT(ended == 1);
	CHECK(!strcmp(trace, "began 0-2 4-8 14-1 21-3 30-4 ended "));
	if (strcmp(trace, "began 0-2 4-8 14-1 21-3 30-4 ended ")) printf("%s\n", trace);

	chain = 50;  /* a queue that the handler keeps going while another thread asks for something else */
	pthread_create(&other, NULL, hammer, NULL);
	CHECK(svc_speech_say(speech, &hello) > 0);
	WAIT(ended == 52);
	pthread_join(other, NULL);

	trace[0] = 0;
	CHECK(svc_speech_say(speech, &slow) > 0);
	WAIT(strstr(trace, "0-4") != NULL);
	CHECK(svc_speech_pause(speech) == 0);
	WAIT(strstr(trace, "paused") != NULL);
	i = (int) strlen(trace);
	usleep(150000);
	CHECK((int) strlen(trace) == i);
	CHECK(svc_speech_resume(speech) == 0);
	WAIT(strstr(trace, "resumed") != NULL);
	CHECK(svc_speech_stop(speech) == 0);
	WAIT(cancelled == 1);

	hello.text = "die now";  /* the mock hangs up */
	svc_speech_say(speech, &hello);
	WAIT(lost == 1);
	CHECK(svc_speech_say(speech, &hello) == -1);
	svc_speech_close(speech);

	speech = svc_speech_open("again", hear, (void*) &chain);
	CHECK(speech != NULL && svc_speech_say(speech, &slow) > 0);
	svc_speech_close(speech);  /* in the middle of it */
	printf("%d checks, %d failed\n", checks, failures);
	return failures != 0;
}
