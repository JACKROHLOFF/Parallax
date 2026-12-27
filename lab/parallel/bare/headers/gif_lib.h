// The part of giflib 5's public interface that Onyx2D uses, written down from its documentation, for the library that is on every Ubuntu.
#pragma once
#include <stdbool.h>
#include <stddef.h>
#define GIFLIB_MAJOR 5
#define GIFLIB_MINOR 2
#define GIFLIB_RELEASE 2
#define GIF_ERROR 0
#define GIF_OK 1
typedef unsigned char GifPixelType, *GifRowType, GifByteType; typedef unsigned int GifPrefixType; typedef int GifWord;
typedef struct GifColorType { GifByteType Red, Green, Blue; } GifColorType; typedef struct ColorMapObject { int ColorCount, BitsPerPixel; bool SortFlag; GifColorType *Colors; } ColorMapObject;
typedef struct GifImageDesc { GifWord Left, Top, Width, Height; bool Interlace; ColorMapObject *ColorMap; } GifImageDesc; typedef struct ExtensionBlock { int ByteCount; GifByteType *Bytes; int Function; } ExtensionBlock;
typedef struct SavedImage { GifImageDesc ImageDesc; GifByteType *RasterBits; int ExtensionBlockCount; ExtensionBlock *ExtensionBlocks; } SavedImage;
typedef struct GifFileType { GifWord SWidth, SHeight, SColorResolution, SBackGroundColor; GifByteType AspectByte; ColorMapObject *SColorMap; int ImageCount; GifImageDesc Image; SavedImage *SavedImages; int ExtensionBlockCount; ExtensionBlock *ExtensionBlocks; int Error; void *UserData, *Private; } GifFileType;
typedef struct GraphicsControlBlock { int DisposalMode; bool UserInputFlag; int DelayTime, TransparentColor; } GraphicsControlBlock; typedef int (*InputFunc)(GifFileType *, GifByteType *, int); typedef int (*OutputFunc)(GifFileType *, const GifByteType *, int);
enum { DISPOSAL_UNSPECIFIED, DISPOSE_DO_NOT, DISPOSE_BACKGROUND, DISPOSE_PREVIOUS }; enum { NO_TRANSPARENT_COLOR = -1, CONTINUE_EXT_FUNC_CODE = 0, COMMENT_EXT_FUNC_CODE = 0xfe, GRAPHICS_EXT_FUNC_CODE = 0xf9, PLAINTEXT_EXT_FUNC_CODE = 1, APPLICATION_EXT_FUNC_CODE = 0xff };
#ifdef __cplusplus
extern "C" {
#endif
GifFileType *DGifOpen(void *, InputFunc, int *); int DGifSlurp(GifFileType *); int DGifCloseFile(GifFileType *, int *); int DGifSavedExtensionToGCB(GifFileType *, int, GraphicsControlBlock *);
#ifdef __cplusplus
}
#endif
