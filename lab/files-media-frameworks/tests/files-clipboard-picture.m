// files-clipboard-picture.m: a picture on a pasteboard can be had as TIFF and as PNG, whichever of the two was put there. It uses a pasteboard of its own, so the person's stays as it is. Not certain, macOS has to say: whether a pasteboard of one's own converts as the general one does.
//   clang -o t files-clipboard-picture.m -framework Cocoa && ./t
#include "check.h"
#import <Cocoa/Cocoa.h>
int main(void) {
  @autoreleasepool {
    NSBitmapImageRep *r = [[NSBitmapImageRep alloc] initWithBitmapDataPlanes: NULL pixelsWide: 8 pixelsHigh: 8 bitsPerSample: 8 samplesPerPixel: 4 hasAlpha: YES isPlanar: NO colorSpaceName: NSDeviceRGBColorSpace bytesPerRow: 32 bitsPerPixel: 32]; memset([r bitmapData], 255, 256);
    NSString *names[2] = {@"public.png", @"public.tiff"}; NSData *data[2] = {[r representationUsingType: NSPNGFileType properties: @{}], [r TIFFRepresentation]};
    for (int i = 0; i < 2; i++) {
      NSPasteboard *p = [NSPasteboard pasteboardWithUniqueName]; [p clearContents]; [p setData: data[i] forType: names[i]]; NSString *other = names[1 - i]; char name[80];
      snprintf(name, sizeof name, "%s put there is offered as %s", [names[i] UTF8String], [other UTF8String]); expect([[p types] containsObject: other], name, "only %s", [[[p types] componentsJoinedByString: @" "] UTF8String]);
      NSImage *image = [[NSImage alloc] initWithData: [p dataForType: other]]; snprintf(name, sizeof name, "and read as %s", [other UTF8String]); expect([image size].width == 8, name, "no picture"); [p releaseGlobally];
    }
    NSPasteboard *p = [NSPasteboard pasteboardWithUniqueName]; [p clearContents]; NSImage *image = [[NSImage alloc] initWithSize: NSMakeSize(8, 8)]; [image addRepresentation: r]; expect([p writeObjects: @[image]], "a picture object is put there", "NO");
    printf("note a picture object gives %s\n", [[[p types] componentsJoinedByString: @" "] UTF8String]); [p releaseGlobally];
  }
  return finish();
}
