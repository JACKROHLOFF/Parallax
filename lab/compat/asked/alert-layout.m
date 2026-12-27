// CFLAGS: -framework AppKit
//
// A question for macOS: how an alert is laid out today. The window's size and every view's class, frame, text, font, colour and alignment, for alerts with one to four buttons,
// long and short texts, help, "don't ask again" and an accessory view; as a panel and with both kinds of style. Only public interfaces. Our layout is still that of macOS 10.14.
#import <AppKit/AppKit.h>

static void show(NSView *view, int depth) {
    printf("%*s%s %s%s", depth * 2 + 2, "", NSStringFromClass([view class]).UTF8String, NSStringFromRect(view.frame).UTF8String, view.hidden ? " hidden" : "");
    if ([view isKindOfClass: [NSControl class]]) {
        NSControl *control = (NSControl *)view;
        NSString *text = [view isKindOfClass: [NSButton class]] ? [(NSButton *)view title] : [view isKindOfClass: [NSTextField class]] ? control.stringValue : @"";
        printf(" \"%s\" %s %.1f align %ld size %ld", text.UTF8String, control.font.fontName.UTF8String, control.font.pointSize, (long)control.alignment, (long)control.controlSize);
        if ([view isKindOfClass: [NSButton class]])
            printf(" bezel %ld key %s", (long)[(NSButton *)view bezelStyle], [[(NSButton *)view keyEquivalent] isEqual: @"\r"] ? "return" : [[(NSButton *)view keyEquivalent] isEqual: @"\033"] ? "escape" : "-");
    }
    printf("\n");
    for (NSView *one in view.subviews)
        show(one, depth + 1);
}

int main(void) {
    @autoreleasepool {
        [NSApplication sharedApplication];
        NSString *longText = @"This is a longer text that has to be broken into several lines, because it says in detail what happened, what it means and what can be done about it now.";
        NSArray *cases = @[ @[ @"Short", @"", @[ @"OK" ] ], @[ @"Short", @"Some words more.", @[ @"OK" ] ], @[ @"Do you want to save?", @"Some words more.", @[ @"Save", @"Cancel" ] ],
                            @[ @"Do you want to save?", @"Some words more.", @[ @"Save", @"Cancel", @"Don't Save" ] ], @[ @"Four", @"", @[ @"One", @"Two", @"Three", @"Four" ] ],
                            @[ longText, longText, @[ @"Move to the Trash Immediately", @"Cancel and Keep Everything" ] ], @[ @"help", @"Some words more.", @[ @"OK", @"Cancel" ] ],
                            @[ @"suppress", @"Some words more.", @[ @"OK", @"Cancel" ] ], @[ @"accessory", @"Some words more.", @[ @"OK", @"Cancel" ] ], @[ @"critical", @"Some words more.", @[ @"Delete", @"Cancel" ] ] ];
        for (NSArray *one in cases) {
            NSAlert *alert = [[NSAlert new] autorelease];
            alert.messageText = one[0];
            alert.informativeText = one[1];
            for (NSString *title in one[2])
                [alert addButtonWithTitle: title];
            alert.showsHelp = [one[0] isEqual: @"help"];
            alert.showsSuppressionButton = [one[0] isEqual: @"suppress"];
            if ([one[0] isEqual: @"accessory"])
                alert.accessoryView = [[[NSTextField alloc] initWithFrame: NSMakeRect(0, 0, 200, 24)] autorelease];
            if ([one[0] isEqual: @"critical"])
                alert.alertStyle = NSAlertStyleCritical;
            [alert layout];
            printf("== %s / %lu buttons: window %s style 0x%lx title %d\n", [one[0] length] > 30 ? "long" : [one[0] UTF8String], (unsigned long)[one[2] count],
                   NSStringFromSize(alert.window.frame.size).UTF8String, (unsigned long)alert.window.styleMask, (int)alert.window.titleVisibility);
            show(alert.window.contentView, 0);
        }
    }
    return 0;
}
