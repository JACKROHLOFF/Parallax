/* For native runs only: as much of AppKit as the share menu touches. The pasteboard, the save panel and the workspace keep what they were asked, for the test to look at. */
#ifndef SVC_NATIVE_APPKIT_H_
#define SVC_NATIVE_APPKIT_H_
#import <Foundation/Foundation.h>
#import <AppKit/AppKitExport.h>
#import <AppKit/AppKitIvarLayout.h>

typedef NSInteger NSModalResponse;
enum { NSModalResponseOK = 1, NSModalResponseCancel = 0 };
typedef NSString *NSImageName;
extern NSImageName const NSImageNameShareTemplate;
enum { NSBitmapImageFileTypePNG = 4 };
#ifndef NSLocalizedStringFromTableInBundle
#define NSLocalizedStringFromTableInBundle(key, table, bundle, comment) (key)
#endif

@interface NSImage : NSObject <NSCopying> { NSSize _size; }
+ (NSImage *) imageNamed: (NSString *) name;
+ (instancetype) imageWithSystemSymbolName: (NSString *) name accessibilityDescription: (NSString *) description;
- (instancetype) initWithSize: (NSSize) size;
@property NSSize size;
- (NSData *) TIFFRepresentation;
@end
@interface NSBitmapImageRep : NSObject
+ (instancetype) imageRepWithData: (NSData *) data;
- (NSData *) representationUsingType: (NSUInteger) type properties: (NSDictionary *) properties;
@end
@protocol NSPasteboardWriting
@end
@interface NSPasteboard : NSObject { NSArray *_objects; }
+ (NSPasteboard *) generalPasteboard;
+ (NSPasteboard *) pasteboardWithUniqueName;
- (NSInteger) clearContents;
- (BOOL) writeObjects: (NSArray *) objects;
- (NSArray *) readObjectsForClasses: (NSArray *) classes options: (NSDictionary *) options;
- (void) releaseGlobally;
@end
@interface NSSavePanel : NSObject { NSString *_name; }
+ (instancetype) savePanel;
+ (void) answer: (NSURL *) url; /* nil: Cancel */
@property (copy) NSString *nameFieldStringValue;
- (NSModalResponse) runModal;
- (NSURL *) URL;
@end
@interface NSOpenPanel : NSSavePanel
+ (instancetype) openPanel;
- (void) setCanChooseFiles: (BOOL) flag;
- (void) setCanChooseDirectories: (BOOL) flag;
- (void) setPrompt: (NSString *) prompt;
@end
@interface NSWorkspace : NSObject
+ (NSWorkspace *) sharedWorkspace;
- (BOOL) openURL: (NSURL *) url;
+ (NSURL *) opened;
@end
@class NSWindow, NSMenu;
@interface NSView : NSObject
- (NSWindow *) window;
- (BOOL) isFlipped;
@end
@protocol NSMenuDelegate
@end
@interface NSMenuItem : NSObject { NSString *_title; id _target, _represented; NSImage *_image; NSMenu *_submenu; BOOL _enabled; }
- (instancetype) initWithTitle: (NSString *) title action: (SEL) action keyEquivalent: (NSString *) key;
@property (copy) NSString *title;
@property (assign) id target;
@property (retain) id representedObject;
@property (retain) NSImage *image;
@property (retain) NSMenu *submenu;
@property BOOL enabled;
@end
@interface NSMenu : NSObject { NSMutableArray *_items; }
- (instancetype) initWithTitle: (NSString *) title;
- (NSMenuItem *) addItemWithTitle: (NSString *) title action: (SEL) action keyEquivalent: (NSString *) key;
- (void) removeAllItems;
- (NSInteger) numberOfItems;
- (NSMenuItem *) itemAtIndex: (NSInteger) index;
- (void) setDelegate: (id) delegate;
- (NSSize) size;
- (BOOL) popUpMenuPositioningItem: (NSMenuItem *) item atLocation: (NSPoint) location inView: (NSView *) view;
- (void) cancelTracking;
@end
#endif
