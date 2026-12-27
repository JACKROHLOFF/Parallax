#import <AppKit/AppKit.h>
NSImageName const NSImageNameShareTemplate = @"NSShareTemplate";
@implementation NSImage
@synthesize size = _size;
+ (NSImage *) imageNamed: (NSString *) name { return [[[self alloc] initWithSize: NSMakeSize(16, 16)] autorelease]; }
+ (instancetype) imageWithSystemSymbolName: (NSString *) name accessibilityDescription: (NSString *) description { return [self imageNamed: name]; }
- (instancetype) initWithSize: (NSSize) size { if ((self = [super init])) _size = size; return self; }
- (id) copyWithZone: (NSZone *) zone { return [[NSImage alloc] initWithSize: _size]; }
- (NSData *) TIFFRepresentation { return [@"picture" dataUsingEncoding: NSUTF8StringEncoding]; }
@end
@implementation NSBitmapImageRep
+ (instancetype) imageRepWithData: (NSData *) data { return [[[self alloc] init] autorelease]; }
- (NSData *) representationUsingType: (NSUInteger) type properties: (NSDictionary *) properties { return [@"PNG picture" dataUsingEncoding: NSUTF8StringEncoding]; }
@end
@implementation NSPasteboard
+ (NSPasteboard *) generalPasteboard { static NSPasteboard *board; if (board == nil) board = [[self alloc] init]; return board; }
+ (NSPasteboard *) pasteboardWithUniqueName { return [[[self alloc] init] autorelease]; }
- (NSInteger) clearContents { [_objects release]; _objects = nil; return 1; }
- (BOOL) writeObjects: (NSArray *) objects { _objects = [objects copy]; return YES; }
- (NSArray *) readObjectsForClasses: (NSArray *) classes options: (NSDictionary *) options { return _objects; }
- (void) releaseGlobally {}
@end
static NSURL *panelAnswer, *lastOpened;
@implementation NSSavePanel
@synthesize nameFieldStringValue = _name;
+ (instancetype) savePanel { return [[[self alloc] init] autorelease]; }
+ (void) answer: (NSURL *) url { [panelAnswer release]; panelAnswer = [url retain]; }
- (NSModalResponse) runModal { return panelAnswer != nil ? NSModalResponseOK : NSModalResponseCancel; }
- (NSURL *) URL { return panelAnswer; }
@end
@implementation NSOpenPanel
+ (instancetype) openPanel { return [[[self alloc] init] autorelease]; }
- (void) setCanChooseFiles: (BOOL) flag {}
- (void) setCanChooseDirectories: (BOOL) flag {}
- (void) setPrompt: (NSString *) prompt {}
@end
@implementation NSWorkspace
+ (NSWorkspace *) sharedWorkspace { static NSWorkspace *one; if (one == nil) one = [[self alloc] init]; return one; }
- (BOOL) openURL: (NSURL *) url { [lastOpened release]; lastOpened = [url retain]; return YES; }
+ (NSURL *) opened { return lastOpened; }
@end
@implementation NSView
- (NSWindow *) window { return nil; }
- (BOOL) isFlipped { return NO; }
@end
@implementation NSMenuItem
@synthesize title = _title, target = _target, representedObject = _represented, image = _image, submenu = _submenu, enabled = _enabled;
- (instancetype) initWithTitle: (NSString *) title action: (SEL) action keyEquivalent: (NSString *) key { if ((self = [super init])) [self setTitle: title]; return self; }
@end
@implementation NSMenu
- (instancetype) initWithTitle: (NSString *) title { if ((self = [super init])) _items = [NSMutableArray new]; return self; }
- (NSMenuItem *) addItemWithTitle: (NSString *) title action: (SEL) action keyEquivalent: (NSString *) key { NSMenuItem *item = [[[NSMenuItem alloc] initWithTitle: title action: action keyEquivalent: key] autorelease]; [_items addObject: item]; return item; }
- (void) removeAllItems { [_items removeAllObjects]; }
- (NSInteger) numberOfItems { return [_items count]; }
- (NSMenuItem *) itemAtIndex: (NSInteger) index { return [_items objectAtIndex: index]; }
- (void) setDelegate: (id) delegate {}
- (NSSize) size { return NSMakeSize(100, 22 * [_items count]); }
- (BOOL) popUpMenuPositioningItem: (NSMenuItem *) item atLocation: (NSPoint) location inView: (NSView *) view { return NO; }
- (void) cancelTracking {}
@end
