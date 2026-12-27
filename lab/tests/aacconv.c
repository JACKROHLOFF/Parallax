// aacconv FILE.aac OUT.raw: takes the packets out of an ADTS file with AudioFileStream and decodes them with AudioConverter, one at a time, as Firefox does
#include <AudioToolbox/AudioFileStream.h>
#include <AudioToolbox/AudioConverter.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static unsigned char cookie[256]; static UInt32 cookieSize; static AudioStreamBasicDescription in; static struct { char *p; UInt32 n; } packet[20000]; static int packets;
static void prop(void *c, AudioFileStreamID s, AudioFileStreamPropertyID p, UInt32 *f) {
  if (p == kAudioFileStreamProperty_MagicCookieData) { cookieSize = sizeof cookie; AudioFileStreamGetProperty(s, p, &cookieSize, cookie); }
  if (p == kAudioFileStreamProperty_DataFormat) { UInt32 n = sizeof in; AudioFileStreamGetProperty(s, p, &n, &in); } }
static void got(void *c, UInt32 n, UInt32 k, const void *data, AudioStreamPacketDescription *d) { for (UInt32 i = 0; i < k; i++) { packet[packets].p = malloc(d[i].mDataByteSize); packet[packets].n = d[i].mDataByteSize; memcpy(packet[packets++].p, (char *) data + d[i].mStartOffset, d[i].mDataByteSize); } }
static int next; static AudioStreamPacketDescription desc;
static OSStatus feed(AudioConverterRef c, UInt32 *n, AudioBufferList *l, AudioStreamPacketDescription **d, void *u) {
  int *left = u; if (!*left) { *n = 0; return 'MOAR'; } *left = 0; *n = 1; l->mBuffers[0].mNumberChannels = in.mChannelsPerFrame; l->mBuffers[0].mData = packet[next].p; l->mBuffers[0].mDataByteSize = packet[next].n; desc.mStartOffset = 0; desc.mVariableFramesInPacket = 0; desc.mDataByteSize = packet[next].n; if (d) *d = &desc; return 0; }
int main(int argc, char **argv) { FILE *f = fopen(argv[1], "rb"), *o = fopen(argv[2], "wb"); static char b[1 << 22]; size_t n = fread(b, 1, sizeof b, f); AudioFileStreamID s; AudioFileStreamOpen(0, prop, got, kAudioFileAAC_ADTSType, &s); AudioFileStreamParseBytes(s, n, b, 0); AudioFileStreamClose(s);
  printf("%d packets, %.0f Hz %u channels, cookie", packets, in.mSampleRate, in.mChannelsPerFrame); for (UInt32 i = 0; i < cookieSize; i++) printf(" %02x", cookie[i]); puts("");
  int flt = argc > 3; AudioStreamBasicDescription out = { in.mSampleRate, kAudioFormatLinearPCM, kAudioFormatFlagIsPacked | (flt ? kAudioFormatFlagIsFloat : kAudioFormatFlagIsSignedInteger), (flt ? 4 : 2) * in.mChannelsPerFrame, 1, (flt ? 4 : 2) * in.mChannelsPerFrame, in.mChannelsPerFrame, flt ? 32 : 16, 0 };
  AudioConverterRef c; OSStatus e = AudioConverterNew(&in, &out, &c); if (e) { printf("new %d\n", (int) e); return 1; }
  if (cookieSize && (e = AudioConverterSetProperty(c, kAudioConverterDecompressionMagicCookie, cookieSize, cookie))) printf("cookie: %d\n", (int) e);
  long total = 0; static char pcm[1 << 18]; for (next = 0; next < packets; next++) { int left = 1; do { UInt32 frames = sizeof pcm / out.mBytesPerFrame; AudioBufferList l = { 1, { { in.mChannelsPerFrame, sizeof pcm, pcm } } }; e = AudioConverterFillComplexBuffer(c, feed, &left, &frames, &l, 0); if (e && e != 'MOAR') { printf("packet %d (%u bytes): error %d\n", next, packet[next].n, (int) e); return 1; } fwrite(pcm, out.mBytesPerFrame, frames, o); total += frames; } while (e != 'MOAR'); }
  printf("%ld samples\n", total); return 0; }
