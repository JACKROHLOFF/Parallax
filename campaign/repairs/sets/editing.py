#!/usr/bin/env python3
"""Rebuilds the editing system (undo manager, text storage edits, selection) after the rules measured on macOS 27.3.1: editing.py SOURCE_ROOT"""
import re, sys
root = sys.argv[1]
def sub(path, pairs):
    p = f'{root}/src/{path}'; s = open(p).read()
    for a, b in pairs:
        if s.count(a) != 1: sys.exit(f'{path}: {s.count(a)} places for: {a[:90]!r}')
        s = s.replace(a, b)
    open(p, 'w').write(s)
def body(path, name, new, until='\n}\n'):
    """Replaces the one method that begins with name, to its closing brace."""
    p = f'{root}/src/{path}'; s = open(p).read(); i = s.find(name)
    if i < 0 or s.find(name, i + 1) >= 0: sys.exit(f'{path}: not one {name!r}')
    j = s.index(until, i) + len(until); open(p, 'w').write(s[:i] + new.strip('\n') + '\n' + s[j:])
F = 'external/foundation/'; U = F + 'src/NSUndoManager.m'; X = 'NS_EXTRA(NSUndoManager, self)->'

# ---- undo groups: a closed nested group is an item of its parent; the name belongs to the outermost group
sub(F + 'include/Foundation/NSUndoGroup.h', [('    NSMutableArray *_invocations;\n}', '    NSMutableArray *_invocations;\n    NSString *_name;\n}'),
    ('- (NSUndoGroup *) parentGroup;\n', '''- (NSUndoGroup *) parentGroup;
- (NSUndoGroup *) outermostGroup;
- (void) detachFromParent;
- (NSString *) name;
- (void) setName: (NSString *) name;
- (NSUInteger) closedGroupCount;
'''), ('- (void) removeInvocationsWithTarget: (id) target;', '- (BOOL) removeInvocationsWithTarget: (id) target;')])
sub(F + 'src/NSUndoGroup.m', [('    [_invocations release];\n', '    [_invocations release];\n    [_name release];\n'),
    ('''- (void) addInvocation: (''', '''- (NSUndoGroup *) outermostGroup {
    NSUndoGroup *group = self;
    while (group->_parentGroup != nil)
        group = group->_parentGroup;
    return group;
}

// A closed group is held by its parent, so it must not hold the parent.
- (void) detachFromParent {
    [_parentGroup release];
    _parentGroup = nil;
}

- (NSString *) name {
    return _name != nil ? _name : @"";
}

- (void) setName: (NSString *) name {
    name = [name copy];
    [_name release];
    _name = name;
}

// The closed groups among the items of this group.
- (NSUInteger) closedGroupCount {
    NSUInteger count = 0;
    for (id item in _invocations)
        if ([item isKindOfClass: [NSUndoGroup class]])
            count++;
    return count;
}

// A nested group stands among the actions of its parent: it is undone with them and has no target of its own.
- (void) invoke {
    [self invokeInvocations];
}

- (id) target {
    return nil;
}

- (void) addInvocation: (''')])
body(F + 'src/NSUndoGroup.m', '- (void) removeInvocationsWithTarget: (id) target {', '''
// YES when this took away the last item.
- (BOOL) removeInvocationsWithTarget: (id) target {
    NSInteger i;
    BOOL removed = NO;

    // From the end: removing an item must not skip the one that moves into its place.
    for (i = [_invocations count] - 1; i >= 0; --i) {
        id item = [_invocations objectAtIndex: i];
        if ([item isKindOfClass: [NSUndoGroup class]] ? [item removeInvocationsWithTarget: target] : [item target] == target) {
            [_invocations removeObjectAtIndex: i];
            removed = YES;
        }
    }
    return removed && [_invocations count] == 0;
}
''')
body(F + 'src/NSUndoGroup.m', '- (void) invokeInvocations {', '''
- (void) invokeInvocations {
    // LIFO
    while ([_invocations count] > 0) {
        id item = [[_invocations lastObject] retain];
        [_invocations removeLastObject];
        [item invoke];
        [item release];
    }
}
''', until='\n    }\n}\n')

# ---- the manager
body(U, '- (void) _registerPerform {', '''
// The implicit group of an event is closed by the run loop. _performRegistered says that the run loop was asked to since such a
// group was opened, and stays set when the program closes that group itself.
- (void) _registerPerform {
    if (!NS_EXTRA(NSUndoManager, self)->_performRegistered) {
        NS_EXTRA(NSUndoManager, self)->_performRegistered = YES;
        [[NSRunLoop currentRunLoop]
                performSelector: @selector(runLoopUndo:)
                         target: self
                       argument: nil
                          order: NSUndoCloseGroupingRunLoopOrdering
                          modes: NS_EXTRA(NSUndoManager, self)->_modes];
    }
}
''', until='\n    }\n}\n')
sub(U, [('''    [self _unregisterPerform];
    if (NS_EXTRA(NSUndoManager, self)->_groupsByEvent)
        [self _registerPerform];
}''', '''    if (NS_EXTRA(NSUndoManager, self)->_performRegistered) {
        [self _unregisterPerform];
        [self _registerPerform];
    }
}'''), ('''    while ([_undoStack count] > NS_EXTRA(NSUndoManager, self)->_levelsOfUndo)
        [_undoStack removeObjectAtIndex: 0];
    while ([_redoStack count] > NS_EXTRA(NSUndoManager, self)->_levelsOfUndo)
        [_redoStack removeObjectAtIndex: 0];
''', '''    // 0 is no limit. What can be redone is left as it is.
    while (levels > 0 && [_undoStack count] > levels)
        [_undoStack removeObjectAtIndex: 0];
'''), ('''    NS_EXTRA(NSUndoManager, self)->_groupsByEvent = flag;
    if (NS_EXTRA(NSUndoManager, self)->_groupsByEvent)
        [self _registerPerform];
    else
        [self _unregisterPerform];
''', '''    NS_EXTRA(NSUndoManager, self)->_groupsByEvent = flag;
'''), ('''                    format: @"Attempt to enable registration with no disable "
                            @"message in effect"];''', '''                    format: @"enableUndoRegistration: NSUndoManager %p is in invalid state, enableUndoRegistration may only be "
                            @"invoked with matching call to disableUndoRegistration", self];''')])
