#!/usr/bin/env python3
"""Rebuilds how editing in a text field begins, moves on and ends, after what macOS 27.3.1 does (systems/fields). Independent of the other sets: fields.py SOURCE_ROOT

One order for every way in which editing ends: the delegate is asked if something was changed, the field takes the text, the delegate is told while the editor is
still there (with the movement that ended it), the editor goes, the field sends its action, and only then the focus moves on. No field takes the shared editor from
another one without ending its editing."""
import sys
A = f'{sys.argv[1]}/src/external/cocotron/AppKit/'
def sub(path, pairs):
    s = open(A + path).read()
    for a, b in pairs:
        if s.count(a) != 1: sys.exit(f'{path}: {s.count(a)} places for: {a[:90]!r}')
        s = s.replace(a, b)
    open(A + path, 'w').write(s)

sub('NSTextField.m', [('''- (BOOL) becomeFirstResponder {
    [self selectText: nil];
    return YES;
}
''', '''// A field that can't be edited or selected takes no focus: it stays with the window (macOS 27.3.1, black-box, tier 2).
- (BOOL) becomeFirstResponder {
    NSTextFieldCell *cell = [self selectedCell];
    if (![cell isEnabled] || !([cell isEditable] || [cell isSelectable]))
        return NO;
    [self selectText: nil];
    return YES;
}
'''), ('''    if ([cell isEditable] || [cell isSelectable]) {
        if (NS_EXTRA(NSControl, self)->_currentEditor == nil) {
''', '''    if ([cell isEditable] || [cell isSelectable]) {
        // The window has one editor for all its fields: what is being edited with it, this field included, ends first. Its delegate can refuse.
        NSWindow *window = [self window];
        NSResponder *focus = [window firstResponder];
        if ([focus isKindOfClass: [NSTextView class]] && [(NSTextView *) focus isFieldEditor] && ![window makeFirstResponder: window])
            return;
        if (NS_EXTRA(NSControl, self)->_currentEditor == nil) {
'''), ('''- (void) textDidEndEditing: (NSNotification *) note {

    int movement = [[[note userInfo] objectForKey: @"NSTextMovement"] intValue];

    [super textDidEndEditing: note];

    if (movement == NSReturnTextMovement ||
        [[self selectedCell] sendsActionOnEndEditing])
        [self sendAction: [self action] to: [self target]];

    if (movement == NSTabTextMovement)
        [[self window] selectKeyViewFollowingView: self];

    if (movement == NSBacktabTextMovement)
        [[self window] selectKeyViewPrecedingView: self];
}
''', '''- (void) textDidEndEditing: (NSNotification *) note {
    if ([note object] != NS_EXTRA(NSControl, self)->_currentEditor)
        return;

    NSInteger movement = [[[note userInfo] objectForKey: @"NSTextMovement"] integerValue];
    NSWindow *window = [[[self window] retain] autorelease];
    // The application can let go of the field while it is told.
    [[self retain] autorelease];

    [super textDidEndEditing: note];

    if (movement == NSReturnTextMovement ||
        [[self selectedCell] sendsActionOnEndEditing])
        [self sendAction: [self action] to: [self target]];

    // The application can have moved the focus itself.
    if (movement == 0 || [self window] != window || [window firstResponder] != window)
        return;
    if (movement == NSReturnTextMovement) {
        [self selectText: nil];
        return;
    }
    NSView *next = movement == NSTabTextMovement ? [self nextValidKeyView] : movement == NSBacktabTextMovement ? [self previousValidKeyView] : nil;
    if (movement != NSTabTextMovement && movement != NSBacktabTextMovement)
        return;
    // Without another view to go to, the field is edited again.
    if (next == nil || next == self)
        [self selectText: nil];
    else if (movement == NSTabTextMovement)
        [window selectKeyViewFollowingView: self];
    else
        [window selectKeyViewPrecedingView: self];
}
'''), ('''    if ([[self window] firstResponder] != self) {
        // This will create our editor if needed''', '''    if (NS_EXTRA(NSControl, self)->_currentEditor == nil && [[self window] firstResponder] != self) {
        // This will create our editor if needed''')])

