#import <AppKit/AppKit.h>
#include <stdio.h>

@interface DirectoryDocument : NSDocument
@end
@implementation DirectoryDocument
@end

int main(int argc, char **argv) {
    @autoreleasepool {
        if (argc > 2) {
            fprintf(stderr, "usage: folder-document-type [existing-directory]\n");
            return 2;
        }
        NSString *path = argc == 2 ? [NSString stringWithUTF8String:argv[1]] : @"/private/var/tmp";
        NSURL *url = [NSURL fileURLWithPath:path isDirectory:YES];
        NSString *resourceType = nil;
        NSError *error = nil;
        [url getResourceValue:&resourceType forKey:NSURLTypeIdentifierKey error:&error];
        printf("resource type %s, error %s/%ld\n", resourceType.UTF8String ?: "(nil)",
               error.domain.UTF8String ?: "-", (long)error.code);

        NSDocumentController *controller = [NSDocumentController sharedDocumentController];
        error = nil;
        NSString *documentType = [controller typeForContentsOfURL:url error:&error];
        printf("document type %s, error %s/%ld\n", documentType.UTF8String ?: "(nil)",
               error.domain.UTF8String ?: "-", (long)error.code);
        for (NSString *type in @[@"public.folder", @"public.directory"]) {
            printf("class for %s: %s\n", type.UTF8String,
                   NSStringFromClass([controller documentClassForType:type]).UTF8String ?: "(nil)");
        }
        return error != nil;
    }
}
