// Where a control puts its text, its knob and its parts, in every size.
// clang -framework Cocoa
#import <Cocoa/Cocoa.h>
static const char *r(NSRect q) { static char b[8][90]; static int n; n = (n + 1) % 8; snprintf(b[n], 90, "%g %g %g %g", q.origin.x, q.origin.y, q.size.width, q.size.height); return b[n]; }
int main(void) { @autoreleasepool {
    setvbuf(stdout, NULL, _IOLBF, 0);
    [NSApplication sharedApplication];
    for (int s = 0; s < 4; s++) {
        for (int k = 0; k < 6; k++) {
            const char *names[] = { "field", "rounded field", "bordered field", "label", "combo box", "search field" };
            NSTextField *t = k == 4 ? [[NSComboBox alloc] initWithFrame: NSZeroRect] : k == 5 ? [[NSSearchField alloc] initWithFrame: NSZeroRect] : [[NSTextField alloc] initWithFrame: NSZeroRect];
            if (k == 1) t.bezelStyle = NSTextFieldRoundedBezel; if (k == 2) { t.bezeled = NO; t.bordered = YES; } if (k == 3) { t.bezeled = NO; t.editable = NO; }
            t.controlSize = s; t.stringValue = @"Text"; [t sizeToFit];
            for (int w = 0; w < 2; w++) {
                NSRect b = NSMakeRect(0, 0, 100, w ? 40 : t.frame.size.height);
                printf("%s size %d %s: title %s drawing %s\n", names[k], s, w ? "high" : "own height", r([t.cell titleRectForBounds: b]), r([t.cell drawingRectForBounds: b]));
                if (k == 5) printf("  text %s glass %s cancel %s\n", r([(NSSearchFieldCell *) t.cell searchTextRectForBounds: b]), r([(NSSearchFieldCell *) t.cell searchButtonRectForBounds: b]), r([(NSSearchFieldCell *) t.cell cancelButtonRectForBounds: b]));
            }
        }
        for (int ticks = 0; ticks < 3; ticks++) for (int v = 0; v < 2; v++) {
            NSSlider *l = [NSSlider sliderWithValue: .25 minValue: 0 maxValue: 1 target: nil action: 0]; l.vertical = v; l.controlSize = s;
            if (ticks) { l.numberOfTickMarks = 5; l.tickMarkPosition = ticks - 1; }
            [l sizeToFit]; NSSize own = l.frame.size; NSSize fit = l.intrinsicContentSize;
            l.frame = v ? NSMakeRect(0, 0, own.width, 100) : NSMakeRect(0, 0, 100, own.height);
            printf("slider size %d %s ticks %d: thickness %g of %g, knob %s, bar %s, knobThickness %g\n", s, v ? "vertical" : "horizontal", ticks, v ? own.width : own.height, v ? fit.width : fit.height, r([l.cell knobRectFlipped: l.isFlipped]), r([l.cell barRectFlipped: l.isFlipped]), l.knobThickness);
            if (ticks) printf("  marks %s, %s, %s\n", r([l rectOfTickMarkAtIndex: 0]), r([l rectOfTickMarkAtIndex: 1]), r([l rectOfTickMarkAtIndex: 4]));
        }
        for (int k = 0; k < 4; k++) {
            NSPopUpButton *u = [[NSPopUpButton alloc] initWithFrame: NSZeroRect pullsDown: k & 1]; [u addItemWithTitle: @"Popup"]; u.bordered = k < 2; u.controlSize = s; [u sizeToFit];
            NSRect b = NSMakeRect(0, 0, 100, u.frame.size.height);
            printf("pop-up size %d %s %s: title %s\n", s, k & 1 ? "pull-down" : "pop-up", k < 2 ? "bordered" : "plain", r([u.cell titleRectForBounds: b]));
        }
        for (int k = 0; k < 2; k++) {
            NSButton *b = k ? [NSButton radioButtonWithTitle: @"Title" target: nil action: 0] : [NSButton checkboxWithTitle: @"Title" target: nil action: 0]; b.controlSize = s; [b sizeToFit];
            printf("%s size %d: frame %s title %s image %s\n", k ? "radio" : "check box", s, r(b.bounds), r([b.cell titleRectForBounds: b.bounds]), r([b.cell imageRectForBounds: b.bounds]));
        }
    }
    for (int k = 0; k < 6; k++) {
        NSBox *b = [[NSBox alloc] initWithFrame: NSMakeRect(0, 0, 110, 60)]; b.title = @"Box"; b.boxType = k == 5 ? 1 : 0; b.titlePosition = k == 5 ? 2 : k == 0 ? 0 : k;
        printf("box title position %d type %ld: title %s border %s content %s font %g\n", (int) b.titlePosition, (long) b.boxType, r(b.titleRect), r(b.borderRect), r([b.contentView frame]), b.titleFont.pointSize);
    }
} return 0; }
