// Diagnostic injection for the lab's disposable repository fixtures. Build as a dylib.
#import <AppKit/AppKit.h>
#import <objc/runtime.h>
#include <stdio.h>

typedef NSString *(*TypeLookup)(id, SEL, NSURL *, NSError **);
typedef Class (*ClassLookup)(id, SEL, NSString *);
typedef NSDocument *(*DocumentMake)(id, SEL, NSURL *, NSString *, NSError **);

static TypeLookup previousTypeLookup;
static ClassLookup previousClassLookup;
static DocumentMake previousDocumentMake;

static BOOL tracked(NSURL *url) {
    return [[url path] containsString:@"/last-mile-repos/"];
}

static const char *word(NSString *value) {
    return [value UTF8String] ?: "(nil)";
}

static NSString *findType(id object, SEL selector, NSURL *url, NSError **error) {
    NSString *type = previousTypeLookup(object, selector, url, error);
    if (tracked(url))
        fprintf(stderr, "folder-trace type receiver=%s folder=%s type=%s\n",
                object_getClassName(object), word([url lastPathComponent]), word(type));
    return type;
}

static Class findClass(id object, SEL selector, NSString *type) {
    Class result = previousClassLookup(object, selector, type);
    if ([type isEqualToString:@"public.folder"] || [type isEqualToString:@"public.directory"])
        fprintf(stderr, "folder-trace class receiver=%s type=%s class=%s\n",
                object_getClassName(object), word(type), word(NSStringFromClass(result)));
    return result;
}

static NSDocument *makeDocument(id object, SEL selector, NSURL *url, NSString *type, NSError **error) {
    NSDocument *document = previousDocumentMake(object, selector, url, type, error);
    if (tracked(url)) {
        NSError *failure = document == nil && error != NULL ? *error : nil;
        fprintf(stderr, "folder-trace make receiver=%s folder=%s type=%s document=%s error=%s/%ld\n",
                object_getClassName(object), word([url lastPathComponent]), word(type),
                word(NSStringFromClass([document class])), word([failure domain]), (long)[failure code]);
    }
    return document;
}

__attribute__((constructor))
static void attach(void) {
    Class controller = [NSDocumentController class];
    Method type = class_getInstanceMethod(controller, @selector(typeForContentsOfURL:error:));
    Method documentClass = class_getInstanceMethod(controller, @selector(documentClassForType:));
    Method make = class_getInstanceMethod(controller, @selector(makeDocumentWithContentsOfURL:ofType:error:));
    if (!type || !documentClass || !make)
        return;
    previousTypeLookup = (TypeLookup)method_setImplementation(type, (IMP)findType);
    previousClassLookup = (ClassLookup)method_setImplementation(documentClass, (IMP)findClass);
    previousDocumentMake = (DocumentMake)method_setImplementation(make, (IMP)makeDocument);
    fprintf(stderr, "folder-trace attached to NSDocumentController\n");
}
