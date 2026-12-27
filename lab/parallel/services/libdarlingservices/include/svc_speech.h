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
 * Speech through the desktop's speech-dispatcher, by its own text protocol (SSIP, speech-dispatcher's doc/ssip.texi) over its
 * unix socket: no library of the host is loaded. Behind speech-dispatcher stand espeak-ng, Piper, Festival and others; which
 * one speaks is the person's choice in the desktop.
 */
#ifndef DARLING_SVC_SPEECH_H_
#define DARLING_SVC_SPEECH_H_

#ifdef __cplusplus
extern "C" {
#endif

struct svc_voice {
	char* name;      /* what speech-dispatcher calls it */
	char* language;  /* a BCP 47 tag: en-US */
};

enum svc_speech_event {
	SVC_SPEECH_BEGAN,
	SVC_SPEECH_WORD,       /* start and length of the word that comes next, in UTF-16 units of the text */
	SVC_SPEECH_ENDED,
	SVC_SPEECH_CANCELLED,
	SVC_SPEECH_PAUSED,
	SVC_SPEECH_RESUMED,
	SVC_SPEECH_LOST,       /* the service went away; message is 0 */
};

struct svc_speech;
/* On the connection's thread. Every call below may be made from inside. */
typedef void (*svc_speech_fn)(void* context, enum svc_speech_event event, int message, int start, int length);

struct svc_utterance {
	const char* text;      /* UTF-8 */
	const char* voice;     /* a svc_voice's name, or NULL */
	const char* language;  /* or NULL; not looked at when there is a voice */
	int rate;              /* -100 to 100, 0 is the person's own setting */
	int pitch;             /* the same */
	int volume;            /* the same; 100 is the loudest */
};

/* Whether the service answers; starts it through the user's systemd if it is only installed. */
int svc_speech_available(void);
/* NULL if there is no service. name is what the desktop shows as the speaker. */
struct svc_speech* svc_speech_open(const char* name, svc_speech_fn handler, void* context);
/* Waits for a handler that is running, unless it is called by it. Whatever is being said is cut off. */
void svc_speech_close(struct svc_speech* speech);
/* The number of the message (above 0), or -1. Messages of one connection are said one after the other. */
int svc_speech_say(struct svc_speech* speech, const struct svc_utterance* utterance);
int svc_speech_stop(struct svc_speech* speech);
int svc_speech_pause(struct svc_speech* speech);
int svc_speech_resume(struct svc_speech* speech);
/* The voices of the module that would speak. svc_speech_free_voices. */
struct svc_voice* svc_speech_voices(int* count);
void svc_speech_free_voices(struct svc_voice* voices, int count);

/* Words a minute (AppKit's unit; 170 is speech-dispatcher's 0 with espeak-ng, 80 and 449 its ends) to its scale. */
int svc_speech_rate_from_words(double words_per_minute);
/* A factor (AVFAudio's pitchMultiplier, 0.5 to 2) to its scale. */
int svc_speech_pitch_from_factor(double factor);

/* For tests: the SSML that a text becomes, with a mark before every word. free() it. */
char* svc_speech_markup(const char* text);

#ifdef __cplusplus
}
#endif
#endif
