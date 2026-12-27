// Which name does a document without a file get? Windowless: ./untitled-names
#import <AppKit/AppKit.h>
@interface Doc : NSDocument @end
@implementation Doc
- (NSData *) dataOfType: (NSString *) t error: (NSError **) e { return [NSData data]; }
- (BOOL) readFromData: (NSData *) d ofType: (NSString *) t error: (NSError **) e { return YES; }
@end
@interface Control : NSDocumentController @end
@implementation Control
- (Class) documentClassForType: (NSString *) t { return [Doc class]; }
- (NSString *) defaultType { return @"public.data"; }
@end
#define say(what, ...) printf("%s: %s\n", what, [[__VA_ARGS__ description] UTF8String])
static NSDocument *made(Control *c) { NSDocument *d = [c makeUntitledDocumentOfType: @"public.data" error: NULL]; [c addDocument: d]; return d; }
int main(void) { @autoreleasepool { setvbuf(stdout, NULL, _IOLBF, 0); Control *c = [[Control alloc] init]; [NSApplication sharedApplication];
    NSDocument *a = made(c), *b = made(c), *d = made(c);
    say("third asked first", [d displayName]); say("first", [a displayName]); say("second", [b displayName]);
    [a close]; NSDocument *e = made(c); say("one more, after the first was closed", [e displayName]);
    [d close]; NSDocument *f = made(c); say("one more, after the third was closed", [f displayName]);
    [b close]; [e close]; [f close]; NSDocument *g = made(c); say("after all were closed", [g displayName]);
    NSDocument *h = [[Doc alloc] init]; say("made without the controller", [h displayName]); NSDocument *i = [[Doc alloc] initWithType: @"public.data" error: NULL]; say("another", [i displayName]); [c addDocument: h]; say("the first of them, added", [h displayName]);
    NSDocument *k = made(c), *l = made(c); say("then two of the controller", [k displayName]); say("and", [l displayName]);
    [k setFileURL: [NSURL fileURLWithPath: @"/tmp/some file.txt"]]; say("with a file", [k displayName]); NSDocument *m = made(c); say("one more", [m displayName]); [k setFileURL: nil]; say("without its file again", [k displayName]);
    [m setDisplayName: @"Own"]; say("own name", [m displayName]); NSDocument *n = made(c); say("one more", [n displayName]); [m setDisplayName: nil]; say("own name taken away", [m displayName]);
    say("the last component before the first save", [n valueForKey: @"displayName"]); NSDocument *o = [c openUntitledDocumentAndDisplay: NO error: NULL]; say("opened by the controller", [o displayName]);
    NSDocument *p = made(c); NSDocument *q = made(c); say("later one asked first", [q displayName]); say("earlier one then", [p displayName]);
} }
