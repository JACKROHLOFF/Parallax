// The declarations that explore.m and the example need, written down from the public documentation, and no more than those.
// With them both build with a stock clang and lld on any Linux, without Apple's SDK. All names are looked up when the program runs.
#pragma once

typedef unsigned long size_t;
typedef long ssize_t;
#if defined(__x86_64__)
typedef signed char BOOL;
#else
typedef _Bool BOOL;
#endif
typedef long NSInteger;
typedef unsigned long NSUInteger;
typedef double CGFloat;
typedef struct { CGFloat x, y; } NSPoint;
typedef struct { CGFloat width, height; } NSSize;
typedef struct { NSPoint origin; NSSize size; } NSRect;
typedef struct { unsigned long state; id *items; unsigned long *mutations; unsigned long extra[5]; } NSFastEnumerationState;
#define YES ((BOOL)1)
#define NO ((BOOL)0)
#define nil ((id)0)
#define NULL ((void *)0)

// ---- C ----
typedef struct objc_method *Method;
typedef id (*IMP)(id, SEL, ...);
Class objc_getClass(const char *);
SEL sel_registerName(const char *);
Method class_getInstanceMethod(Class, SEL);
Method class_getClassMethod(Class, SEL);
BOOL class_addMethod(Class, SEL, IMP, const char *);
IMP method_getImplementation(Method);
IMP method_setImplementation(Method, IMP);
const char *method_getTypeEncoding(Method);
const char *object_getClassName(id);
const char *class_getName(Class);
void *objc_autoreleasePoolPush(void);
void objc_autoreleasePoolPop(void *);

typedef struct { const char *file; void *base; const char *symbol; void *at; } Dl_info;
int dladdr(const void *, Dl_info *);
void *dlsym(void *, const char *);
#define RTLD_DEFAULT ((void *)-2)

typedef struct _opaque_pthread_t *pthread_t;
int pthread_create(pthread_t *, const void *, void *(*)(void *), void *);
struct sigaction { void (*handler)(int, void *, void *); unsigned int mask; int flags; };
int sigaction(int, const struct sigaction *, struct sigaction *);
int raise(int);

char *getenv(const char *);
int unsetenv(const char *);
long strtol(const char *, char **, int);
int open(const char *, int, ...);
ssize_t write(int, const void *, size_t);
int usleep(unsigned int);
size_t strlen(const char *);
char *strrchr(const char *, int);
int strcmp(const char *, const char *);
int snprintf(char *, size_t, const char *, ...);

typedef const struct __CFRunLoop *CFRunLoopRef;
CFRunLoopRef CFRunLoopGetMain(void);
void CFRunLoopPerformBlock(CFRunLoopRef, const void *, void (^)(void));
void CFRunLoopWakeUp(CFRunLoopRef);
double CFAbsoluteTimeGetCurrent(void);

// ---- Foundation ----
@class NSArray, NSDictionary, NSString, NSURL, NSWindow, NSMenu, NSView, NSCell;
@interface NSObject {
    Class isa; // has to be said: clang counts the variables of subclasses from here
}
+ (id)alloc;
+ (id)new;
+ (Class)class;
- (Class)class;
- (id)init;
- (id)retain;
- (void)release;
- (id)autorelease;
- (id)copy;
- (BOOL)isKindOfClass:(Class)c;
- (BOOL)respondsToSelector:(SEL)s;
- (BOOL)isEqual:(id)other;
- (NSString *)description;
- (id)performSelector:(SEL)s;
- (id)performSelector:(SEL)s withObject:(id)o;
@end
@interface NSString : NSObject
+ (NSString *)stringWithUTF8String:(const char *)s;
+ (NSString *)stringWithFormat:(NSString *)f, ...;
+ (NSString *)stringWithContentsOfFile:(NSString *)path encoding:(NSUInteger)e error:(id *)error;
- (const char *)UTF8String;
- (NSUInteger)length;
- (NSString *)substringToIndex:(NSUInteger)i;
- (NSString *)stringByAppendingString:(NSString *)s;
- (NSArray *)componentsSeparatedByString:(NSString *)s;
- (NSString *)lowercaseString;
- (BOOL)hasPrefix:(NSString *)s;
@end
@interface NSArray : NSObject
+ (id)array;
+ (id)arrayWithObjects:(const id *)objects count:(NSUInteger)n;
- (NSUInteger)count;
- (id)objectAtIndex:(NSUInteger)i;
- (id)lastObject;
- (BOOL)containsObject:(id)o;
- (NSUInteger)indexOfObjectIdenticalTo:(id)o;
- (NSArray *)arrayByAddingObject:(id)o;
- (NSString *)componentsJoinedByString:(NSString *)s;
- (NSUInteger)countByEnumeratingWithState:(NSFastEnumerationState *)state objects:(id *)objects count:(NSUInteger)n;
@end
@interface NSMutableArray : NSArray
- (void)addObject:(id)o;
- (void)removeObjectAtIndex:(NSUInteger)i;
- (void)removeAllObjects;
@end
@interface NSIndexSet : NSObject
+ (NSIndexSet *)indexSetWithIndex:(NSUInteger)i;
@end
@interface NSException : NSObject
- (NSString *)name;
- (NSString *)reason;
@end
#define NSNotFound ((NSUInteger)0x7fffffffffffffffL)