body(U, '- (void) beginUndoGrouping {', '''
- (void) _post: (NSString *) name {
    [[NSNotificationCenter defaultCenter] postNotificationName: name object: self];
}

- (NSDictionary *) _infoForGroup: (NSUndoGroup *) group {
    return _NSUndoGroupIsDiscardable(group)
            ? [NSDictionary dictionaryWithObject: [NSNumber numberWithBool: YES] forKey: NSUndoManagerGroupIsDiscardableKey] : nil;
}

- (void) _setCurrentGroup: (NSUndoGroup *) group {
    [group retain];
    [NS_EXTRA(NSUndoManager, self)->_currentGroup release];
    NS_EXTRA(NSUndoManager, self)->_currentGroup = group;
}

// The rules of this class (which notifications are posted when, how groups nest, whose name an action has) are those that a model
// needed to predict what macOS 27.3.1 printed for random sequences of calls (tier 2, black-box).
// The outermost group is opened without a checkpoint when the manager groups by event.
- (void) _openGroup {
    if (!(NS_EXTRA(NSUndoManager, self)->_groupsByEvent && NS_EXTRA(NSUndoManager, self)->_currentGroup == nil))
        [self _post: NSUndoManagerCheckpointNotification];
    [self _setCurrentGroup: [NSUndoGroup undoGroupWithParentGroup: NS_EXTRA(NSUndoManager, self)->_currentGroup]];
    if (NS_EXTRA(NSUndoManager, self)->_state == NSUndoManagerNormal)
        [self _post: NSUndoManagerDidOpenUndoGroupNotification];
}

// Opens the group of the event when there is none. Returns NO while registration is disabled.
- (BOOL) _openGroupForActionIfNeeded {
    if (NS_EXTRA(NSUndoManager, self)->_disableCount > 0)
        return NO;
    if (NS_EXTRA(NSUndoManager, self)->_currentGroup != nil)
        return YES;
    if (!NS_EXTRA(NSUndoManager, self)->_groupsByEvent || NS_EXTRA(NSUndoManager, self)->_performRegistered)
        [NSException raise: NSInternalInconsistencyException
                    format: @"NSUndoManager %p is in invalid state, must begin a group before registering undo", self];
    [self _registerPerform];
    [self _openGroup];
    return YES;
}

- (void) beginUndoGrouping {
    if (NS_EXTRA(NSUndoManager, self)->_disableCount > 0)
        return;
    if (NS_EXTRA(NSUndoManager, self)->_groupsByEvent && NS_EXTRA(NSUndoManager, self)->_currentGroup == nil &&
        !NS_EXTRA(NSUndoManager, self)->_performRegistered) {
        [self _registerPerform];
        [self _openGroup];
    }
    [self _openGroup];
}

- (void) _push: (NSUndoGroup *) group on: (NSMutableArray *) stack {
    NSUInteger levels = NS_EXTRA(NSUndoManager, self)->_levelsOfUndo;
    [stack addObject: group];
    while (levels > 0 && [stack count] > levels)
        [stack removeObjectAtIndex: 0];
}
''')
body(U, '- (void) endUndoGrouping {', '''
- (void) endUndoGrouping {
    if (NS_EXTRA(NSUndoManager, self)->_disableCount > 0)
        return;

    BOOL normal = NS_EXTRA(NSUndoManager, self)->_state == NSUndoManagerNormal;
    [self _post: NSUndoManagerCheckpointNotification];
    if (NS_EXTRA(NSUndoManager, self)->_currentGroup == nil)
        [NSException raise: NSInternalInconsistencyException
                    format: @"endUndoGrouping: NSUndoManager %p is in invalid state, endUndoGrouping called with no matching begin", self];
    if (normal)
        [self _post: NSUndoManagerWillCloseUndoGroupNotification];

    NSUndoGroup *group = [[NS_EXTRA(NSUndoManager, self)->_currentGroup retain] autorelease];
    NSUndoGroup *parent = [[[group parentGroup] retain] autorelease];
    NSDictionary *info = [self _infoForGroup: [group outermostGroup]];
    [self _setCurrentGroup: parent];
    if (normal && [[group invocations] count] == 0)
        [_redoStack removeAllObjects];
    if (parent != nil) {
        [group detachFromParent];
        [parent addInvocation: (NSInvocation *) group];
    } else {
        [self _push: group on: NS_EXTRA(NSUndoManager, self)->_state == NSUndoManagerUndoing ? _redoStack : _undoStack];
    }
    if (normal)
        [[NSNotificationCenter defaultCenter] postNotificationName: NSUndoManagerDidCloseUndoGroupNotification object: self userInfo: info];
}
''')
body(U, '- (void) runLoopUndo: (id) dummy {', '''
- (void) runLoopUndo: (id) dummy {
    if (NS_EXTRA(NSUndoManager, self)->_groupsByEvent) {
        NS_EXTRA(NSUndoManager, self)->_performRegistered = NO;
        [self endUndoGrouping];
    }
}
''', until='\n    }\n}\n')
body(U, '- (BOOL) canUndo {', '''
- (BOOL) canUndo {
    return [_undoStack count] > 0 || NS_EXTRA(NSUndoManager, self)->_currentGroup != nil;
}
''')
body(U, '- (void) undoNestedGroup {', '''
// Undoes or redoes a group that was taken from its place. What the actions register forms a group on the other side: on its own for
// what can be redone, in the open group (if there is one) for what can be undone again.
- (void) _runGroup: (NSUndoGroup *) source name: (NSString *) name state: (int) state will: (NSString *) will did: (NSString *) did {
    __auto_type extra = NS_EXTRA(NSUndoManager, self);
    BOOL undoing = state == NSUndoManagerUndoing;
    NSUndoGroup *open = [[extra->_currentGroup retain] autorelease];
    NSDictionary *info = [self _infoForGroup: source];

    [self _post: will];
    extra->_state = state;
    if (undoing)
        [self _setCurrentGroup: nil];
    [self _openGroup];
    NSUndoGroup *group = [[extra->_currentGroup retain] autorelease];
    [[group outermostGroup] setName: name];
    [NS_EXTRA(NSUndoManager, self)->_actionName release];
    NS_EXTRA(NSUndoManager, self)->_actionName = [name copy];

    [source invokeInvocations];

    [self _post: NSUndoManagerCheckpointNotification];
    BOOL balanced = extra->_currentGroup == group;
    if (balanced) {
        [self _setCurrentGroup: open];
        if (!undoing && open != nil) {
            [group detachFromParent];
            [open addInvocation: (NSInvocation *) group];
        } else if ([[group invocations] count] > 0) {
            [self _push: group on: undoing ? _redoStack : _undoStack];
        }
    }
    extra->_state = NSUndoManagerNormal;
    if (!balanced)
        [NSException raise: NSInternalInconsistencyException
                    format: @"NSUndoManager %p is in invalid state, endUndoGrouping called with no matching begin", self];
    if (!undoing)
        [self _post: NSUndoManagerCheckpointNotification];
    [[NSNotificationCenter defaultCenter] postNotificationName: did object: self userInfo: info];
}

- (void) undoNestedGroup {
    NSUndoGroup *open = NS_EXTRA(NSUndoManager, self)->_currentGroup;
    NSUndoGroup *source;

    [self _post: NSUndoManagerCheckpointNotification];
    if (open != nil) {
        // Inside an open group, the nested group that was closed last can be undone.
        source = [[open invocations] lastObject];
        if (![source isKindOfClass: [NSUndoGroup class]])
            [NSException raise: NSInternalInconsistencyException
                        format: @"undoNestedGroup: NSUndoManager %p is in invalid state, undo was called with too many nested undo groups", self];
        [[source retain] autorelease];
        [open removeLastInvocation];
        [self _runGroup: source name: [[open outermostGroup] name] state: NSUndoManagerUndoing
                   will: NSUndoManagerWillUndoChangeNotification did: NSUndoManagerDidUndoChangeNotification];
        return;
    }
    source = [[[_undoStack lastObject] retain] autorelease];
    if (source == nil)
        return;
    [_undoStack removeLastObject];
    [self _runGroup: source name: [source name] state: NSUndoManagerUndoing
               will: NSUndoManagerWillUndoChangeNotification did: NSUndoManagerDidUndoChangeNotification];
}
''')
sub(F + 'include/Foundation/NSUndoGroup.h', [('- (void) invokeInvocations;\n', '- (void) invokeInvocations;\n- (void) removeLastInvocation;\n')])
sub(F + 'src/NSUndoGroup.m', [('- (NSArray *) invocations {', '- (void) removeLastInvocation {\n    [_invocations removeLastObject];\n}\n\n- (NSArray *) invocations {')])
body(U, '- (void) undo {', '''
- (void) undo {
    [self _post: NSUndoManagerCheckpointNotification];
    if ([self groupingLevel] == 1 && NS_EXTRA(NSUndoManager, self)->_performRegistered && NS_EXTRA(NSUndoManager, self)->_state == NSUndoManagerNormal) {
        [self endUndoGrouping];
        [self _unregisterPerform];
    }
    if (NS_EXTRA(NSUndoManager, self)->_currentGroup != nil)
        [NSException raise: NSInternalInconsistencyException
                    format: @"undo: NSUndoManager %p is in invalid state, undo was called with too many nested undo groups", self];
    [self undoNestedGroup];
}
''')
body(U, '- (BOOL) canRedo {', '''
- (BOOL) canRedo {
    [self _post: NSUndoManagerCheckpointNotification];
    return [_redoStack count] > 0 || NS_EXTRA(NSUndoManager, self)->_state != NSUndoManagerNormal;
}
''')
body(U, '- (void) redo {', '''
- (void) redo {
    [self _post: NSUndoManagerCheckpointNotification];
    if (NS_EXTRA(NSUndoManager, self)->_state == NSUndoManagerUndoing)
        [NSException raise: NSInternalInconsistencyException
                    format: @"redo: NSUndoManager %p is in invalid state, do not invoke this method while undoing", self];

    NSUndoGroup *source = [[[_redoStack lastObject] retain] autorelease];
    if (source == nil)
        return;
    [_redoStack removeLastObject];
    [self _runGroup: source name: [source name] state: NSUndoManagerRedoing
               will: NSUndoManagerWillRedoChangeNotification did: NSUndoManagerDidRedoChangeNotification];
}
''')
body(U, '// Opens the implicit event group if needed. Returns NO while registration is\n', '''
// An action that is registered outside of undoing and redoing ends what can be redone, even when there is no group for it.
- (BOOL) _canRegisterUndoAction {
    if (NS_EXTRA(NSUndoManager, self)->_disableCount > 0)
        return NO;
    if (NS_EXTRA(NSUndoManager, self)->_state == NSUndoManagerNormal)
        [_redoStack removeAllObjects];
    return [self _openGroupForActionIfNeeded];
}
''')
s = open(f'{root}/src/{U}').read()
tail = '\n\n    if (NS_EXTRA(NSUndoManager, self)->_state == NSUndoManagerNormal)\n        [_redoStack removeAllObjects];'
if s.count(tail) != 3: sys.exit(f'{s.count(tail)} tails')
open(f'{root}/src/{U}', 'w').write(s.replace(tail, ''))
sub(U, [('''    [_redoStack removeAllObjects];
    NS_EXTRA(NSUndoManager, self)->_disableCount = 0;''', '''    [_redoStack removeAllObjects];
    [self _setCurrentGroup: nil];
    [self _unregisterPerform];
    NS_EXTRA(NSUndoManager, self)->_disableCount = 0;''')])
