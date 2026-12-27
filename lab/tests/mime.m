// mime: the table that turns file names into web types and back
#import <Foundation/NSString.h>
#import <Foundation/NSArray.h>
#import <Foundation/NSAutoreleasePool.h>
#import <Foundation/NSObjCRuntime.h>
#include <stdio.h>
@interface NSURLFileTypeMappings : NSObject
+ (instancetype) sharedMappings; - (NSString *) MIMETypeForExtension: (NSString *) e; - (NSString *) preferredExtensionForMIMEType: (NSString *) t; - (NSArray *) extensionsForMIMEType: (NSString *) t;
@end
int main(void) { @autoreleasepool { id m = [NSClassFromString(@"NSURLFileTypeMappings") sharedMappings];
  for (NSString *e in @[@"html", @"PNG", @"jpg", @"pdf", @"mp4", @"mp3", @"txt", @"zip", @"dmg", @"svg", @"webp", @"js", @"css", @"nosuch", @""]) printf("%s=%s ", [e UTF8String], [([m MIMETypeForExtension: e] ?: @"-") UTF8String]);
  printf("\n"); for (NSString *t in @[@"text/html", @"image/jpeg", @"application/pdf", @"video/mp4", @"application/zip", @"x/y"]) printf("%s=%s (%s) ", [t UTF8String], [([m preferredExtensionForMIMEType: t] ?: @"-") UTF8String], [([[m extensionsForMIMEType: t] componentsJoinedByString: @","] ?: @"-") UTF8String]); printf("\n"); } return 0; }
