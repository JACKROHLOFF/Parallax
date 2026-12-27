/* The C types that other frameworks' headers speak of */
#pragma once
typedef struct __CVBuffer *CVBufferRef;
typedef CVBufferRef CVImageBufferRef, CVPixelBufferRef;
typedef struct __CVPixelBufferPool *CVPixelBufferPoolRef;
typedef struct __CVDisplayLink *CVDisplayLinkRef;
typedef SInt32 CVReturn;
typedef UInt64 CVOptionFlags;
typedef struct { UInt32 version; SInt32 videoTimeScale; SInt64 videoTime; UInt64 hostTime; double rateScalar; SInt64 videoRefreshPeriod; UInt64 smpte[3], flags, reserved; } CVTimeStamp;