s = open(f'{root}/src/{U}').read()
for st in ('_undoStack', '_redoStack'):
    a = f'''        [undoGroup removeInvocationsWithTarget: target];
        if ([[undoGroup invocations] count] == 0)
            [{st} removeObjectAtIndex: i];'''
    if s.count(a) != 1: sys.exit('removeTarget ' + st)
    s = s.replace(a, f'''        if ([undoGroup removeInvocationsWithTarget: target])
            [{st} removeObjectAtIndex: i];''')
open(f'{root}/src/{U}', 'w').write(s)
body(U, '- (id) prepareWithInvocationTarget: (id) target {', '''
- (id) prepareWithInvocationTarget: (id) target {
    [target retain];
    [NS_EXTRA(NSUndoManager, self)->_preparedTarget release];
    NS_EXTRA(NSUndoManager, self)->_preparedTarget = target;

    return self;
}
''')
body(U, '- (void) forwardInvocation: (NSInvocation *) invocation {', '''
- (void) forwardInvocation: (NSInvocation *) invocation {
    id target = [NS_EXTRA(NSUndoManager, self)->_preparedTarget autorelease];
    NS_EXTRA(NSUndoManager, self)->_preparedTarget = nil;

    if (NS_EXTRA(NSUndoManager, self)->_disableCount > 0)
        return;
    if (target == nil)
        [NSException raise: NSInternalInconsistencyException
                    format: @"forwardInvocation called without first preparing "
                            @"a target"];
    if (![self _canRegisterUndoAction])
        return;

    [invocation setTarget: target];
    [NS_EXTRA(NSUndoManager, self)->_currentGroup addInvocation: invocation];
    [invocation retainArguments];
}
''')
body(U, '- (void) setActionName: (NSString *) name {', '''
// The name belongs to the whole outermost group. An action that only has a name can be undone as well.
- (void) setActionName: (NSString *) name {
    if ([self _openGroupForActionIfNeeded])
        [[NS_EXTRA(NSUndoManager, self)->_currentGroup outermostGroup] setName: name];
}
''')
body(U, '- (NSString *) undoActionName {', '''
- (NSString *) undoActionName {
    NSUndoGroup *group = NS_EXTRA(NSUndoManager, self)->_currentGroup;

    if (NS_EXTRA(NSUndoManager, self)->_state == NSUndoManagerUndoing)
        return NS_EXTRA(NSUndoManager, self)->_actionName;
    group = group != nil ? [group outermostGroup] : [_undoStack lastObject];
    return group != nil ? [group name] : @"";
}
''')
body(U, '- (NSString *) redoActionName {', '''
- (NSString *) redoActionName {
    if (NS_EXTRA(NSUndoManager, self)->_state == NSUndoManagerRedoing)
        return NS_EXTRA(NSUndoManager, self)->_actionName;
    if (NS_EXTRA(NSUndoManager, self)->_state == NSUndoManagerUndoing)
        return [[NS_EXTRA(NSUndoManager, self)->_currentGroup outermostGroup] name];
    return [_redoStack count] > 0 ? [[_redoStack lastObject] name] : @"";
}
''')
P = F + 'src/NSUndoProgressCompletions.m'; cur = 'NS_EXTRA(NSUndoManager, self)->_currentGroup'
s = open(f'{root}/src/{P}').read()
s = s.replace('- (NSUInteger)undoCount { return [_undoStack count]; }', '''// What undoNestedGroup can undo from here: inside an open group, the groups that were closed in it.
- (NSUInteger)undoCount
{
    NSUndoGroup *open = NS_EXTRA(NSUndoManager, self)->_currentGroup;
    return open != nil ? [open closedGroupCount] : [_undoStack count];
}''')
for m in ('setActionIsDiscardable::', 'setActionUserInfoValue:forKey::'):
    s, n = re.subn(r'    if \(NS_EXTRA\(NSUndoManager, self\)->_currentGroup == nil\)\n        \[NSException raise:NSInternalInconsistencyException format:@"' + re.escape(m) + r'[^\n]*\n', '    if (![self _openGroupForActionIfNeeded])\n        return;\n', s)
    if n != 1: sys.exit(m)
s = s.replace('objc_setAssociatedObject(' + cur + ',', 'objc_setAssociatedObject([' + cur + ' outermostGroup],').replace('id group = ' + cur + ';', 'id group = [' + cur + ' outermostGroup];').replace('(' + cur + ' ?: [_', '([' + cur + ' outermostGroup] ?: [_')
s = s.replace('''// QUIRK: both setters need an open undo group; macOS 26.7.3 raises NSInternalInconsistencyException without one (black-box
// probe, evidence tier 2; the methods are absent from Mac OS X 10.14.4).''', '''// QUIRK: both setters need an undo group. They open that of the event when the manager groups by event, and raise
// NSInternalInconsistencyException otherwise (macOS 27.3.1, black-box probe, evidence tier 2; the methods are absent from Mac OS X 10.14.4).''')
i = s.index('__attribute__((visibility("hidden")))\nvoid _NSUndoGroupFoldIntoParent'); j = s.index('@implementation NSUndoManager (DarlingPublicCompletions)')
s = s[:i] + '@interface NSUndoManager (DarlingUndoGroups)\n- (BOOL)_openGroupForActionIfNeeded;\n@end\n\n' + s[j:]
open(f'{root}/src/{P}', 'w').write(s)
sub(U, [('extern void _NSUndoGroupFoldIntoParent(id child, id parent) __attribute__((visibility("hidden")));\n', '')])

