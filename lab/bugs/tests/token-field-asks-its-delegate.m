// Does a token field ask its delegate how a token is called? No window is shown.
// clang -fobjc-arc -framework AppKit token-field-asks-its-delegate.m -o t && ./t
// Exit 0: asked while its value was set, read or drawn. 1: never.
#import <AppKit/AppKit.h>

@interface Names : NSObject <NSTokenFieldDelegate>
@property int asked;
@end
@implementation Names
- (NSString *)tokenField:(NSTokenField *)f displayStringForRepresentedObject:(id)o { self.asked++; return [NSString stringWithFormat:@"<%@>", o]; }
@end

int main(void) {
    @autoreleasepool {
        [NSApplication sharedApplication];
        Names *names = [Names new];
        NSTokenField *f = [[NSTokenField alloc] initWithFrame:NSMakeRect(0, 0, 300, 24)];
        f.delegate = names; f.objectValue = @[@1, @2];
        NSString *shown = f.stringValue;
        [f cacheDisplayInRect:f.bounds toBitmapImageRep:[f bitmapImageRepForCachingDisplayInRect:f.bounds]];
        printf("%s asked %d times, the field says %s\n", names.asked ? "ok" : "FAIL", names.asked, shown.UTF8String);
        return !names.asked;
    }
}
