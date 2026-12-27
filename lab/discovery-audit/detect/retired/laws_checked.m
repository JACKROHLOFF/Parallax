#import <Cocoa/Cocoa.h>
static const char *where="?";
#define T(s) (where=s,printf("== %s\n",s))
@interface H:NSObject<NSWindowDelegate,NSToolbarDelegate>@end @implementation H
-(void)windowDidBecomeKey:(id)n{printf("  didBecomeKey\n");} -(void)windowDidResignKey:(id)n{printf("  didResignKey\n");}
-(NSSize)windowWillResize:(id)w toSize:(NSSize)s{printf("  willResize\n");return s;}
-(NSArray*)toolbarDefaultItemIdentifiers:(id)t{printf("  default\n");return @[@"a",@"b"];} -(NSArray*)toolbarAllowedItemIdentifiers:(id)t{printf("  allowed\n");return @[@"a",@"b"];} -(NSArray*)toolbarSelectableItemIdentifiers:(id)t{printf("  selectable\n");return @[@"a",@"b"];}
-(NSToolbarItem*)toolbar:(id)t itemForItemIdentifier:(id)i willBeInsertedIntoToolbar:(BOOL)f{NSToolbarItem*x=[[[NSToolbarItem alloc]initWithItemIdentifier:i]autorelease];[x setLabel:i];return x;} @end
@interface Pn:NSPanel@end @implementation Pn -(NSRect)constrainFrameRect:(NSRect)r toScreen:(id)s{printf("  constrain\n");return [super constrainFrameRect:r toScreen:s];} -(void)invalidateRestorableState{printf("  invalidate\n");[super invalidateRestorableState];} @end
@interface V:NSView@end @implementation V -(void)setLayer:(CALayer*)l{printf("  setLayer %d\n",l!=nil);[super setLayer:l];} -(CALayer*)makeBackingLayer{printf("  makeBackingLayer\n");return [super makeBackingLayer];} -(void)removeTrackingRect:(NSInteger)t{printf("  removeTrackingRect\n");[super removeTrackingRect:t];} @end
static void rest(void){for(int i=0;i<10;i++)[NSApp nextEventMatchingMask:NSAnyEventMask untilDate:[NSDate dateWithTimeIntervalSinceNow:0.01] inMode:NSDefaultRunLoopMode dequeue:YES];}
static Pn*mk(id h){Pn*p=[[Pn alloc]initWithContentRect:NSMakeRect(5000,5000,300,200) styleMask:15 backing:2 defer:NO];[p setDelegate:h];return p;}
int main(){@autoreleasepool{[NSApplication sharedApplication];[NSApp setActivationPolicy:0];[NSApp finishLaunching];[NSApp activateIgnoringOtherApps:YES];rest();H*h=[H new];
T("panel init");Pn*a=mk(h),*b=mk(h);T("a makeKeyAndOrderFront");[a makeKeyAndOrderFront:nil];printf("  key %d frame %s\n",[a isKeyWindow],[NSStringFromRect([a frame]) UTF8String]);T("b makeKeyAndOrderFront");[b makeKeyAndOrderFront:nil];T("rest");rest();T("isZoomed");printf("  %d\n",[a isZoomed]);
T("controller showWindow");Pn*c=mk(h);NSWindowController*wc=[[NSWindowController alloc]initWithWindow:c];[wc showWindow:nil];T("controller close");[wc close];rest();printf("  key %d\n",[[NSApp keyWindow] isVisible]);
T("orderFrontRegardless");Pn*d=mk(h);[d orderFrontRegardless];printf("  frame %s\n",[NSStringFromRect([d frame]) UTF8String]);
T("setWantsLayer");V*v=[[V alloc]initWithFrame:NSMakeRect(0,0,50,50)];[[a contentView]addSubview:v];[v setWantsLayer:YES];printf("  layer %d\n",[v layer]!=nil);T("tooltips");[v addToolTipRect:NSMakeRect(0,0,9,9) owner:h userData:0];[v removeAllToolTips];
T("toolbar");NSToolbar*t=[[NSToolbar alloc]initWithIdentifier:@"q"];[t setDelegate:h];[a setToolbar:t];T("select");[t setSelectedItemIdentifier:@"b"];printf("  sel %s\n",[[t selectedItemIdentifier]UTF8String]?:"nil");T("remove");[t removeItemAtIndex:0];
}return 0;}