# ---- text: an edit of the characters moves the selection, whoever makes it
L = 'private-frameworks/UIFoundation/src/'; T = 'external/cocotron/AppKit/NSTextView.subproj/NSTextView.m'
body(L + 'NSLayoutManager.m', '- (void) fixupSelectionInRange: (NSRange) range', '''
// Where an edit of the characters leaves a selection. `edited` is the edited range after the edit. A selection before the edit
// stays, one behind it moves along, and one that the edit touched becomes an insertion point behind the new text.
static NSRange selectionAfterEdit(NSRange selected, NSRange edited, NSInteger delta) {
    NSUInteger oldEnd = NSMaxRange(edited) - delta;
    if (selected.length == 0 ? selected.location < edited.location : NSMaxRange(selected) <= edited.location)
        return selected;
    if (selected.location >= oldEnd)
        return NSMakeRange(selected.location + delta, selected.length);
    return NSMakeRange(NSMaxRange(edited), 0);
}

// QUIRK: the view and its delegate are told about the selection (once) whenever the edit was not behind it, also when the range
// stays the same. Not documented. Evidence: 4,896 edits of a text storage and 800 pairs of them in one beginEditing/endEditing on
// macOS 27.3.1, all as this rule says (tier 2, black-box).
- (void) fixupSelectionInRange: (NSRange) range
                changeInLength: (NSInteger) changeInLength
{
    NSInteger i, count = [_textContainers count];
    NSUInteger textLength = [_textStorage length];
    NSMutableArray *views = [NSMutableArray array], *selections = [NSMutableArray array];

    // The views of one layout manager share the selection: read all of them before the first is set.
    for (i = 0; i < count; i++) {
        NSTextView *textView = [[_textContainers objectAtIndex: i] textView];
        if (textView == nil || [textView selectedRange].location == NSNotFound)
            continue;
        [views addObject: textView];
        [selections addObject: [NSValue valueWithRange: [textView selectedRange]]];
    }
    for (i = 0; i < (NSInteger)[views count]; i++) {
        NSTextView *textView = [views objectAtIndex: i];
        NSRange selected = [[selections objectAtIndex: i] rangeValue];
        NSRange fixed = selectionAfterEdit(selected, range, changeInLength);
        BOOL behind = selected.length == 0 ? selected.location < range.location : NSMaxRange(selected) <= range.location;

        fixed.location = MIN(fixed.location, textLength);
        fixed.length = MIN(fixed.length, textLength - fixed.location);
        if (i == 0 ? !behind || !NSEqualRanges(selected, fixed) : !NSEqualRanges([textView selectedRange], fixed))
            [textView setSelectedRange: fixed];
    }
}
''', until='\n    }\n}\n')
sub(L + 'NSLayoutManager.m', [('    [self fixupSelectionInRange: range changeInLength: changeInLength];\n', '    if (editedMask & NSTextStorageEditedCharacters)\n        [self fixupSelectionInRange: range changeInLength: changeInLength];\n')])
sub(L + 'NSTextStorage_concrete.m', [('''    NSInteger delta = replaceCharactersInRangeWithString(self, range, string);
    [self edited: NSTextStorageEditedAttributes | NSTextStorageEditedCharacters''', '''    NSInteger delta = replaceCharactersInRangeWithString(self, range, string);
    [self edited: NSTextStorageEditedCharacters''')])
# The storage takes plain characters, which continue the attributes around them; attributes are written where they have to differ.
sub(T, [('''    if (NS_EXTRA(NSTextView, self)->_isRichText) {
        NSAttributedString *attrString = nil;
        // Use the typing attributes for the inserted string''', '''    NSTextStorage *storage = NS_EXTRA(NSTextView, self)->_textStorage;
    NSUInteger inserted = [string length];
    if (inserted == 0) {
        [storage replaceCharactersInRange: range withString: @""];
    } else if (!useTypingAttributes && ![string isKindOfClass: [NSAttributedString class]]) {
        [storage beginEditing];
        [storage replaceCharactersInRange: range withString: string];
        NSRange written = NSMakeRange(range.location, inserted);
        if ([[storage attributesAtIndex: range.location effectiveRange: NULL] count] == 0)
            [storage setAttributes: [self typingAttributes] range: written];
        [storage endEditing];
    } else if (NS_EXTRA(NSTextView, self)->_isRichText) {
        NSAttributedString *attrString = nil;
        // Use the typing attributes for the inserted string'''),
    ('''    [self setSelectedRange: NSMakeRange(range.location + [string length], 0)];
}

- (void) _replaceCharactersInRange: (NSRange) range withString: (id) string {''', '''    // The edit itself has moved the selection that it touched and has told the delegate (-[NSLayoutManager fixupSelectionInRange:changeInLength:]).
}

- (void) _replaceCharactersInRange: (NSRange) range withString: (id) string {'''),
    ('''    [self _replaceCharactersInRange: NSMakeRange(0, [NS_EXTRA(NSTextView, self)->_textStorage length])
                         withString: string];
    NS_EXTRA(NSTextView, self)->_programmaticChange--;''', '''    NSTextStorage *storage = NS_EXTRA(NSTextView, self)->_textStorage;
    [storage beginEditing];
    [self _replaceCharactersInRange: NSMakeRange(0, [storage length])
                         withString: string != nil ? string : @""
                useTypingAttributes: NO];
    if ([storage length] > 0 && ![[storage attributesAtIndex: 0 effectiveRange: NULL] isEqual: [self typingAttributes]])
        [storage setAttributes: [self typingAttributes] range: NSMakeRange(0, [storage length])];
    [storage endEditing];
    NS_EXTRA(NSTextView, self)->_programmaticChange--;'''),
    ('''        [extra->_undoTyping registerUndoInTextStorage: [self textStorage]];
''', '''        [extra->_undoTyping registerUndoInTextStorage: [self textStorage]];
        [[self undoManager] setActionName: NSLocalizedStringFromTableInBundle(@"Typing", @"UndoManager", [NSBundle bundleForClass: [NSTextView class]], nil)];
''')])
# Undo puts the text back; the storage moves the selection as for any edit, and no change of the text is announced.
q = f'{root}/src/external/cocotron/AppKit/NSTextView.subproj/NSUndoTextOperation.m'; s = open(q).read()
a = '''    [[self firstTextViewForTextStorage: textStorage]
            setSelectedRange: _affectedRange];

    [[self firstTextViewForTextStorage: textStorage] didChangeText];
'''
if s.count(a) != 2: sys.exit(f'undo: {s.count(a)}')
s = s.replace(a, '').replace('    // Reset the old value and select it\n', '')
open(q, 'w').write(s)

# An edit outside the text is an error of the caller, not a write outside the memory of the text.
sub(L + 'NSTextStorage_concrete.m', [('''    NSInteger delta = (NSInteger) [string length] - (NSInteger) range.length;

    [self->_string replaceCharactersInRange: range withString: string];
''', '''    NSInteger delta = (NSInteger) [string length] - (NSInteger) range.length;

    if (range.location > [self->_string length] || range.length > [self->_string length] - range.location)
        [NSException raise: NSRangeException
                    format: @"-[%@ replaceCharactersInRange:withString:]: range %@ is beyond the %lu characters of the text", [self class],
                            NSStringFromRange(range), (unsigned long) [self->_string length]];
    [self->_string replaceCharactersInRange: range withString: string];
''')])

# ---- typing attributes: plain text has one set for the whole view, which the selection does not change; typing itself never changes them
p = f'{root}/src/{T}'; s = open(p).read()
i = s.index('    if (NS_EXTRA(NSTextView, self)->_isRichText == NO) {\n        NSTextStorage *storage = [self textStorage];'); j = s.index('    // Update the typing attributes according to the start point of the\n', i)
s = s[:i] + '''    if (typingInto == self)
        return;
    if (NS_EXTRA(NSTextView, self)->_isRichText == NO) {
        // QUIRK: plain text has one set of attributes, those of the view. The selection only brings a paragraph style that is not the
        // default one. Evidence: black-box observation on macOS 26.7.3 and 27.3.1 (tier 2). Test: tests/appkit-textview-plain-paragraph-style.m
        NSTextStorage *storage = [self textStorage];
        NSUInteger length = [storage length];
        NSMutableDictionary *attributes = [[[self typingAttributes] mutableCopy] autorelease];
        if (attributes == nil)
            attributes = [NSMutableDictionary dictionary];
        if (length > 0) {
            NSRange sel = [self selectedRange];
            NSUInteger index = (sel.location == NSNotFound) ? 0 : sel.location;
            if (index > 0 && sel.length == 0)
                index--;
            NSDictionary *there = [storage attributesAtIndex: MIN(index, length - 1) effectiveRange: NULL];
            NSParagraphStyle *style = [there objectForKey: NSParagraphStyleAttributeName];
            if (style != nil && ![style isEqual: [NSParagraphStyle defaultParagraphStyle]])
                [attributes setObject: style forKey: NSParagraphStyleAttributeName];
            id direction = [there objectForKey: NSWritingDirectionAttributeName];
            if (direction != nil)
                [attributes setObject: direction forKey: NSWritingDirectionAttributeName];
        }
        NSFont *font = NS_EXTRA(NSTextView, self)->_font ?: [NSFont userFontOfSize: 0];
        if (font != nil)
            [attributes setObject: font forKey: NSFontAttributeName];
        if (NS_EXTRA(NSTextView, self)->_textColor != nil)
            [attributes setObject: NS_EXTRA(NSTextView, self)->_textColor forKey: NSForegroundColorAttributeName];
        if (![attributes isEqualToDictionary: [self typingAttributes]])
            [self setTypingAttributes: attributes];
        return;
    }
''' + s[j:]
open(p, 'w').write(s)
sub(T, [('''static NSPanel *s_findPanel = nil;
''', '''static NSPanel *s_findPanel = nil;
// The view that text is being typed into: what is typed has its typing attributes, so they stay as they are (main thread).
static NSTextView *typingInto = nil;
static NSString *actionName(NSString *name) {
    return NSLocalizedStringFromTableInBundle(name, @"UndoManager", [NSBundle bundleForClass: [NSTextView class]], nil);
}
'''), ('''[[self undoManager] setActionName: NSLocalizedStringFromTableInBundle(@"Typing", @"UndoManager", [NSBundle bundleForClass: [NSTextView class]], nil)];''', '''[[self undoManager] setActionName: actionName(@"Typing")];'''),
('''    NSUInteger inserted = [string length];
    if (inserted == 0) {''', '''    NSUInteger inserted = [string length];
    NSTextView *outer = typingInto;
    // What is typed has a paragraph style of its own, also when the typing attributes name none.
    NSDictionary *typed = [self typingAttributes];
    if (useTypingAttributes) {
        typingInto = self;
        if ([typed objectForKey: NSParagraphStyleAttributeName] == nil) {
            NSMutableDictionary *styled = [NSMutableDictionary dictionaryWithDictionary: typed];
            [styled setObject: [self defaultParagraphStyle] ?: [NSParagraphStyle defaultParagraphStyle] forKey: NSParagraphStyleAttributeName];
            typed = styled;
        }
    }
    @try {
    if (inserted == 0) {''')])
