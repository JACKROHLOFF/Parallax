#!/bin/bash
# all.sh TREE: every guest test of the service bridges that can run here (see run.sh), side by side, each beside its mock service. The tree has the patches in it already (../install.sh). About 20 seconds.
DARLING=$(cd "${1:?the Darling tree with the patches}" && pwd -P); S=$(cd "$(dirname "$0")/.." && pwd -P); W=${WORK:-$(mktemp -d)}; bad=$W/failed; rm -f "$bad"; : "${DBUS_INCLUDE:=}"; export DBUS_INCLUDE
A=$DARLING/src/external/cocotron/AppKit; C=$DARLING/src/external/cocotron; F=$DARLING/src/frameworks; T=$DARLING/tests/src; n=$S/native
r() { local name=$1; shift; local o=$W/$name; mkdir -p $o; OUT=$o "$@" > $o/log 2>&1 && echo "$name: $(grep -c . $o/log) lines, $(grep -m1 -o PASS $o/log)" || { touch "$bad"; echo "$name: FAILED"; grep -v "^ \|warning\|note:\|generated" $o/log | head -${LINES_:-8}; }; }
r language $n/run.sh $DARLING $T/naturallanguage_recognizer.m $F/NaturalLanguage/src/NL{Constants,LanguageRecognizer,Tagger}.m $n/standin/NLTokenizer.m -I$F/NaturalLanguage/include &
r speech-avfaudio $n/mock.sh speech $DARLING $T/avfaudio_speech_service.m $F/AVFAudio/src/AVSpeechSynthesis.m &
r speech-appkit $n/mock.sh speech $DARLING $C/tests/appkit-speech-synthesizer.m $A/NSSpeechSynthesizer.m -I$A/include -I$C/QuartzCore/include &
SHARE_FOR_REAL=1 r share $n/mock.sh share $DARLING $C/tests/appkit-sharing-service-desktop.m $A/NSSharingService.m $A/NSSharingServiceDesktop.m $n/standin/appkit/standin.m -I$n/standin/appkit -I$A/include -I$C/QuartzCore/include -I$A &
JOIN_NETWORK=Cafe JOIN_PASSWORD="right password" r wifi $n/mock.sh wifi $DARLING $T/corewlan_interface.m $F/CoreWLAN/src/CW{Channel,Network,Interface,WiFiClient,Configuration,MutableConfiguration,NetworkProfile,MutableNetworkProfile}.m $n/standin/CoreWLANConstants.m -I$F/CoreWLAN/include &
r calendars $n/run.sh $DARLING $T/eventkit_store.m $F/EventKit/src/EK{Object,Source,Calendar,CalendarItem,Event,Reminder,EventStore,Alarm,Participant,RecurrenceRule,RecurrenceEnd,RecurrenceDayOfWeek,StructuredLocation,Constants}.m $F/EventKit/src/EventKitStore.m $n/standin/Graphics.m -I$F/EventKit/include &
r contacts $n/run.sh $DARLING $T/contacts_store.m $F/Contacts/src/CN{Contact,MutableContact,ContactStore,ContactFetchRequest,FetchRequest,FetchResult,SaveRequest,Group,MutableGroup,Container,ContactFormatter,ContactVCardSerialization,PostalAddressFormatter,ContactsUserDefaults,LabeledValue,PhoneNumber,PostalAddress,MutablePostalAddress,ContactRelation,SocialProfile,InstantMessageAddress,Error}.m $F/Contacts/src/CNChangeHistory{Event,DropEverythingEvent,AddContactEvent,AddGroupEvent,AddMemberToGroupEvent,FetchRequest}.m $F/Contacts/src/ContactsStore.m $F/Contacts/manual.m -I$F/Contacts/include &
wait
[[ ! -e $bad ]]