sub('NSControl.m', [('''    [self validateEditing];
    [self abortEditing];

    [[NSNotificationCenter defaultCenter]
            postNotificationName: NSControlTextDidEndEditingNotification
                          object: self
                        userInfo: [NSDictionary
                                          dictionaryWithObject: [note object]
                                                        forKey: @"NSFieldEdito"
                                                                @"r"]];
''', '''    [self validateEditing];

    // Who is told finds the editor still there, and how the editing ended: 0 when the focus went elsewhere.
    NSNumber *movement = [[note userInfo] objectForKey: @"NSTextMovement"];
    [[NSNotificationCenter defaultCenter]
            postNotificationName: NSControlTextDidEndEditingNotification
                          object: self
                        userInfo: [NSDictionary dictionaryWithObjectsAndKeys: [note object], @"NSFieldEditor",
                                          movement != nil ? movement : [NSNumber numberWithInt: 0], @"NSTextMovement", nil]];

    // Unless the application has begun another editing with the same editor meanwhile.
    if ([note object] == NS_EXTRA(NSControl, self)->_currentEditor && [(NSText *) [note object] delegate] == (id) self)
        [self abortEditing];
    else if ([note object] == NS_EXTRA(NSControl, self)->_currentEditor) {
        [NS_EXTRA(NSControl, self)->_currentEditor release];
        NS_EXTRA(NSControl, self)->_currentEditor = nil;
    }
''')])

sub('NSTextView.subproj/NSTextView.m', [('''                notificationWithName: NSTextDidEndEditingNotification
                              object: self
                            userInfo: nil];
''', '''                notificationWithName: NSTextDidEndEditingNotification
                              object: self
                            userInfo: [NSDictionary dictionaryWithObject: [NSNumber numberWithInt: 0] forKey: @"NSTextMovement"]];
'''), ('''    NS_EXTRA(NSTextView, self)->_didSendTextDidEndNotification = YES;
    NS_EXTRA(NSTextView, self)->_editing = NO;

    [[NSNotificationCenter defaultCenter] postNotification: note];
''', '''    NS_EXTRA(NSTextView, self)->_didSendTextDidEndNotification = YES;
    NS_EXTRA(NSTextView, self)->_editing = NO;

    // Return and Tab end the editing of a field with the focus on the window. Nothing resigns: the notification below tells it.
    NSWindow *window = [self window];
    if ([[self delegate] isKindOfClass: [NSTextField class]] && [window firstResponder] == self)
        [window _darlingLeaveFieldEditor];
    [[NSNotificationCenter defaultCenter] postNotification: note];
'''), ('''- (void) _textDidEndWithMovement: (NSInteger) movement {
    if (''', '''- (void) _textDidEndWithMovement: (NSInteger) movement {
    [[self retain] autorelease];
    if (''')])
s = open(A + 'NSTextView.subproj/NSTextView.m').read(); i = s.index('@interface NSTextView'); s = s[:i] + '@interface NSWindow (DarlingFieldEditor)\n- (void) _darlingLeaveFieldEditor;\n@end\n\n' + s[i:]; open(A + 'NSTextView.subproj/NSTextView.m', 'w').write(s)