p = f'{root}/src/{T}'; s = open(p).read(); i = s.index('    if (inserted == 0) {'); j = s.index('    // TODO: this needs to be optimized to check the changed range expanded', i); k = s[i:j]
h = k.index('    } else if (NS_EXTRA(NSTextView, self)->_isRichText) {'); k = k[:h] + k[h:].replace('[self typingAttributes]', 'typed')
s = s[:i] + k.rstrip('\n') + '\n    } @finally {\n        typingInto = outer;\n    }\n\n' + s[j:]
# ---- commands on words, lines and paragraphs
for a, b in ((''' : NSMakeRange(range.location, 0)];
}

// Deletes the selection, or without one''', None),): pass
import re as _re
s, n = _re.subn(r'(    \[self didChangeText\];\n)    \[self _setAndScrollToRange: NSMakeRange\([^\n]*\n', r'\1    [self scrollRangeToVisible: [self selectedRange]];\n', s)
if n != 3: sys.exit(f'{n} selections after edits')
a = '''    if (range.location < [[NS_EXTRA(NSTextView, self)->_textStorage string] length]) {
        range.location = [NS_EXTRA(NSTextView, self)->_textStorage nextWordFromIndex: range.location
                                                 forward: YES];
        range.length = 0;

        [self _setAndScrollToRange: range];
    }
'''
if s.count(a) != 1: sys.exit('moveWordForward')
s = s.replace(a, '''    if (range.location < [[NS_EXTRA(NSTextView, self)->_textStorage string] length])
        range.location = [NS_EXTRA(NSTextView, self)->_textStorage nextWordFromIndex: range.location
                                                 forward: YES];
    range.length = 0;
    [self _setAndScrollToRange: range];
''')
a = '    [self _replaceCharactersInRange: range withString: transposed useTypingAttributes: NO];\n'
if s.count(a) != 1: sys.exit('transpose')
s = s.replace(a, '''    NSMutableAttributedString *swapped = [[[NS_EXTRA(NSTextView, self)->_textStorage attributedSubstringFromRange: after] mutableCopy] autorelease];
    [swapped appendAttributedString: [NS_EXTRA(NSTextView, self)->_textStorage attributedSubstringFromRange: before]];
    [self _replaceCharactersInRange: range withString: swapped useTypingAttributes: NO];
''')
a = '- (void) transpose: sender {'
s = s.replace(a, '''// The word at the insertion point. At the end of a line that is the word before it.
- (void) selectWord: sender {
    NSString *string = [NS_EXTRA(NSTextView, self)->_textStorage string];
    NSRange range = [self selectedRange];
    NSUInteger length = [string length], index = range.location;

    if (index == NSNotFound || length == 0)
        return;
    if (range.length == 0 && index > 0 &&
        (index >= length || ([string characterAtIndex: index] == '\\n' && [string characterAtIndex: index - 1] != '\\n')))
        index = MIN(index, length) - 1;
    range = NSUnionRange([self selectionRangeForProposedRange: NSMakeRange(index, 0) granularity: NSSelectByWord], NSMakeRange(index, range.length));
    [self setSelectedRange: range];
    [self scrollRangeToVisible: range];
}

- (void) selectParagraph: sender {
    NSRange range = [self selectedRange];
    if (range.location == NSNotFound)
        return;
    range = [[NS_EXTRA(NSTextView, self)->_textStorage string] paragraphRangeForRange: range];
    [self setSelectedRange: range];
    [self scrollRangeToVisible: range];
}

// Changes the case of the selected word, which stays selected.
- (void) _changeWordWith: (SEL) change {
    [self selectWord: nil];
    NSRange range = [self selectedRange];
    if (range.location == NSNotFound || range.length == 0)
        return;
    NSString *changed = [[[NS_EXTRA(NSTextView, self)->_textStorage string] substringWithRange: range] performSelector: change];
    if (![self _commandShouldChangeTextInRange: range replacementString: changed])
        return;
    [self _replaceCharactersInRange: range withString: changed useTypingAttributes: NO];
    [self didChangeText];
    [self setSelectedRange: NSMakeRange(range.location, [changed length])];
}

- (void) uppercaseWord: sender {
    [self _changeWordWith: @selector(uppercaseString)];
}

- (void) lowercaseWord: sender {
    [self _changeWordWith: @selector(lowercaseString)];
}

- (void) capitalizeWord: sender {
    [self _changeWordWith: @selector(capitalizedString)];
}

''' + a)
# ---- names of the formatting commands
a = '    [self _changeAlignment: alignment range: [self _rangeForSelectedParagraph]];\n'
if s.count(a) != 1: sys.exit('alignment name')
s = s.replace(a, '''    NSRange paragraphs = [self _rangeForSelectedParagraph];
    [self _changeAlignment: alignment range: paragraphs];
    if (paragraphs.length > 0 && NS_EXTRA(NSTextView, self)->_allowsUndo)
        [[self undoManager] setActionName: actionName(alignment == NSCenterTextAlignment ? @"Center" : alignment == NSRightTextAlignment ? @"Align Right" :
                                                      alignment == NSJustifiedTextAlignment ? @"Justify" : @"Align Left")];
''')
a = '''                          value: [NSNumber numberWithInt: NSUnderlineStyleSingle]
                          range: range];
        }
'''
if s.count(a) != 1: sys.exit('underline name')
s = s.replace(a, a + '''        if (NS_EXTRA(NSTextView, self)->_allowsUndo)
            [[self undoManager] setActionName: actionName(@"Underline")];
''')
open(p, 'w').write(s)

