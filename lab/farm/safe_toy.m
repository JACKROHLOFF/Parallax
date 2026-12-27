// safe_toy.m: a small app with a remembered tick and choice, a box that can be undone and a button that does neither. FAULT=nosave|wrong|noundo, BADUNDO=1: faults for farm/safe.py to find. safe_toy.sh runs it.
#import <Cocoa/Cocoa.h>
#import <objc/runtime.h>
static id nothing(id s,SEL c,...){return nil;} static IMP was; static void other(id s,SEL c,id v,id k){((void(*)(id,SEL,id,id))was)(s,c,[k hasPrefix:@"witness"]?v:[v isKindOfClass:[NSNumber class]]?@(![v boolValue]):@"wrong",k);}
@interface D:NSObject<NSApplicationDelegate>{@public NSUndoManager*u;NSButton*plain;}@end @implementation D
-(void)store:(NSPopUpButton*)p{[[NSUserDefaults standardUserDefaults]setObject:[p titleOfSelectedItem] forKey:@"colour"];}
-(void)setOn:(NSNumber*)n{NSUndoManager*u_=[[plain window]undoManager];if(!getenv("BADUNDO"))[u_ registerUndoWithTarget:self selector:@selector(setOn:) object:@([plain tag])];else [u_ registerUndoWithTarget:self selector:@selector(description) object:nil];[u_ setActionName:@"Change Box"];[plain setTag:[n intValue]];[plain setState:[n intValue]];}
-(void)box:(NSButton*)b{[self setOn:@([b state])];}
-(void)look:(id)s{[(NSButton*)s setTitle:@"Looked"];}
@end
int main(){@autoreleasepool{[NSApplication sharedApplication];[NSApp setActivationPolicy:0];D*d=[D new];[NSApp setDelegate:d];NSUserDefaults*f=[NSUserDefaults standardUserDefaults];for(NSString*k in @[@"tick",@"colour"])[f removeObjectForKey:k];[f synchronize];
NSWindow*w=[[NSWindow alloc]initWithContentRect:NSMakeRect(100,200,400,300)styleMask:15 backing:2 defer:NO];[w setTitle:@"Toy"];NSView*v=[w contentView];
NSButton*t=[[NSButton alloc]initWithFrame:NSMakeRect(20,250,200,24)];[t setButtonType:NSSwitchButton];[t setTitle:@"Remember me"];[t bind:@"value" toObject:[NSUserDefaultsController sharedUserDefaultsController] withKeyPath:@"values.tick" options:nil];[v addSubview:t];
NSPopUpButton*p=[[NSPopUpButton alloc]initWithFrame:NSMakeRect(20,210,200,26)pullsDown:NO];[p addItemsWithTitles:@[@"Red",@"Green"]];[p setTarget:d];[p setAction:@selector(store:)];[v addSubview:p];
NSButton*b=d->plain=[[NSButton alloc]initWithFrame:NSMakeRect(20,170,200,24)];[b setButtonType:NSSwitchButton];[b setTitle:@"Undo me"];[b setTarget:d];[b setAction:@selector(box:)];[v addSubview:b];
NSButton*l=[[NSButton alloc]initWithFrame:NSMakeRect(20,130,200,30)];[l setTitle:@"Look"];[l setTarget:d];[l setAction:@selector(look:)];[v addSubview:l];
const char*F=getenv("FAULT")?:"";if(!strcmp(F,"nosave"))class_replaceMethod([NSUserDefaults class],@selector(setObject:forKey:),(IMP)nothing,"v@:@@");
if(!strcmp(F,"wrong")){Method m=class_getInstanceMethod([NSUserDefaults class],@selector(setObject:forKey:));was=method_getImplementation(m);method_setImplementation(m,(IMP)other);}
if(!strcmp(F,"noundo"))class_replaceMethod([NSUndoManager class],@selector(registerUndoWithTarget:selector:object:),(IMP)nothing,"v@:@:@");
[w makeKeyAndOrderFront:nil];[NSApp activateIgnoringOtherApps:YES];[NSApp run];}return 0;}
