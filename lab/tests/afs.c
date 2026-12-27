// afs FILE PIECE: reads an MP3 or ADTS file in pieces of that size with AudioFileStream; prints packets, bytes and a sum over them
#include <AudioToolbox/AudioFileStream.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static unsigned long sum; static long packets, bytes; static int ready, cookie;
static void prop(void *c, AudioFileStreamID s, AudioFileStreamPropertyID p, UInt32 *f) {
  if (p == kAudioFileStreamProperty_MagicCookieData) { UInt32 n = 0; Boolean w; if (!AudioFileStreamGetPropertyInfo(s, p, &n, &w)) cookie = n; }
  if (p == kAudioFileStreamProperty_AudioDataPacketCount) { UInt64 k = 0; UInt32 n = sizeof k; AudioFileStreamGetProperty(s, p, &n, &k); printf("says %llu packets\n", k); }
  if (p == kAudioFileStreamProperty_ReadyToProducePackets) { ready = 1; AudioStreamBasicDescription d; UInt32 n = sizeof d;
    if (!AudioFileStreamGetProperty(s, kAudioFileStreamProperty_DataFormat, &n, &d)) printf("%.0f Hz, %u channels, %u frames a packet, kind %c%c%c%c\n", d.mSampleRate, d.mChannelsPerFrame, d.mFramesPerPacket, d.mFormatID >> 24, d.mFormatID >> 16 & 255, d.mFormatID >> 8 & 255, d.mFormatID & 255); } }
static void got(void *c, UInt32 n, UInt32 k, const void *data, AudioStreamPacketDescription *d) {
  for (UInt32 i = 0; i < k; i++) { packets++; bytes += d[i].mDataByteSize; const unsigned char *p = (const unsigned char *) data + d[i].mStartOffset; for (UInt32 j = 0; j < d[i].mDataByteSize; j++) sum = sum * 31 + p[j]; } }
int main(int argc, char **argv) { FILE *f = fopen(argv[1], "rb"); int piece = atoi(argv[2]); UInt32 hint = argc > 3 && *argv[3] == 'a' ? kAudioFileAAC_ADTSType : argc > 3 && *argv[3] == '3' ? kAudioFileMP3Type : 0;
  AudioFileStreamID s; OSStatus e = AudioFileStreamOpen(0, prop, got, hint, &s); if (e) { printf("open %d\n", (int) e); return 1; }
  char *b = malloc(piece); size_t n; while ((n = fread(b, 1, piece, f)) > 0) if ((e = AudioFileStreamParseBytes(s, n, b, 0))) { printf("error %c%c%c%c\n", e >> 24, e >> 16 & 255, e >> 8 & 255, e & 255); break; }
  printf("packets %ld bytes %ld sum %lx cookie %d\n", packets, bytes, sum, cookie); AudioFileStreamClose(s);
  printf("m4a: %s\n", AudioFileStreamOpen(0, prop, got, kAudioFileM4AType, &s) == kAudioFileStreamError_UnsupportedFileType ? "refused" : "accepted"); return 0; }