sub('NSWindow.m', [('''    if ([target isKindOfClass: [NSControl class]] &&
        previous == [(NSControl *) target currentEditor]) {
        return YES;
    }

    // a field editor forgets''', '''    // A field that is being edited ends that and begins again. Other controls keep their editor.
    if ([target isKindOfClass: [NSControl class]] && ![target isKindOfClass: [NSTextField class]] &&
        previous == [(NSControl *) target currentEditor]) {
        return YES;
    }

    // a field editor forgets'''), ('''    if (became) {
        [[NSView _focusRingViewForResponder: [self _currentFirstResponder]] _focusRingStateChanged];
    }
    return became;
}''', '''    if (became) {
        [[NSView _focusRingViewForResponder: [self _currentFirstResponder]] _focusRingStateChanged];
    }
    // QUIRK: the answer says that the former responder gave way. When the new one refuses, the window has the focus and it is YES as well.
    // Evidence: black-box observation on macOS 27.3.1 (tier 2).
    return YES;
}

- (void) _darlingLeaveFieldEditor {
    [self willChangeValueForKey: @"firstResponder"];
    [self _setCurrentFirstResponder: self];
    [self didChangeValueForKey: @"firstResponder"];
}'''), ('''        if (wasFirstResponder) {
            NS_EXTRA(NSWindow, self)->_firstResponderChangeDepth++;
            [self _setCurrentFirstResponder: object];
            [editor resignFirstResponder];
        }
        [editor setDelegate: nil];
''', '''        if (wasFirstResponder) {
            NS_EXTRA(NSWindow, self)->_firstResponderChangeDepth++;
            id edited = [editor delegate];
            [editor resignFirstResponder];
            // What was edited has ended it itself when it was told, and the editor can be in use for something else already.
            BOOL ended = edited != nil && [editor delegate] != edited;
            if (!ended)
                [self _setCurrentFirstResponder: self];
            if (ended) {
                NS_EXTRA(NSWindow, self)->_firstResponderChangeDepth--;
                if (notify)
                    [self didChangeValueForKey: @"firstResponder"];
                [editor release];
                return;
            }
        }
        [editor setDelegate: nil];
''')])

# ---- a cell can be selected when it can be edited, and remembers whether it was made selectable
sub('NSCell.m', [('    return NS_EXTRA(NSCell, self)->_isSelectable;', '    return NS_EXTRA(NSCell, self)->_isSelectable || NS_EXTRA(NSCell, self)->_isEditable;'),
    ('''    NS_EXTRA(NSCell, self)->_isEditable = flag;
    if (flag)
        NS_EXTRA(NSCell, self)->_isSelectable = YES;
''', '''    NS_EXTRA(NSCell, self)->_isEditable = flag;
''')])
s = open(A + 'NSCell.m').read(); a = '(flags & (NSCellAppleFlagSelectable | NSCellAppleFlagEditable))'
if s.count(a) != 1: sys.exit('archived selectable')
open(A + 'NSCell.m', 'w').write(s.replace(a, '(flags & NSCellAppleFlagSelectable)'))

