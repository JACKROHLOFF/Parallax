/* The C types that other frameworks' headers speak of */
#pragma once
#include <CoreAudio/CoreAudioTypes.h>
#include <CoreVideo/CoreVideo.h>
typedef SInt64 CMTimeValue, CMTimeEpoch;
typedef SInt32 CMTimeScale;
typedef UInt32 CMTimeFlags;
typedef struct { CMTimeValue value; CMTimeScale timescale; CMTimeFlags flags; CMTimeEpoch epoch; } CMTime;
typedef struct { CMTime start, duration; } CMTimeRange;
typedef struct { CMTimeRange source, target; } CMTimeMapping;
typedef struct { CMTime duration, presentationTimeStamp, decodeTimeStamp; } CMSampleTimingInfo;
typedef struct { SInt32 width, height; } CMVideoDimensions;
typedef const struct opaqueCMFormatDescription *CMFormatDescriptionRef;
typedef CMFormatDescriptionRef CMAudioFormatDescriptionRef, CMVideoFormatDescriptionRef, CMMetadataFormatDescriptionRef, CMTextFormatDescriptionRef;
typedef struct opaqueCMSampleBuffer *CMSampleBufferRef;
typedef struct OpaqueCMBlockBuffer *CMBlockBufferRef;
typedef struct OpaqueCMClock *CMClockRef;
typedef struct OpaqueCMTimebase *CMTimebaseRef;
typedef struct OpaqueCMTaggedBufferGroup *CMTaggedBufferGroupRef;
typedef void *CMClockOrTimebaseRef;
typedef FourCharCode CMMediaType, CMVideoCodecType, CMPixelFormatType;
typedef CFIndex CMItemCount, CMItemIndex;
typedef SInt32 CMPersistentTrackID;