# ---- which attributes new text has (the 0-length and plain cases are as above)
p = f'{root}/src/{T}'; s = open(p).read()
i = s.index('    // What is typed has a paragraph style of its own, also when the typing attributes name none.'); j = s.index('    // TODO: this needs to be optimized to check the changed range expanded', i)
s = s[:i] + '''    // What takes the place of the selection has the typing attributes. What is put elsewhere continues the text around it. What is
    // typed has a paragraph style of its own in both cases. (macOS 27.3.1, black-box, tier 2.)
    BOOL atSelection = NSEqualRanges(range, selected);
    if (useTypingAttributes)
        typingInto = self;
    [storage beginEditing];
    @try {
        if (inserted == 0 || ![string isKindOfClass: [NSAttributedString class]])
            [storage replaceCharactersInRange: range withString: inserted == 0 ? @"" : string];
        else if (NS_EXTRA(NSTextView, self)->_isRichText)
            [storage replaceCharactersInRange: range withAttributedString: string];
        else
            [storage replaceCharactersInRange: range withString: [string string]];
        if (inserted > 0 && (useTypingAttributes || atSelection) &&
            (useTypingAttributes || ![string isKindOfClass: [NSAttributedString class]] || !NS_EXTRA(NSTextView, self)->_isRichText)) {
            NSRange written = NSMakeRange(range.location, inserted);
            NSMutableDictionary *attributes = [NSMutableDictionary dictionaryWithDictionary:
                    atSelection ? [self typingAttributes] : [storage attributesAtIndex: range.location effectiveRange: NULL]];
            if (useTypingAttributes && [attributes objectForKey: NSParagraphStyleAttributeName] == nil)
                [attributes setObject: [self defaultParagraphStyle] ?: [NSParagraphStyle defaultParagraphStyle] forKey: NSParagraphStyleAttributeName];
            if (useTypingAttributes && [string isKindOfClass: [NSAttributedString class]] && NS_EXTRA(NSTextView, self)->_isRichText)
                [storage addAttributes: attributes range: written];
            else
                [storage setAttributes: attributes range: written];
        }
    } @finally {
        [storage endEditing];
        typingInto = outer;
    }

''' + s[j:]
a = '    [self _registerUndoForRange: range\n                      newLength: [string length]'
if s.count(a) != 1: sys.exit('selected')
s = s.replace(a, '    NSRange selected = [self selectedRange];\n' + a)
a = '''    if ([storage length] > 0 && ![[storage attributesAtIndex: 0 effectiveRange: NULL] isEqual: [self typingAttributes]])
        [storage setAttributes: [self typingAttributes] range: NSMakeRange(0, [storage length])];
'''
if s.count(a) != 1: sys.exit('setString attributes')
s = s.replace(a, '').replace('''    [storage beginEditing];
    [self _replaceCharactersInRange: NSMakeRange(0, [storage length])''', '''    [self _replaceCharactersInRange: NSMakeRange(0, [storage length])''').replace('''                useTypingAttributes: NO];
    [storage endEditing];
    NS_EXTRA(NSTextView, self)->_programmaticChange--;''', '''                useTypingAttributes: NO];
    NS_EXTRA(NSTextView, self)->_programmaticChange--;''')
# the text before the insertion point gives the typing attributes, at the start of a paragraph the text behind it
a = '''            if (min > 0 && rangeLength == 0) {'''
if s.count(a) != 1: sys.exit('paragraph start')
s = s.replace(a, '''            if (min > 0 && rangeLength == 0 && (min >= length || [[[self textStorage] string] characterAtIndex: min - 1] != '\\n')) {''')
# the movements tell the delegate also when nothing is left to move over
s, n = _re.subn(r'(- \(void\) moveWordBackward: sender \{\n    NSRange range = \[self selectedRange\];\n\n)    if \(range\.location > 0\) \{\n(.*?)\n    \}\n\}\n', lambda m: m[1] + '    if (range.location > 0) {\n' + m[2].replace('\n        [self _setAndScrollToRange: range];', '') + '\n    }\n    range.length = 0;\n    [self _setAndScrollToRange: range];\n}\n', s, flags=_re.S)
print('moveWordBackward', n)
open(p, 'w').write(s)
q = f'{root}/src/external/cocotron/AppKit/NSTextView.subproj/NSUndoTextOperation.m'; s = open(q).read()
a = '''    [_attributes restoreAttributesOfTextStorage: textStorage];

    [[self firstTextViewForTextStorage: textStorage] didChangeText];
'''
if s.count(a) != 1: sys.exit('attributes undo')
open(q, 'w').write(s.replace(a, '    [_attributes restoreAttributesOfTextStorage: textStorage];\n'))

# ---- storage: new text continues the first replaced character, else the one before it; a change of attributes is one edit
sub(L + 'NSTextStorage_concrete.m', [('''    [self->_string replaceCharactersInRange: range withString: string];

    // NSRangeEntriesDump(self->_rangeToAttributes);
''', '''    NSUInteger oldLength = [self->_string length];
    NSDictionary *continued = nil;
    if (oldLength > 0 && [string length] > 0)
        continued = [[[self attributesAtIndex: range.length > 0 || range.location == 0 ? range.location : range.location - 1
                               effectiveRange: NULL] retain] autorelease];
    [self->_string replaceCharactersInRange: range withString: string];

    // NSRangeEntriesDump(self->_rangeToAttributes);
'''), ('''                           [NSDictionary dictionary]);

    NSRangeEntriesVerify(self->_rangeToAttributes, [self length]);

    return delta;
}

static inline void setAttributes(''', '''                           [NSDictionary dictionary]);
    if (continued != nil) {
        NSRange written = NSMakeRange(range.location, [string length]);
        NSRangeEntriesDivideAndConquer(self->_rangeToAttributes, written);
        NSRangeEntryInsert(self->_rangeToAttributes, written, continued);
    }

    NSRangeEntriesVerify(self->_rangeToAttributes, [self length]);

    return delta;
}

static inline void setAttributes('''), ('''- (void) setAttributes: (NSDictionary *) attributes range: (NSRange) range {''', '''- (void) addAttribute: (NSString *) name value: (id) value range: (NSRange) range {
    [self beginEditing];
    [super addAttribute: name value: value range: range];
    [self endEditing];
}

- (void) addAttributes: (NSDictionary *) attributes range: (NSRange) range {
    [self beginEditing];
    [super addAttributes: attributes range: range];
    [self endEditing];
}

- (void) removeAttribute: (NSString *) name range: (NSRange) range {
    [self beginEditing];
    [super removeAttribute: name range: range];
    [self endEditing];
}

- (void) setAttributes: (NSDictionary *) attributes range: (NSRange) range {''')])
p = f'{root}/src/{T}'; s = open(p).read()
i = s.index("    // The new text starts from the view's own attributes: typing attributes that earlier"); j = s.index('    NS_EXTRA(NSTextView, self)->_programmaticChange++;', i)
s = s[:i] + s[j:]
def one(a, b):
    global s
    if s.count(a) != 1: sys.exit(f'{s.count(a)} places: {a[:80]}')
    s = s.replace(a, b)
one('''    [self _replaceCharactersInRange: range withString: changed useTypingAttributes: NO];
    [self didChangeText];
    [self setSelectedRange: NSMakeRange(range.location, [changed length])];''', '''    [self _registerUndoForRange: range newLength: [changed length] typing: NO marked: NO];
    [NS_EXTRA(NSTextView, self)->_textStorage replaceCharactersInRange: range withString: changed];
    [self didChangeText];
    [self setSelectedRange: NSMakeRange(range.location, [changed length])];''')
one('    [self _replaceCharactersInRange: range withString: swapped useTypingAttributes: NO];\n', '''    [self _registerUndoForRange: range newLength: [swapped length] typing: NO marked: NO];
    [NS_EXTRA(NSTextView, self)->_textStorage replaceCharactersInRange: range withAttributedString: swapped];
''')
one('''    if (attributed != nil) {
        NSRange selection = [self selectedRange];
        if (![self shouldChange''', '''    if (attributed != nil && NS_EXTRA(NSTextView, self)->_isRichText) {
        NSRange selection = [self selectedRange];
        if (![self shouldChange''')
one('''        [self setSelectedRange: NSMakeRange(selection.location + [attributed length], 0)];
        [self didChangeText];
        return YES;''', '''        [self didChangeText];
        return YES;''')
one('''    NSString *string = [pasteboard stringForType: type];
    if (string == nil)
        return NO;
    // This is a step''', '''    NSString *string = attributed != nil ? [attributed string] : [pasteboard stringForType: type];
    if (string == nil)
        return NO;
    // This is a step''')
# Set Font
n = s.index('- (void) changeFont: sender {'); m = s.index('\n}\n', n); k = s[n:m]
k = k.replace('''                [self setFont: font];
''', '''                [self setFont: font];
                [[self undoManager] setActionName: actionName(@"Set Font")];
''').replace('''            [NS_EXTRA(NSTextView, self)->_textStorage endEditing];
''', '''            [NS_EXTRA(NSTextView, self)->_textStorage endEditing];
            if (NS_EXTRA(NSTextView, self)->_allowsUndo)
                [[self undoManager] setActionName: actionName(@"Set Font")];
''')
if k.count('Set Font') < 2: sys.exit('Set Font')
s = s[:n] + k + s[m:]
open(p, 'w').write(s)

