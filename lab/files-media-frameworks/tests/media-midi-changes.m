// media-midi-changes.m: MIDIServices.h: a client's notify block is told when the MIDI setup changes. Two clients; the second one makes a virtual source, as a synthesizer or a plugged-in keyboard would.
// Not certain, macOS has to say: whether both clients in one process are told. clang -framework CoreMIDI -framework Foundation media-midi-changes.m
#import <CoreMIDI/CoreMIDI.h>
#include "check.h"
int main(void) { @autoreleasepool {
  __block int added = 0, changed = 0; MIDIClientRef listener = 0, maker = 0; MIDIEndpointRef source = 0; ItemCount before = MIDIGetNumberOfSources();
  OSStatus e = MIDIClientCreateWithBlock(CFSTR("listener"), &listener, ^(const MIDINotification *m) { if (m->messageID == 2 /* kMIDIMsgObjectAdded */) added++; if (m->messageID == 1 /* kMIDIMsgSetupChanged */) changed++; });
  OSStatus f = MIDIClientCreate(CFSTR("maker"), NULL, NULL, &maker), g = MIDISourceCreate(maker, CFSTR("a keyboard"), &source);
  expect(!e && !f && !g, "clients and a source", "status %d %d %d", (int) e, (int) f, (int) g); expect(MIDIGetNumberOfSources() == before + 1, "the source counts", "%lu, expected %lu", (unsigned long) MIDIGetNumberOfSources(), (unsigned long) before + 1);
  waitFor(4, ^{ return (BOOL) (added && changed); }); expect(added > 0, "the listener hears that something was added", "%d times", added); expect(changed > 0, "and that the setup changed", "%d times", changed);
  MIDIClientDispose(maker); MIDIClientDispose(listener); return finish();
} }
