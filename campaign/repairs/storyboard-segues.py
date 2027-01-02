p='src/external/cocotron/AppKit/NSStoryboardSegueTemplate-Private.h'; s=open(p).read()
a="// Performs the templates that fire when the source view controller's view has loaded.\n"; assert s.count(a)==1
s=s.replace(a,"""// A segue that a menu item, a control or a toolbar item starts: the nib makes the template the target and -perform: the
// action. The controller outlet is the source, which for a menu item of the main menu is the menu itself.
@interface NSStoryboardActionSegueTemplate : NSStoryboardSegueTemplate {
    NSString *_identifier;
    NSMutableArray *_shownControllers; // kept until their windows close
}
- (void) setController: (id) controller;
- (void) perform: (id) sender;
// What the kind of segue does with the destination.
- (void) _presentController: (id) destination fromSource: (id) source sender: (id) sender;
@end

@interface NSStoryboardShowSegueTemplate : NSStoryboardActionSegueTemplate {
    NSString *_uniqueIdentifier;
}
@end

@interface NSStoryboardModalSegueTemplate : NSStoryboardActionSegueTemplate
@end

@interface NSStoryboardSheetSegueTemplate : NSStoryboardActionSegueTemplate
@end

@interface NSStoryboardPopoverSegueTemplate : NSStoryboardActionSegueTemplate {
    NSView *_anchorView;
    NSInteger _preferredEdge;
    NSInteger _popoverBehavior;
}
- (void) setAnchorView: (NSView *) view;
@end

"""+a); open(p,'w').write(s)
p='src/external/cocotron/AppKit/NSStoryboardSegueTemplate.m'; s=open(p).read()
s=s.replace("#import <AppKit/NSStoryboard.h>\n","#import <AppKit/NSApplication.h>\n#import <AppKit/NSMenu.h>\n#import <AppKit/NSPopover.h>\n#import <AppKit/NSStoryboard.h>\n",1).replace("#import <AppKit/NSViewController.h>\n","#import <AppKit/NSToolbarItem.h>\n#import <AppKit/NSViewController.h>\n#import <AppKit/NSWindow.h>\n#import <AppKit/NSWindowController.h>\n#import <objc/runtime.h>\n",1)
a="void NSStoryboardPerformViewDidLoadSegues("; assert s.count(a)==1
s=s.replace(a,'''// Hands its perform back to the template, which knows the kind of segue.
@interface NSStoryboardActionSegue : NSStoryboardSegue {
    NSStoryboardActionSegueTemplate *_template;
    id _sender;
}
- (void) setTemplate: (NSStoryboardActionSegueTemplate *) template sender: (id) sender;
@end

@implementation NSStoryboardActionSegue

- (void) setTemplate: (NSStoryboardActionSegueTemplate *) template sender: (id) sender {
    _template = [template retain];
    _sender = [sender retain];
}

- (void) dealloc {
    [_template release];
    [_sender release];
    [super dealloc];
}

- (void) perform {
    [_template _presentController: [self destinationController] fromSource: [self sourceController] sender: _sender];
}

@end

@implementation NSStoryboardActionSegueTemplate

- initWithCoder: (NSCoder *) coder {
    if ((self = [super initWithCoder: coder]) != nil) {
        _identifier = [[coder decodeObjectForKey: @"NSIdentifier"] copy];
        _shownControllers = [[NSMutableArray alloc] init];
    }
    return self;
}

- (void) dealloc {
    [[NSNotificationCenter defaultCenter] removeObserver: self];
    [_identifier release];
    [_shownControllers release];
    [super dealloc];
}

// A view controller keeps its templates, a menu has no place for them, and nothing retains the target of a menu item:
// the menu keeps the template that its items point to.
- (void) setController: (id) controller {
    _controller = controller;
    if ([controller isKindOfClass: [NSMenu class]])
        objc_setAssociatedObject(controller, self, self, OBJC_ASSOCIATION_RETAIN_NONATOMIC);
}

- (void) perform: (id) sender {
    id source = _controller;
    if (source == nil)
        return; // the scene that the segue belonged to is gone
    if ([source respondsToSelector: @selector(shouldPerformSegueWithIdentifier:sender:)] &&
        ![source shouldPerformSegueWithIdentifier: _identifier sender: sender])
        return;
    [self _performFromSource: source sender: sender];
}

- (void) _performFromSource: (id) source sender: (id) sender {
    id destination = [self _instantiateDestinationForSource: source];
    NSStoryboardActionSegue *segue = [[[NSStoryboardActionSegue alloc] initWithIdentifier: _identifier
                                                                                   source: source
                                                                              destination: destination] autorelease];
    [segue setTemplate: self sender: sender];
    if ([source respondsToSelector: @selector(prepareForSegue:sender:)])
        [source prepareForSegue: segue sender: sender];
    [segue perform];
}

- (void) _performFromSource: (id) source {
    [self _performFromSource: source sender: source];
}

- (void) _presentController: (id) destination fromSource: (id) source sender: (id) sender {
    [NSException raise: NSInternalInconsistencyException format: @"%@ cannot be performed", [self class]];
}

// A window controller for the destination, kept until its window closes.
- (NSWindowController *) _shownWindowControllerForController: (id) destination {
    NSWindowController *controller = destination;
    if (![destination isKindOfClass: [NSWindowController class]])
        controller = [[[NSWindowController alloc] initWithWindow:
                [NSWindow windowWithContentViewController: destination]] autorelease];
    NSWindow *window = [controller window];
    if (window != nil && [_shownControllers indexOfObjectIdenticalTo: controller] == NSNotFound) {
        [_shownControllers addObject: controller];
        [[NSNotificationCenter defaultCenter] addObserver: self
                                                 selector: @selector(_shownWindowWillClose:)
                                                     name: NSWindowWillCloseNotification
                                                   object: window];
    }
    return controller;
}

- (void) _shownWindowWillClose: (NSNotification *) notification {
    NSWindow *window = [notification object];
    [[NSNotificationCenter defaultCenter] removeObserver: self name: NSWindowWillCloseNotification object: window];
    for (NSWindowController *controller in [NSArray arrayWithArray: _shownControllers]) {
        if ([controller window] != window)
            continue;
        // the window is still closing
        [[controller retain] autorelease];
        [_shownControllers removeObjectIdenticalTo: controller];
    }
    if ([NSApp modalWindow] == window)
        [NSApp stopModal];
}

@end

@implementation NSStoryboardShowSegueTemplate

- initWithCoder: (NSCoder *) coder {
    if ((self = [super initWithCoder: coder]) != nil)
        _uniqueIdentifier = [[coder decodeObjectForKey: @"NSUniqueControllerIdentifier"] copy];
    return self;
}

- (void) dealloc {
    [_uniqueIdentifier release];
    [super dealloc];
}

// Interface Builder's "Single" presentation: a window that is open already comes to the front.
- (void) _performFromSource: (id) source sender: (id) sender {
    if (_uniqueIdentifier != nil && [_shownControllers count] > 0) {
        [[_shownControllers lastObject] showWindow: sender];
        return;
    }
    [super _performFromSource: source sender: sender];
}

- (void) _presentController: (id) destination fromSource: (id) source sender: (id) sender {
    [[self _shownWindowControllerForController: destination] showWindow: sender];
}

@end

@implementation NSStoryboardModalSegueTemplate

- (void) _presentController: (id) destination fromSource: (id) source sender: (id) sender {
    if ([source isKindOfClass: [NSViewController class]] && [destination isKindOfClass: [NSViewController class]]) {
        [source presentViewControllerAsModalWindow: destination];
        return;
    }
    NSWindow *window = [[self _shownWindowControllerForController: destination] window];
    if (window != nil)
        [NSApp runModalForWindow: window];
}

@end

@implementation NSStoryboardSheetSegueTemplate

- (void) _presentController: (id) destination fromSource: (id) source sender: (id) sender {
    if ([source isKindOfClass: [NSViewController class]] && [destination isKindOfClass: [NSViewController class]]) {
        [source presentViewControllerAsSheet: destination];
        return;
    }
    NSWindow *window = [[self _shownWindowControllerForController: destination] window];
    NSWindow *parent = [source isKindOfClass: [NSWindowController class]] ? [source window]
                       : [source isKindOfClass: [NSViewController class]] ? [[source view] window]
                                                                          : [NSApp mainWindow];
    if (parent != nil)
        [parent beginSheet: window completionHandler: NULL];
    else
        [window makeKeyAndOrderFront: sender];
}

@end

@implementation NSStoryboardPopoverSegueTemplate

- initWithCoder: (NSCoder *) coder {
    if ((self = [super initWithCoder: coder]) != nil) {
        _anchorView = [[coder decodeObjectForKey: @"NSAnchorView"] retain];
        _preferredEdge = [coder decodeIntegerForKey: @"NSPreferredEdge"];
        _popoverBehavior = [coder decodeIntegerForKey: @"NSPopoverBehavior"];
    }
    return self;
}

- (void) dealloc {
    [_anchorView release];
    [super dealloc];
}

- (void) setAnchorView: (NSView *) view {
    view = [view retain];
    [_anchorView release];
    _anchorView = view;
}

- (void) _presentController: (id) destination fromSource: (id) source sender: (id) sender {
    NSView *anchor = _anchorView;
    if (anchor == nil)
        anchor = [sender isKindOfClass: [NSView class]] ? sender
                 : [sender isKindOfClass: [NSToolbarItem class]] ? [sender view]
                                                                 : nil;
    if (anchor == nil || ![source isKindOfClass: [NSViewController class]])
        [NSException raise: NSInternalInconsistencyException
                    format: @"The popover segue '%@' has no view to point to", _identifier];
    [source presentViewController: destination
          asPopoverRelativeToRect: [anchor bounds]
                           ofView: anchor
                    preferredEdge: _preferredEdge
                         behavior: _popoverBehavior];
}

@end

'''+a); open(p,'w').write(s)
