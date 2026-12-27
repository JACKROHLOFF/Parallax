// shim.h: lets AppKit sources of Darling be compiled under GNUstep on Linux, to run the panels where no Darling is. Forced in before every file. The classes that GNUstep has too get other names.
#import <AppKit/AppKit.h>
#include <math.h>
#include <stdlib.h>
#include <string.h>
#define NSColorPanel PKColorPanel
#define NSColorPicker PKColorPicker
#define NSFontPanel PKFontPanel
#define NSColorList PKColorList
#define NSSpellChecker PKSpellChecker
#define NSColorPanelColorDidChangeNotification PKColorPanelColorDidChangeNotification
#define NSColorListDidChangeNotification PKColorListDidChangeNotification
#define NSTextCheckingOrthographyKey PKTextCheckingOrthographyKey
#define APPKIT_EXPORT extern
#define NS_LEGACY_IVAR_PAD(name, size)
#define NS_WEAK_IVAR
#define DARLING_USTR(s) ((NSString *) [NSString stringWithUTF8String: s])
#define NSInvalidAbstractInvocation() ((void) 0)
#define NSUnimplementedMethod() ((void) 0)
typedef id NSObjectForTheSake;
#define NS_SDK_VERSION_MACOSX_26_0 26
extern BOOL PKLinked(unsigned version);
#define NSProgramLinkedOnOrAfterSDK(v) PKLinked((v) == 26 ? 26 : 14)
#define NSWindowStyleMask NSUInteger
#ifndef NSAlertFirstButtonReturn
#define NSAlertFirstButtonReturn 1000
#endif
enum { PKPreference = 2 };
@interface NSTableCellView : NSView { NSTextField *_field; }
- (void) setTextField: (NSTextField *) field;
@end
@interface NSFont (PKShim)
- (NSCharacterSet *) coveredCharacterSet;
@end
#define NSWindowToolbarStylePreference PKPreference
@interface NSWindow (PKShim)
- (void) setToolbarStyle: (NSInteger) style;
@end
@interface NSColorSpace (PKShim)
+ (NSColorSpace *) sRGBColorSpace;
@end
@interface NSView (PKShim)
- (void) showDefinitionForAttributedString: (NSAttributedString *) string atPoint: (NSPoint) point;
@end
@interface NSObject (PKShim)
- (void) setAccessibilityLabel: (NSString *) label;
- (NSString *) accessibilityLabel;
@end
enum { OBJC_ASSOCIATION_RETAIN_NONATOMIC = 1 };
id objc_getAssociatedObject(id object, const void *key);
void objc_setAssociatedObject(id object, const void *key, id value, int policy);
extern NSString *const NSGrammarCorrections, *const NSGrammarUserDescription;
#include "darling-headers.h"
// every run in its own home, with its own settings
#undef NSSearchPathForDirectoriesInDomains
#define NSSearchPathForDirectoriesInDomains(which, where, whole) [NSArray arrayWithObject: [[NSString stringWithUTF8String: getenv("HOME")] stringByAppendingPathComponent: @"Library"]]
#define standardUserDefaults PKOwnSettings
@interface NSUserDefaults (PKShim)
+ (NSUserDefaults *) PKOwnSettings;
@end