# ---- cut, copy and paste name their step; copying nothing empties the pasteboard
s = open(p).read()
i = s.index('- (void) cut: sender {'); j = s.index('- (void) paste: sender {', i)
s = s[:i] + '''// QUIRK: cutting without a selection still makes a step named Cut, and copying without one leaves an empty pasteboard. Evidence:
// black-box observation on macOS 27.3.1 (tier 2).
- (void) cut: sender {
    NSRange range = [self selectedRange];
    if (range.length > 0) {
        // QUIRK: the selection is copied even if the delegate refuses the change or the view cannot be edited.
        // Evidence and test: see -_beginEditing.
        [self writeSelectionToPasteboard: [NSPasteboard generalPasteboard]
                                   types: [self writablePasteboardTypes]];

        if (![self isEditable] || ![self _commandShouldChangeTextInRange: range replacementString: @""])
            return;

        [self _replaceCharactersInRange: range withString: @""];
        [self didChangeText];
    }
    if ([self isEditable] && NS_EXTRA(NSTextView, self)->_allowsUndo)
        [[self undoManager] setActionName: actionName(@"Cut")];
}

- (void) copy: sender {
    if ([self selectedRange].length > 0) {
        [self writeSelectionToPasteboard: [NSPasteboard generalPasteboard]
                                   types: [self writablePasteboardTypes]];
    } else {
        [[NSPasteboard generalPasteboard] clearContents];
    }
}

''' + s[j:]
open(p, 'w').write(s)
C = 'external/cocotron/AppKit/NSTextView.subproj/NSTextViewCommands.m'
sub(C, [('''    [self _replaceCharactersInRange: selection
                         withString: string
                useTypingAttributes: NO];
    [self didChangeText];
''', '''    [self _replaceCharactersInRange: selection
                         withString: string
                useTypingAttributes: NO];
    [self didChangeText];
    if ([self allowsUndo])
        [[self undoManager] setActionName: NSLocalizedStringFromTableInBundle(@"Paste", @"UndoManager", [NSBundle bundleForClass: [NSTextView class]], nil)];
''')])

# ---- menus: what an interface file says about an item and was dropped
sub('external/cocotron/AppKit/NSMenu.subproj/NSMenuItem.m', [('''        NS_EXTRA(NSMenuItem, self)->_hidden = [keyed decodeBoolForKey: @"NSIsHidden"];
''', '''        NS_EXTRA(NSMenuItem, self)->_hidden = [keyed decodeBoolForKey: @"NSIsHidden"];
        // Applications find their items by it when they validate them.
        NS_EXTRA(NSMenuItem, self)->_identifier = [[keyed decodeObjectForKey: @"NSMenuItemIdentifier"] copy];
        NS_EXTRA(NSMenuItem, self)->_alternate = [keyed decodeBoolForKey: @"NSIsAlternate"];
'''), ('''    [coder encodeInt: NS_EXTRA(NSMenuItem, self)->_tag forKey: @"NSTag"];
''', '''    [coder encodeInt: NS_EXTRA(NSMenuItem, self)->_tag forKey: @"NSTag"];
    if (NS_EXTRA(NSMenuItem, self)->_identifier != nil)
        [coder encodeObject: NS_EXTRA(NSMenuItem, self)->_identifier forKey: @"NSMenuItemIdentifier"];
    if (NS_EXTRA(NSMenuItem, self)->_alternate)
        [coder encodeBool: YES forKey: @"NSIsAlternate"];
''')])

# ---- moving the insertion point and extending the selection (rules of a model that follows macOS 27.3.1 through random chains of commands)
p = f'{root}/src/{T}'; s = open(p).read()
def method(name, new):
    global s
    i = s.find('\n- (void) ' + name + ' sender {\n') + 1
    if i == 0: sys.exit('no method ' + name)
    j = s.index('\n}\n', i) + 3; s = s[:i] + new.strip('\n') + '\n' + s[j:]
one('''    if (stillSelecting == NO &&
        [[ranges objectAtIndex: 0] rangeValue].length == 0)
        NS_EXTRA''', '''    // A selection begins at its start, whatever was selected before. What extends it, or selects with the mouse, says otherwise afterwards.
    if (stillSelecting == NO)
        NS_EXTRA''')
one('''    [self setSelectedRange: selection affinity: affinity stillSelecting: NO];
    // The selection command that extended''', '''    [self setSelectedRange: selection affinity: affinity stillSelecting: NO];
    if (NSEqualRanges([self selectedRange], selection) && (anchor == selection.location || anchor == NSMaxRange(selection)))
        NS_EXTRA(NSTextView, self)->_selectionOrigin = anchor;
    // The selection command that extended''')
one('- (void) moveForwardAndModifySelection: sender {', '''// The end of the selection that the commands which extend it move: the one away from where the selection began.
- (NSUInteger) _movingEndOfSelection {
    NSRange range = [self selectedRange];
    return range.length > 0 && NS_EXTRA(NSTextView, self)->_selectionOrigin == NSMaxRange(range) ? range.location : NSMaxRange(range);
}

// QUIRK: a movement by lines, paragraphs or the document that passes the place where the selection began keeps what was selected:
// the selection then begins at its other end. Evidence: black-box observation on macOS 27.3.1 (tier 2).
- (void) _extendSelectionTo: (NSUInteger) to jumping: (BOOL) jumping {
    NSRange range = [self selectedRange];
    NSUInteger moving = [self _movingEndOfSelection], anchor = moving == range.location ? NSMaxRange(range) : range.location;

    if (range.location == NSNotFound)
        return;
    if (jumping && ((moving > anchor && to < anchor) || (moving < anchor && to > anchor)))
        anchor = moving;
    range = NSMakeRange(MIN(anchor, to), MAX(anchor, to) - MIN(anchor, to));
    [self _setAndScrollToRange: range upstream: to <= anchor];
    // A delegate can have chosen another selection.
    if (NSEqualRanges([self selectedRange], range))
        NS_EXTRA(NSTextView, self)->_selectionOrigin = anchor;
}

// The start of the line or paragraph of an insertion point and the end of its text, without the line break.
- (NSRange) _textOfLineAt: (NSUInteger) index wrapped: (BOOL) wrapped {
    NSString *string = [self string];
    NSUInteger start = 0, end = 0, text = 0;
    index = MIN(index, [string length]);
    [string getParagraphStart: &start end: &end contentsEnd: &text forRange: NSMakeRange(index, 0)];
    // Between the two characters of a line break.
    if (index > start && isLineBreakPair(string, index - 1))
        return NSMakeRange(index, 0);
    if (wrapped) {
        NSRange line = [self _lineOfInsertionPoint: index];
        start = MAX(start, line.location);
        text = MAX(start, MIN(text, NSMaxRange(line)));
    }
    return NSMakeRange(start, text - start);
}

- (void) moveForwardAndModifySelection: sender {''')
method('moveForwardAndModifySelection:', '''
- (void) moveForwardAndModifySelection: sender {
    [self _extendSelectionTo: endOfCharacterAt([self string], [self _movingEndOfSelection]) jumping: NO];
}''')
method('moveBackwardAndModifySelection:', '''
- (void) moveBackwardAndModifySelection: sender {
    [self _extendSelectionTo: startOfCharacterBefore([self string], [self _movingEndOfSelection]) jumping: NO];
}''')
method('moveToBeginningOfDocumentAndModifySelection:', '''
- (void) moveToBeginningOfDocumentAndModifySelection: sender {
    [self _extendSelectionTo: 0 jumping: YES];
}''')
method('moveToEndOfDocumentAndModifySelection:', '''
- (void) moveToEndOfDocumentAndModifySelection: sender {
    [self _extendSelectionTo: [[self string] length] jumping: YES];
}''')
for what, wrapped in (('Line', 'YES'), ('Paragraph', 'NO')):
    method(f'moveToBeginningOf{what}:', f'''
- (void) moveToBeginningOf{what}: sender {{
    [self _setAndScrollToRange: NSMakeRange([self _textOfLineAt: [self selectedRange].location wrapped: {wrapped}].location, 0)];
}}''')
    method(f'moveToEndOf{what}:', f'''
- (void) moveToEndOf{what}: sender {{
    [self _setAndScrollToRange: NSMakeRange(NSMaxRange([self _textOfLineAt: NSMaxRange([self selectedRange]) wrapped: {wrapped}]), 0)];
}}''')
for what in ('Line',):
    method(f'moveToBeginningOf{what}AndModifySelection:', '''
- (void) moveToBeginningOfLineAndModifySelection: sender {
    [self _extendSelectionTo: [self _textOfLineAt: [self _movingEndOfSelection] wrapped: YES].location jumping: YES];
}''')
    method(f'moveToEndOf{what}AndModifySelection:', '''
- (void) moveToEndOfLineAndModifySelection: sender {
    [self _extendSelectionTo: NSMaxRange([self _textOfLineAt: [self _movingEndOfSelection] wrapped: YES]) jumping: YES];
}''')
method('moveParagraphBackwardAndModifySelection:', '''
- (void) moveParagraphBackwardAndModifySelection: sender {
    NSUInteger from = [self _movingEndOfSelection], to = [self _textOfLineAt: from wrapped: NO].location;
    if (to == from && from > 0)
        to = [self _textOfLineAt: from - 1 wrapped: NO].location;
    [self _extendSelectionTo: to jumping: YES];
}

- (void) moveToBeginningOfParagraphAndModifySelection: sender {
    [self _extendSelectionTo: [self _textOfLineAt: [self _movingEndOfSelection] wrapped: NO].location jumping: YES];
}

- (void) moveToEndOfParagraphAndModifySelection: sender {
    [self _extendSelectionTo: NSMaxRange([self _textOfLineAt: [self _movingEndOfSelection] wrapped: NO]) jumping: YES];
}

- (void) selectLine: sender {
    NSRange range = [self selectedRange];
    if (range.location == NSNotFound)
        return;
    range = [self _lineOfInsertionPoint: range.location];
    [self setSelectedRange: range];
    [self scrollRangeToVisible: range];
}''')
method('moveParagraphForwardAndModifySelection:', '''
- (void) moveParagraphForwardAndModifySelection: sender {
    NSUInteger from = [self _movingEndOfSelection], to = NSMaxRange([self _textOfLineAt: from wrapped: NO]);
    if (to == from)
        to = NSMaxRange([self _textOfLineAt: endOfCharacterAt([self string], from) wrapped: NO]);
    [self _extendSelectionTo: to jumping: YES];
}''')
method('deleteToBeginningOfLine:', '''
- (void) deleteToBeginningOfLine: sender {
    NSRange range = [self selectedRange];

    if (range.length == 0) {
        NSUInteger start = [self _textOfLineAt: range.location wrapped: YES].location;
        range = NSMakeRange(start, range.location - start);
    }
    [self _killRange: range kind: NSTextViewKillLine];
}''')
for a in ('BeginningOfParagraphAndModify', 'EndOfParagraphAndModify'):
    if s.count(f'- (void) moveTo{a}Selection: sender {{') != 1 or s.count(f'- (void) moveTo{a}Selection: (id) sender') : print('twice', a)
