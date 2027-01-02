WHY: NSTableView reads prototype cell nibs from NSTableViewArchivedReusableViewsKey but ignores the companion key NSTableViewCellPrototypeNibExternalObjects, which maps each cell identifier to a dictionary of placeholder names → external objects (e.g. the scene's view controller). When makeViewWithIdentifier:owner: instantiates a prototype nib, it calls instantiateWithOwner:topLevelObjects: without that external name table, so NSNibExternalObjectPlaceholder cannot resolve placeholders like "UpstreamPlaceholder-1" and raises. The fix adds the missing ivar to the extra structure, decodes the external-objects dictionary during initWithCoder:, initializes it in initWithFrame:, releases it in dealloc, and in makeViewWithIdentifier:owner: builds a name table merging the prototype's external objects with NSNibOwner/NSNibTopLevelObjects (only when owner is non-nil), then uses instantiateNibWithExternalNameTable:. No extra retains are added beyond what the archive contains, so any cycle between the external objects and the table view's controller is only what the archive itself creates.

### FILE: src/external/cocotron/AppKit/include/AppKit/NSTableView.h
<<<<<<< SEARCH
        NSMutableDictionary *_registeredNibs;
        NSMutableDictionary *_cellViews;    // views in the table, keyed by cell position
        NSMutableDictionary *_reuseQueues;  // identifier -> views waiting for reuse
        NSMutableDictionary *_rowViews;     // row -> NSTableRowView in the table
=======
        NSMutableDictionary *_registeredNibs;
        NSMutableDictionary *_prototypeNibExternalObjects; // cell identifier -> placeholder name -> object
        NSMutableDictionary *_cellViews;    // views in the table, keyed by cell position
        NSMutableDictionary *_reuseQueues;  // identifier -> views waiting for reuse
        NSMutableDictionary *_rowViews;     // row -> NSTableRowView in the table
>>>>>>> REPLACE

### FILE: src/external/cocotron/AppKit/NSTableView.m
<<<<<<< SEARCH
        NS_EXTRA(NSTableView, self)->_registeredNibs = [[NSMutableDictionary alloc] init];
        // The cell views drawn into a view-based table in Interface Builder
        // are archived as one nib per view identifier, for
        // -makeViewWithIdentifier:owner: to make the views from, as if they
        // had been registered with -registerNib:forIdentifier:.
        // Test: tests/appkit-table-archived-cell-views.m
        id reusableViews = [keyed decodeObjectForKey: @"NSTableViewArchivedReusableViewsKey"];
        if ([reusableViews isKindOfClass: [NSDictionary class]]) {
            for (id identifier in reusableViews) {
                id nib = [reusableViews objectForKey: identifier];

                if ([identifier isKindOfClass: [NSString class]] && [nib isKindOfClass: [NSNib class]])
                    [NS_EXTRA(NSTableView, self)->_registeredNibs setObject: nib forKey: identifier];
            }
        }
        NS_EXTRA(NSTableView, self)->_cellViews = [[NSMutableDictionary alloc] init];
=======
        NS_EXTRA(NSTableView, self)->_registeredNibs = [[NSMutableDictionary alloc] init];
        // The cell views drawn into a view-based table in Interface Builder
        // are archived as one nib per view identifier, for
        // -makeViewWithIdentifier:owner: to make the views from, as if they
        // had been registered with -registerNib:forIdentifier:.
        // Test: tests/appkit-table-archived-cell-views.m
        id reusableViews = [keyed decodeObjectForKey: @"NSTableViewArchivedReusableViewsKey"];
        if ([reusableViews isKindOfClass: [NSDictionary class]]) {
            for (id identifier in reusableViews) {
                id nib = [reusableViews objectForKey: identifier];

                if ([identifier isKindOfClass: [NSString class]] && [nib isKindOfClass: [NSNib class]])
                    [NS_EXTRA(NSTableView, self)->_registeredNibs setObject: nib forKey: identifier];
            }
        }
        // External objects tables for prototype cell nibs (storyboards):
        // cell identifier -> dictionary of placeholder name -> object.
        id protoExtObjs = [keyed decodeObjectForKey: @"NSTableViewCellPrototypeNibExternalObjects"];
        if ([protoExtObjs isKindOfClass: [NSDictionary class]]) {
            NS_EXTRA(NSTableView, self)->_prototypeNibExternalObjects = [protoExtObjs retain];
        } else {
            NS_EXTRA(NSTableView, self)->_prototypeNibExternalObjects = [[NSMutableDictionary alloc] init];
        }
        NS_EXTRA(NSTableView, self)->_cellViews = [[NSMutableDictionary alloc] init];
>>>>>>> REPLACE

### FILE: src/external/cocotron/AppKit/NSTableView.m
<<<<<<< SEARCH
    NS_EXTRA(NSTableView, self)->_registeredNibs = [[NSMutableDictionary alloc] init];
    NS_EXTRA(NSTableView, self)->_cellViews = [[NSMutableDictionary alloc] init];
    NS_EXTRA(NSTableView, self)->_rowViews = [[NSMutableDictionary alloc] init];
        NS_EXTRA(NSTableView, self)->_reuseQueues = [[NSMutableDictionary alloc] init];
=======
    NS_EXTRA(NSTableView, self)->_registeredNibs = [[NSMutableDictionary alloc] init];
    NS_EXTRA(NSTableView, self)->_prototypeNibExternalObjects = [[NSMutableDictionary alloc] init];
    NS_EXTRA(NSTableView, self)->_cellViews = [[NSMutableDictionary alloc] init];
    NS_EXTRA(NSTableView, self)->_rowViews = [[NSMutableDictionary alloc] init];
        NS_EXTRA(NSTableView, self)->_reuseQueues = [[NSMutableDictionary alloc] init];
>>>>>>> REPLACE

### FILE: src/external/cocotron/AppKit/NSTableView.m
<<<<<<< SEARCH
    [NS_EXTRA(NSTableView, self)->_registeredNibs release];
    [NS_EXTRA(NSTableView, self)->_cellViews release];
    [NS_EXTRA(NSTableView, self)->_rowViews release];
    [NS_EXTRA(NSTableView, self)->_reuseQueues release];
=======
    [NS_EXTRA(NSTableView, self)->_registeredNibs release];
    [NS_EXTRA(NSTableView, self)->_prototypeNibExternalObjects release];
    [NS_EXTRA(NSTableView, self)->_cellViews release];
    [NS_EXTRA(NSTableView, self)->_rowViews release];
    [NS_EXTRA(NSTableView, self)->_reuseQueues release];
>>>>>>> REPLACE

### FILE: src/external/cocotron/AppKit/NSTableView.m
<<<<<<< SEARCH
    NSNib *nib = [NS_EXTRA(NSTableView, self)->_registeredNibs objectForKey: identifier];
    NSArray *topLevelObjects = nil;

    if (nib == nil || ![nib instantiateWithOwner: owner topLevelObjects: &topLevelObjects])
        return nil;

    for (id object in topLevelObjects) {
        if ([object isKindOfClass: [NSView class]]) {
            if ([object identifier] == nil)
                [object setIdentifier: identifier];
            return object;
        }
    }
    return nil;
=======
    NSNib *nib = [NS_EXTRA(NSTableView, self)->_registeredNibs objectForKey: identifier];
    NSArray *topLevelObjects = nil;

    if (nib == nil)
        return nil;

    NSDictionary *protoExtTable = [NS_EXTRA(NSTableView, self)->_prototypeNibExternalObjects objectForKey: identifier];
    if (protoExtTable != nil) {
        NSMutableDictionary *nameTable = [NSMutableDictionary dictionaryWithDictionary: protoExtTable];
        if (owner != nil)
            [nameTable setObject: owner forKey: NSNibOwner];
        [nameTable setObject: [NSMutableArray array] forKey: NSNibTopLevelObjects];
        if (![nib instantiateNibWithExternalNameTable: nameTable])
            return nil;
        topLevelObjects = [nameTable objectForKey: NSNibTopLevelObjects];
    } else {
        if (![nib instantiateWithOwner: owner topLevelObjects: &topLevelObjects])
            return nil;
    }

    for (id object in topLevelObjects) {
        if ([object isKindOfClass: [NSView class]]) {
            if ([object identifier] == nil)
                [object setIdentifier: identifier];
            return object;
        }
    }
    return nil;
>>>>>>> REPLACE