// ---- AppKit ----
@interface NSMenuItem : NSObject
- (id)initWithTitle:(NSString *)t action:(SEL)a keyEquivalent:(NSString *)k;
- (NSString *)title;
- (SEL)action;
- (void)setTarget:(id)t;
- (NSMenu *)submenu;
- (void)setSubmenu:(NSMenu *)m;
- (NSInteger)state;
- (void)setState:(NSInteger)s;
- (BOOL)isSeparatorItem;
- (BOOL)isEnabled;
- (BOOL)isHidden;
@end
@interface NSMenu : NSObject
- (id)initWithTitle:(NSString *)t;
- (NSString *)title;
- (void)update;
- (NSArray *)itemArray;
- (void)addItem:(NSMenuItem *)i;
- (void)performActionForItemAtIndex:(NSInteger)i;
- (void)cancelTracking;
@end
@interface NSResponder : NSObject
@end
@interface NSView : NSResponder
- (id)initWithFrame:(NSRect)r;
- (NSArray *)subviews;
- (void)addSubview:(NSView *)v;
- (BOOL)isHiddenOrHasHiddenAncestor;
- (NSString *)toolTip;
@end
@interface NSControl : NSView
- (BOOL)isEnabled;
- (SEL)action;
- (void)setAction:(SEL)a;
- (id)target;
- (void)setTarget:(id)t;
- (BOOL)sendAction:(SEL)a to:(id)t;
- (NSString *)stringValue;
- (void)setStringValue:(NSString *)s;
- (double)doubleValue;
- (void)setDoubleValue:(double)d;
- (void)performClick:(id)sender;
- (NSInteger)integerValue;
@end
@interface NSButtonCell : NSObject
- (NSInteger)showsStateBy;
@end
@interface NSButton : NSControl
- (id)cell;
- (NSString *)title;
- (void)setTitle:(NSString *)t;
- (NSInteger)state;
- (void)setButtonType:(NSUInteger)t;
- (void)setBezelStyle:(NSUInteger)s;
@end
@interface NSPopUpButton : NSButton
- (NSArray *)itemTitles;
- (NSString *)titleOfSelectedItem;
- (NSInteger)indexOfSelectedItem;
- (NSInteger)numberOfItems;
- (void)selectItemAtIndex:(NSInteger)i;
@end
@interface NSSlider : NSControl
- (double)minValue;
- (double)maxValue;
@end
@interface NSTextField : NSControl
- (BOOL)isEditable;
- (void)setEditable:(BOOL)b;
- (void)setBezeled:(BOOL)b;
- (void)setDrawsBackground:(BOOL)b;
@end
@interface NSTextView : NSView
- (NSString *)string;
@end
@interface NSSegmentedControl : NSControl
- (NSInteger)segmentCount;
- (NSInteger)selectedSegment;
- (void)setSelectedSegment:(NSInteger)i;
- (NSString *)labelForSegment:(NSInteger)i;
@end
@interface NSTabView : NSView
- (NSArray *)tabViewItems;
- (id)selectedTabViewItem;
- (void)selectTabViewItem:(id)i;
@end
@interface NSTabViewItem : NSObject
- (NSString *)label;
@end
@interface NSTableView : NSControl
- (NSInteger)numberOfRows;
- (NSInteger)selectedRow;
- (void)selectRowIndexes:(NSIndexSet *)rows byExtendingSelection:(BOOL)b;
@end
@interface NSToolbarItem : NSObject
- (NSString *)label;
- (SEL)action;
- (id)target;
- (BOOL)isEnabled;
@end
@interface NSToolbar : NSObject
- (NSArray *)visibleItems;
@end
@interface NSWindow : NSResponder
- (id)initWithContentRect:(NSRect)r styleMask:(NSUInteger)m backing:(NSUInteger)b defer:(BOOL)d;
- (NSString *)title;
- (void)setTitle:(NSString *)t;
- (BOOL)isVisible;
- (BOOL)isMiniaturized;
- (void)deminiaturize:(id)sender;
- (BOOL)isSheet;
- (NSWindow *)sheetParent;
- (void)endSheet:(NSWindow *)s;
- (NSWindow *)attachedSheet;
- (NSView *)contentView;
- (NSToolbar *)toolbar;
- (NSRect)frame;
- (void)orderOut:(id)sender;
- (void)makeKeyAndOrderFront:(id)sender;
- (void)setReleasedWhenClosed:(BOOL)b;
@end
@interface NSApplication : NSResponder
+ (NSApplication *)sharedApplication;
- (BOOL)isRunning;
- (void)run;
- (NSMenu *)mainMenu;
- (void)setMainMenu:(NSMenu *)m;
- (NSArray *)windows;
- (NSWindow *)modalWindow;
- (void)abortModal;
- (BOOL)sendAction:(SEL)a to:(id)t from:(id)sender;
- (BOOL)setActivationPolicy:(NSInteger)p;
- (void)activateIgnoringOtherApps:(BOOL)b;
- (void)reportException:(NSException *)e;
- (void)terminate:(id)sender;
@end
@interface NSAlert : NSObject
- (void)setMessageText:(NSString *)t;
- (void)setInformativeText:(NSString *)t;
- (NSButton *)addButtonWithTitle:(NSString *)t;
- (NSInteger)runModal;
@end
