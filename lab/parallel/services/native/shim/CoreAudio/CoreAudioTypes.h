/* The C types that other frameworks' headers speak of */
#pragma once
typedef UInt32 AudioFormatID, AudioFormatFlags, AudioChannelLabel, AudioChannelLayoutTag, AudioChannelBitmap, AudioChannelFlags, AudioObjectID, AudioDeviceID, AudioUnitParameterID, AudioUnitScope, AudioUnitElement, AudioFileTypeID;
typedef float AudioUnitParameterValue;
// what the factory's CoreAudio has, it has there
#if __has_include(<CoreAudio/AudioHardwareDeprecated.h>)
#include <CoreAudio/AudioHardwareBase.h>
#include <CoreAudio/AudioHardwareDeprecated.h>
#else
typedef struct AudioStreamBasicDescription { Float64 mSampleRate; AudioFormatID mFormatID; AudioFormatFlags mFormatFlags; UInt32 mBytesPerPacket, mFramesPerPacket, mBytesPerFrame, mChannelsPerFrame, mBitsPerChannel, mReserved; } AudioStreamBasicDescription;
typedef struct { UInt32 mNumberChannels, mDataByteSize; void *mData; } AudioBuffer;
typedef struct { UInt32 mNumberBuffers; AudioBuffer mBuffers[1]; } AudioBufferList;
typedef struct AudioTimeStamp { Float64 mSampleTime; UInt64 mHostTime; Float64 mRateScalar; UInt64 mWordClockTime; struct { SInt16 a, b; UInt32 c, d, e; SInt16 h, m, s, f; } mSMPTETime; UInt32 mFlags, mReserved; } AudioTimeStamp;
#endif
typedef struct { SInt64 mStartOffset; UInt32 mVariableFramesInPacket, mDataByteSize; } AudioStreamPacketDescription;
typedef struct { AudioChannelLabel mChannelLabel; AudioChannelFlags mChannelFlags; Float32 mCoordinates[3]; } AudioChannelDescription;
typedef struct { AudioChannelLayoutTag mChannelLayoutTag; AudioChannelBitmap mChannelBitmap; UInt32 mNumberChannelDescriptions; AudioChannelDescription mChannelDescriptions[1]; } AudioChannelLayout;
typedef struct AudioClassDescription { OSType mType, mSubType, mManufacturer; } AudioClassDescription;
#if __has_include(<AudioToolbox/AudioComponent.h>)
#include <AudioToolbox/AudioComponent.h>
#else
typedef struct AudioComponentDescription { OSType componentType, componentSubType, componentManufacturer; UInt32 componentFlags, componentFlagsMask; } AudioComponentDescription;
#endif
typedef struct OpaqueAudioComponent *AudioComponent;
typedef struct ComponentInstanceRecord *AudioComponentInstance, *AudioUnit;
typedef struct OpaqueMusicSequence *MusicSequence;
typedef Float64 MusicTimeStamp;
typedef struct OpaqueAUGraph *AUGraph;
typedef SInt32 AUNode;
