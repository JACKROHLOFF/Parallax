// The few names of libtiff's public interface that Onyx2D uses, written down from its manual pages, so that the library that is on every Ubuntu can be used without its development package.
#pragma once
#include <stdarg.h>
#include <stdint.h>
typedef struct tiff TIFF; typedef int64_t tmsize_t; typedef tmsize_t tsize_t; typedef uint64_t toff_t; typedef void *tdata_t, *thandle_t; typedef uint32_t uint32; typedef uint16_t uint16; typedef uint64_t uint64; typedef uint16_t tdir_t;
typedef void (*TIFFErrorHandler)(const char *, const char *, va_list); typedef tmsize_t (*TIFFReadWriteProc)(thandle_t, void *, tmsize_t); typedef toff_t (*TIFFSeekProc)(thandle_t, toff_t, int); typedef int (*TIFFCloseProc)(thandle_t); typedef toff_t (*TIFFSizeProc)(thandle_t); typedef int (*TIFFMapFileProc)(thandle_t, void **, toff_t *); typedef void (*TIFFUnmapFileProc)(thandle_t, void *, toff_t);
#ifdef __cplusplus
extern "C" {
#endif
TIFF *TIFFClientOpen(const char *, const char *, thandle_t, TIFFReadWriteProc, TIFFReadWriteProc, TIFFSeekProc, TIFFCloseProc, TIFFSizeProc, TIFFMapFileProc, TIFFUnmapFileProc);
void TIFFClose(TIFF *); int TIFFSetDirectory(TIFF *, tdir_t); int TIFFReadDirectory(TIFF *); tdir_t TIFFNumberOfDirectories(TIFF *); int TIFFGetField(TIFF *, uint32_t, ...); int TIFFGetFieldDefaulted(TIFF *, uint32_t, ...);
int TIFFReadRGBAImageOriented(TIFF *, uint32_t, uint32_t, uint32_t *, int, int); int TIFFReadRGBAImage(TIFF *, uint32_t, uint32_t, uint32_t *, int); TIFFErrorHandler TIFFSetErrorHandler(TIFFErrorHandler); TIFFErrorHandler TIFFSetWarningHandler(TIFFErrorHandler);
#ifdef __cplusplus
}
#endif
#define TIFFGetR(c) ((c) & 0xff)
#define TIFFGetG(c) (((c) >> 8) & 0xff)
#define TIFFGetB(c) (((c) >> 16) & 0xff)
#define TIFFGetA(c) (((c) >> 24) & 0xff)
enum { TIFFTAG_IMAGEWIDTH = 256, TIFFTAG_IMAGELENGTH, TIFFTAG_BITSPERSAMPLE, TIFFTAG_COMPRESSION, TIFFTAG_PHOTOMETRIC = 262, TIFFTAG_ORIENTATION = 274, TIFFTAG_SAMPLESPERPIXEL = 277, TIFFTAG_XRESOLUTION = 282, TIFFTAG_YRESOLUTION = 283, TIFFTAG_RESOLUTIONUNIT = 296, TIFFTAG_EXTRASAMPLES = 338, TIFFTAG_ICCPROFILE = 34675 };
enum { ORIENTATION_TOPLEFT = 1, ORIENTATION_TOPRIGHT, ORIENTATION_BOTRIGHT, ORIENTATION_BOTLEFT, ORIENTATION_LEFTTOP, ORIENTATION_RIGHTTOP, ORIENTATION_RIGHTBOT, ORIENTATION_LEFTBOT }; enum { RESUNIT_NONE = 1, RESUNIT_INCH, RESUNIT_CENTIMETER }; enum { EXTRASAMPLE_UNSPECIFIED, EXTRASAMPLE_ASSOCALPHA, EXTRASAMPLE_UNASSALPHA };