open(p, 'w').write(s)

s = open(p).read()
for a, yes in (('Forward', 'YES'), ('Backward', 'NO')):
    method(f'moveWord{a}AndModifySelection:', f'''
- (void) moveWord{a}AndModifySelection: sender {{
    [self _extendSelectionTo: [NS_EXTRA(NSTextView, self)->_textStorage nextWordFromIndex: [self _movingEndOfSelection] forward: {yes}] jumping: YES];
}}''')
one('''    if (range.location < [[NS_EXTRA(NSTextView, self)->_textStorage string] length])
        range.location = [NS_EXTRA(NSTextView, self)->_textStorage nextWordFromIndex: range.location
''', '''    range.location = NSMaxRange(range);
    if (range.location < [[NS_EXTRA(NSTextView, self)->_textStorage string] length])
        range.location = [NS_EXTRA(NSTextView, self)->_textStorage nextWordFromIndex: range.location
''')
open(p, 'w').write(s)

# ---- undo, what the complete rules added: the count, and redoing keeps the mark of an action that can be thrown away
q = f'{root}/src/{F}src/NSUndoGroup.m'; s = open(q).read(); i = s.index('// The closed groups among the items of this group.'); j = s.index('\n}\n', i) + 3
s = s[:i] + '''// The closed groups that stand so many levels below the items of this group.
- (NSUInteger) closedGroupCountAtDepth: (NSUInteger) depth {
    NSUInteger count = 0;
    for (id item in _invocations)
        if ([item isKindOfClass: [NSUndoGroup class]])
            count += depth == 0 ? 1 : [item closedGroupCountAtDepth: depth - 1];
    return count;
}
''' + s[j:]; open(q, 'w').write(s)
sub(F + 'include/Foundation/NSUndoGroup.h', [('- (NSUInteger) closedGroupCount;', '- (NSUInteger) closedGroupCountAtDepth: (NSUInteger) depth;')])
q = f'{root}/src/{P}'; s = open(q).read(); i = s.index('// What undoNestedGroup can undo from here'); j = s.index('- (NSUInteger)redoCount', i)
s = s[:i] + '''// QUIRK: with a group open this is the number of closed groups one level below it, in the whole history. Evidence: black-box
// observation on macOS 27.3.1 (tier 2).
- (NSUInteger)undoCount
{
    NSUndoGroup *open = NS_EXTRA(NSUndoManager, self)->_currentGroup;
    if (open == nil)
        return [_undoStack count];
    NSUInteger level = [self groupingLevel], count = 0, depth = 0;
    for (NSUndoGroup *group in _undoStack)
        count += [group closedGroupCountAtDepth:level - 1];
    for (; open != nil; open = [open parentGroup], depth++)
        count += [open closedGroupCountAtDepth:depth];
    return count;
}
''' + s[j:]
s = s.replace('''@interface NSUndoManager (DarlingUndoGroups)''', '''__attribute__((visibility("hidden")))
void _NSUndoGroupSetDiscardable(id group, BOOL discardable)
{
    objc_setAssociatedObject(group, &DarlingUndoDiscardableKey, [NSNumber numberWithBool:discardable], OBJC_ASSOCIATION_RETAIN_NONATOMIC);
}

@interface NSUndoManager (DarlingUndoGroups)'''); open(q, 'w').write(s)
sub(U, [('extern BOOL _NSUndoGroupIsDiscardable(id group) __attribute__((visibility("hidden")));', '''extern BOOL _NSUndoGroupIsDiscardable(id group) __attribute__((visibility("hidden")));
extern void _NSUndoGroupSetDiscardable(id group, BOOL discardable) __attribute__((visibility("hidden")));'''),
('''    [[group outermostGroup] setName: name];
''', '''    [[group outermostGroup] setName: name];
    _NSUndoGroupSetDiscardable([group outermostGroup], info != nil);
'''), ('''    NSDictionary *info = [self _infoForGroup: source];

    [self _post: will];''', '''    NSDictionary *info = [self _infoForGroup: undoing && open != nil ? [open outermostGroup] : source];

    [self _post: will];''')])

# ---- Undo and Redo in the menu say what they undo
sub('external/cocotron/AppKit/NSWindow.m', [('''    if ([item action] == @selector(undo:))
        return [[[self firstResponder] undoManager] canUndo];
    if ([item action] == @selector(redo:))
        return [[[self firstResponder] undoManager] canRedo];
''', '''    if ([item action] == @selector(undo:)) {
        NSUndoManager *manager = [[self firstResponder] undoManager];
        [item setTitle: manager != nil ? [manager undoMenuItemTitle] : @"Undo"];
        return [manager canUndo];
    }
    if ([item action] == @selector(redo:)) {
        NSUndoManager *manager = [[self firstResponder] undoManager];
        [item setTitle: manager != nil ? [manager redoMenuItemTitle] : @"Redo"];
        return [manager canRedo];
    }
''')])
s = open(p).read()
one('''    if ([self isEditable] && NS_EXTRA(NSTextView, self)->_allowsUndo)
        [[self undoManager] setActionName: actionName(@"Cut")];''', '''    if (range.length == 0)
        [[NSPasteboard generalPasteboard] clearContents];
    if ([self isEditable] && NS_EXTRA(NSTextView, self)->_allowsUndo)
        [[self undoManager] setActionName: actionName(@"Cut")];''')
s = s.replace('''                [self setFont: font];
                [[self undoManager] setActionName: actionName(@"Set Font")];
''', '''                [self setFont: font];
                if (all.length > 0 && NS_EXTRA(NSTextView, self)->_allowsUndo)
                    [[self undoManager] setActionName: actionName(@"Set Font")];
''')
open(p, 'w').write(s)
