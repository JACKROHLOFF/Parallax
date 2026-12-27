// clang -fobjc-arc -framework AppKit macos-key-view-loop.m: when does macOS link the fields of a window for Tab?
#import <AppKit/AppKit.h>
#import <objc/runtime.h>
static NSTextField *f[3];
static NSWindow *make(void){ NSWindow *w=[[NSWindow alloc] initWithContentRect:NSMakeRect(40,40,200,120) styleMask:NSWindowStyleMaskTitled backing:NSBackingStoreBuffered defer:NO]; w.releasedWhenClosed=NO; w.autorecalculatesKeyViewLoop=NO;
 for(int i=0;i<3;i++){ f[i]=[[NSTextField alloc] initWithFrame:NSMakeRect(10,80-30*i,100,22)]; [w.contentView addSubview:f[i]]; } return w; }
static void spin(void){ [[NSRunLoop currentRunLoop] runUntilDate:[NSDate dateWithTimeIntervalSinceNow:.3]]; }
static const char *n(NSView *v){ for(int i=0;i<3;i++) if(v==f[i]) return (const char*[]){"0","1","2"}[i]; return v?object_getClassName(v):"nil"; }
static void say(const char *s){ printf("  %-34s 0->%s 1->%s 2->%s\n",s,n(f[0].nextKeyView),n(f[1].nextKeyView),n(f[2].nextKeyView)); }
int main(void){ @autoreleasepool { [NSApplication sharedApplication]; NSWindow *w;
 puts("hidden, turned on, then shown"); w=make(); say("before"); w.autorecalculatesKeyViewLoop=YES; say("right after turning on"); spin(); say("a moment later, still hidden"); [w orderFront:nil]; say("right after showing"); spin(); say("a moment later"); [w orderOut:nil];
 puts("visible, then turned on"); w=make(); [w orderFront:nil]; spin(); say("shown, off"); w.autorecalculatesKeyViewLoop=YES; say("right after turning on"); spin(); say("a moment later"); [w orderOut:nil];
 puts("linked by hand 0->2->1->0, on, shown"); w=make(); f[0].nextKeyView=f[2]; f[2].nextKeyView=f[1]; f[1].nextKeyView=f[0]; w.autorecalculatesKeyViewLoop=YES; say("right after turning on"); [w orderFront:nil]; spin(); say("shown"); [w orderOut:nil];
 puts("only 0->2 by hand, on, shown"); w=make(); f[0].nextKeyView=f[2]; w.autorecalculatesKeyViewLoop=YES; [w orderFront:nil]; spin(); say("shown"); [w orderOut:nil];
 puts("off, shown"); w=make(); [w orderFront:nil]; spin(); say("shown"); [w orderOut:nil];
} return 0; }