# ---- the search field sends its action while the user types
sub('NSSearchField.m', [('''- (void) textDidChange: (NSNotification *) note {
    [super textDidChange: note];
    [self _searchTextDidChange];
}
''', '''// Sends what is in the field. A search that was waiting to be sent is sent with it.
- (void) _sendSearch {
    [NSObject cancelPreviousPerformRequestsWithTarget: self selector: @selector(_sendSearch) object: nil];
    objc_setAssociatedObject(self, &searchIsWaitingKey, nil, OBJC_ASSOCIATION_RETAIN_NONATOMIC);
    [self _searchTextDidChange];
    [self sendAction: [self action] to: [self target]];
}

// QUIRK: while the user types, the action comes when they pause: half a second after the first letter and sooner for longer text, at once with
// sendsSearchStringImmediately and not before Return with sendsWholeSearchString. An emptied field sends it at once in every case, before
// the delegate hears of the change. Evidence: black-box observation on macOS 27.3.1 (tier 2, systems/fields).
- (void) textDidChange: (NSNotification *) note {
    if ([note object] != [self currentEditor])
        return;

    NSUInteger length = [[(NSText *) [note object] string] length];
    BOOL whole = [self sendsWholeSearchString];
    if (length == 0) {
        BOOL sent = [objc_getAssociatedObject(self, &emptySearchWasSentKey) boolValue];
        [self validateEditing];
        if (!sent) {
            objc_setAssociatedObject(self, &emptySearchWasSentKey, [NSNumber numberWithBool: YES], OBJC_ASSOCIATION_RETAIN_NONATOMIC);
            [self _sendSearch];
        }
        [super textDidChange: note];
        return;
    }
    objc_setAssociatedObject(self, &emptySearchWasSentKey, nil, OBJC_ASSOCIATION_RETAIN_NONATOMIC);
    [super textDidChange: note];
    if (whole)
        return;
    [self _searchTextDidChange];
    if ([self sendsSearchStringImmediately]) {
        [self _sendSearch];
        return;
    }
    [NSObject cancelPreviousPerformRequestsWithTarget: self selector: @selector(_sendSearch) object: nil];
    objc_setAssociatedObject(self, &searchIsWaitingKey, [NSNumber numberWithBool: YES], OBJC_ASSOCIATION_RETAIN_NONATOMIC);
    [self performSelector: @selector(_sendSearch) withObject: nil afterDelay: length >= 4 ? 0.2 : 0.6 - 0.1 * length
                  inModes: [NSArray arrayWithObject: NSRunLoopCommonModes]];
}

- (void) textDidBeginEditing: (NSNotification *) note {
    objc_setAssociatedObject(self, &emptySearchWasSentKey, nil, OBJC_ASSOCIATION_RETAIN_NONATOMIC);
    [super textDidBeginEditing: note];
}

// A search that still waits when the editing ends is sent then, once.
- (void) textDidEndEditing: (NSNotification *) note {
    if ([note object] != [self currentEditor])
        return;
    BOOL waiting = [objc_getAssociatedObject(self, &searchIsWaitingKey) boolValue];
    NSInteger movement = [[[note userInfo] objectForKey: @"NSTextMovement"] integerValue];
    [NSObject cancelPreviousPerformRequestsWithTarget: self selector: @selector(_sendSearch) object: nil];
    objc_setAssociatedObject(self, &searchIsWaitingKey, nil, OBJC_ASSOCIATION_RETAIN_NONATOMIC);
    [self validateEditing];
    if (movement == NSReturnTextMovement)
        [self _searchTextDidChange];
    [super textDidEndEditing: note];
    if (waiting && movement != NSReturnTextMovement && ![[self cell] sendsActionOnEndEditing])
        [self sendAction: [self action] to: [self target]];
}

// Empties the field that is being edited as the user would, and stays in it.
- (BOOL) _emptyEditor {
    NSTextView *editor = (NSTextView *) [self currentEditor];
    if (![editor isKindOfClass: [NSTextView class]])
        return NO;
    [self _searchTextDidChange];
    [editor setSelectedRange: NSMakeRange(0, [[editor string] length])];
    [editor insertText: @""];
    [self sendAction: [self action] to: [self target]];
    return YES;
}
'''), ('''    if ([[self stringValue] length] > 0)
        [[self _searchCell] _cancelSearchInView: self];
    else
        [[self window] makeFirstResponder: nil];
''', '''    if ([[self stringValue] length] > 0)
        [[self _searchCell] _cancelSearchInView: self];
'''), ('''@implementation NSSearchField

+ (Class) cellClass {''', '''static char searchIsWaitingKey, emptySearchWasSentKey;

@implementation NSSearchField

+ (Class) cellClass {''')])
sub('NSSearchFieldCell.m', [('''    // setStringValue: ends editing, so the editor has to be read first
''', '''    if ([view respondsToSelector: NSSelectorFromString(@"_emptyEditor")] && [view performSelector: NSSelectorFromString(@"_emptyEditor")]) {
        if (_resignsFirstResponderWithCancel)
            [[view window] makeFirstResponder: nil];
        return;
    }
    // setStringValue: ends editing, so the editor has to be read first
''')])
sub('NSTextField.m', [('''    [_cell setEditable: YES];
    [_cell setSelectable: YES];
    [_cell setBezeled: YES];
''', '''    [_cell setEditable: YES];
    [_cell setBezeled: YES];
''')])
