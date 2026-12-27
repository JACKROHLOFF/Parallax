// What database apps use every day beyond fetch and save: an object by its id, refreshing, work on the coordinator, changes from another context, and the live list (NSFetchedResultsController) with its delegate.
#import <CoreData/CoreData.h>
#define T(what, ...) @try { __VA_ARGS__ } @catch (NSException *e) { printf("%s raises %s: %.150s\n", what, e.name.UTF8String, e.reason.UTF8String); }
static const char *s(id x) { return x ? [[x description] UTF8String] : "nil"; }
static NSString *titles(id<NSFastEnumeration> a) { NSMutableArray *t = [NSMutableArray array]; for (id o in a) [t addObject:[o valueForKey:@"title"] ?: @"nil"]; return [t componentsJoinedByString:@" "]; }
@interface Told : NSObject <NSFetchedResultsControllerDelegate> @end
@implementation Told
- (void)controllerWillChangeContent:(NSFetchedResultsController *)c { printf("  will change, has %s\n", titles(c.fetchedObjects).UTF8String); }
- (void)controllerDidChangeContent:(NSFetchedResultsController *)c { printf("  did change, has %s\n", titles(c.fetchedObjects).UTF8String); }
- (void)controller:(NSFetchedResultsController *)c didChangeObject:(id)o atIndexPath:(NSIndexPath *)a forChangeType:(NSFetchedResultsChangeType)t newIndexPath:(NSIndexPath *)n { printf("  object %s type %d from %s to %s\n", s([o valueForKey:@"title"]), (int)t, a ? [NSString stringWithFormat:@"%d.%d", (int)[a indexAtPosition:0], (int)[a indexAtPosition:1]].UTF8String : "nil", n ? [NSString stringWithFormat:@"%d.%d", (int)[n indexAtPosition:0], (int)[n indexAtPosition:1]].UTF8String : "nil"); }
- (void)controller:(NSFetchedResultsController *)c didChangeSection:(id<NSFetchedResultsSectionInfo>)i atIndex:(NSUInteger)n forChangeType:(NSFetchedResultsChangeType)t { printf("  section %s at %d type %d with %d\n", s(i.name), (int)n, (int)t, (int)i.numberOfObjects); }
@end
static void sections(NSFetchedResultsController *c) { printf("  sections %d:", (int)c.sections.count); for (id<NSFetchedResultsSectionInfo> i in c.sections) printf(" [%s %s %d: %s]", s(i.name), s(i.indexTitle), (int)i.numberOfObjects, titles(i.objects).UTF8String); printf(" titles %s\n", [c.sectionIndexTitles componentsJoinedByString:@","].UTF8String); }
static NSAttributeDescription *at(NSString *n, NSAttributeType t) { NSAttributeDescription *a = [[NSAttributeDescription new] autorelease]; a.name = n; a.attributeType = t; a.optional = YES; return a; }
static NSManagedObject *add(NSManagedObjectContext *v, NSString *t, NSString *k) { NSManagedObject *o = [NSEntityDescription insertNewObjectForEntityForName:@"Note" inManagedObjectContext:v]; [o setValue:t forKey:@"title"]; [o setValue:k forKey:@"kind"]; return o; }
int main(void) { @autoreleasepool {
    setvbuf(stdout, NULL, _IOLBF, 0);
    NSEntityDescription *note = [NSEntityDescription new], *tag = [NSEntityDescription new]; note.name = @"Note"; tag.name = @"Tag"; note.managedObjectClassName = tag.managedObjectClassName = @"NSManagedObject";
    NSRelationshipDescription *tags = [NSRelationshipDescription new], *notes = [NSRelationshipDescription new]; tags.name = @"tags"; tags.destinationEntity = tag; tags.optional = YES; notes.name = @"note"; notes.destinationEntity = note; notes.maxCount = 1; notes.optional = YES; tags.inverseRelationship = notes; notes.inverseRelationship = tags;
    note.properties = @[at(@"title", NSStringAttributeType), at(@"kind", NSStringAttributeType), tags]; tag.properties = @[at(@"title", NSStringAttributeType), notes];
    NSManagedObjectModel *model = [NSManagedObjectModel new]; model.entities = @[note, tag];
    NSPersistentStoreCoordinator *co = [[NSPersistentStoreCoordinator alloc] initWithManagedObjectModel:model]; NSURL *url = [NSURL fileURLWithPath:[NSTemporaryDirectory() stringByAppendingPathComponent:[NSString stringWithFormat:@"everyday-%d.sqlite", getpid()]]];
    NSError *e = nil; [co addPersistentStoreWithType:NSSQLiteStoreType configuration:nil URL:url options:nil error:&e];
    NSManagedObjectContext *v = [[NSManagedObjectContext alloc] initWithConcurrencyType:NSMainQueueConcurrencyType]; v.persistentStoreCoordinator = co;
    NSManagedObject *a = add(v, @"a", @"x"), *b = add(v, @"b", @"y"), *c = add(v, @"c", @"x"); NSManagedObject *t1 = [NSEntityDescription insertNewObjectForEntityForName:@"Tag" inManagedObjectContext:v]; [t1 setValue:@"red" forKey:@"title"]; [[a mutableSetValueForKey:@"tags"] addObject:t1];
    printf("temporary: existing %d same %d\n", [v existingObjectWithID:a.objectID error:&e] != nil, [v existingObjectWithID:a.objectID error:&e] == a);
    [v save:&e]; NSManagedObjectID *ia = a.objectID, *ib = b.objectID;
    printf("ids of tags %d %d\n", (int)[a objectIDsForRelationshipNamed:@"tags"].count, [[a objectIDsForRelationshipNamed:@"tags"] containsObject:t1.objectID]);
    T("ids of a title", { printf("ids of a title %s\n", s([a objectIDsForRelationshipNamed:@"title"])); })
    NSManagedObjectContext *w = [[NSManagedObjectContext alloc] initWithConcurrencyType:NSPrivateQueueConcurrencyType]; w.persistentStoreCoordinator = co;
    [w performBlockAndWait:^{ NSError *x = nil; NSManagedObject *o = [w existingObjectWithID:ia error:&x]; printf("existing %s fault %d error %s again same %d\n", s([o valueForKey:@"title"]), o.isFault, s(x), o == [w existingObjectWithID:ia error:&x]);
        o = [w existingObjectWithID:ib error:&x]; printf("existing, not yet read: fault %d\n", o.isFault);
        [w deleteObject:o]; o = [w existingObjectWithID:ib error:&x]; printf("deleted here, not saved: %d deleted %d error %s %d\n", o != nil, o.isDeleted, s(x.domain), (int)x.code); [w save:&x]; x = nil; o = [w existingObjectWithID:ib error:&x]; printf("deleted and saved: %d %s %d\n", o != nil, s(x.domain), (int)x.code); }];
    T("existing nil", { e = nil; printf("existing nil: %s", s([v existingObjectWithID:nil error:&e])); printf(" %s %d\n", s(e.domain), (int)e.code); })
    [a setValue:@"a2" forKey:@"title"]; [v refreshAllObjects]; printf("after refresh all: a %s fault %d changed %d, c fault %d, registered %d\n", s([a valueForKey:@"title"]), a.isFault, a.hasChanges, c.isFault, (int)v.registeredObjects.count);
    [v rollback]; printf("rolled back a %s\n", s([a valueForKey:@"title"]));
    NSManagedObject *gone = b; e = nil; printf("b in the first context: existing %d", [v existingObjectWithID:ib error:&e] != nil); printf(" error %d deleted %d\n", (int)e.code, gone.isDeleted);
    __block int order = 0; [co performBlockAndWait:^{ order = order * 10 + 1; [co performBlockAndWait:^{ order = order * 10 + 2; }]; }]; dispatch_semaphore_t sem = dispatch_semaphore_create(0); [co performBlock:^{ order = order * 10 + 3; printf("coordinator block on main %d\n", [NSThread isMainThread]); dispatch_semaphore_signal(sem); }]; dispatch_semaphore_wait(sem, DISPATCH_TIME_FOREVER); printf("coordinator order %d\n", order);
    printf("name %s", s(co.name)); co.name = @"mine"; printf(" then %s; author %s", s(co.name), s(v.transactionAuthor)); v.transactionAuthor = @"me"; printf(" then %s; userInfo %d", s(v.transactionAuthor), (int)v.userInfo.count); v.userInfo[@"k"] = @1; printf(" then %d\n", (int)v.userInfo.count);
    v.mergePolicy = NSMergeByPropertyObjectTrumpMergePolicy; [v reset];
    NSFetchRequest *r = [NSFetchRequest fetchRequestWithEntityName:@"Note"]; T("no sorting", { printf("no sorting: %d\n", [[[NSFetchedResultsController alloc] initWithFetchRequest:r managedObjectContext:v sectionNameKeyPath:nil cacheName:nil] autorelease] != nil); })
    r.sortDescriptors = @[[NSSortDescriptor sortDescriptorWithKey:@"title" ascending:YES]];
    NSFetchedResultsController *f = [[NSFetchedResultsController alloc] initWithFetchRequest:r managedObjectContext:v sectionNameKeyPath:nil cacheName:nil]; Told *told = [Told new]; f.delegate = told;
    printf("before: objects %s sections %s titles %s same request %d\n", s(f.fetchedObjects), s(f.sections), s(f.sectionIndexTitles), f.fetchRequest == r); printf("fetch %d: %s\n", [f performFetch:&e], titles(f.fetchedObjects).UTF8String); sections(f);
    NSUInteger one[2] = {0, 1}; NSIndexPath *p = [NSIndexPath indexPathWithIndexes:one length:2]; printf("at 0.1 %s path %s\n", s([[f objectAtIndexPath:p] valueForKey:@"title"]), s([[f indexPathForObject:[f objectAtIndexPath:p]] isEqual:p] ? @"same" : @"other"));
    NSUInteger far[2] = {0, 9}; T("at 0.9", { printf("at 0.9 %s\n", s([f objectAtIndexPath:[NSIndexPath indexPathWithIndexes:far length:2]])); })
    printf("insert\n"); NSManagedObject *n = add(v, @"b", @"y"); [v processPendingChanges]; printf("rename to z\n"); [n setValue:@"z" forKey:@"title"]; [v processPendingChanges]; printf("change in place\n"); [n setValue:@"q" forKey:@"kind"]; [v processPendingChanges]; printf("save\n"); [v save:&e];
    printf("several at once\n"); add(v, @"0", @"x"); add(v, @"m", @"x"); [[f objectAtIndexPath:p] setValue:@"zz" forKey:@"title"]; [v processPendingChanges]; printf("delete\n"); [v deleteObject:n]; [v processPendingChanges]; printf("something else\n"); [NSEntityDescription insertNewObjectForEntityForName:@"Tag" inManagedObjectContext:v]; [v processPendingChanges]; [v save:&e];
    NSManagedObjectContext *u = [[NSManagedObjectContext alloc] initWithConcurrencyType:NSPrivateQueueConcurrencyType]; u.persistentStoreCoordinator = co; __block NSDictionary *ids = nil;
    [u performBlockAndWait:^{ NSError *x = nil; NSManagedObject *k = add(u, @"k", @"w"); NSManagedObject *o = [u existingObjectWithID:ia error:&x]; [o setValue:@"a9" forKey:@"title"]; [u save:&x]; ids = [@{NSInsertedObjectsKey: @[k.objectID], NSUpdatedObjectsKey: @[ia]} retain]; }];
    printf("merged by ids\n"); [NSManagedObjectContext mergeChangesFromRemoteContextSave:ids intoContexts:@[v]]; printf("now %s\n", titles(f.fetchedObjects).UTF8String);
    f.delegate = nil; r.predicate = [NSPredicate predicateWithFormat:@"kind == 'x'"]; printf("with a predicate %d: %s\n", [f performFetch:&e], titles(f.fetchedObjects).UTF8String); f.delegate = told; printf("leaves the predicate\n"); [f.fetchedObjects[0] setValue:@"y" forKey:@"kind"]; [v processPendingChanges];
    f.delegate = nil; r.predicate = nil; [v save:&e];
    r.sortDescriptors = @[[NSSortDescriptor sortDescriptorWithKey:@"kind" ascending:YES], [NSSortDescriptor sortDescriptorWithKey:@"title" ascending:YES]];
    NSFetchedResultsController *g = [[NSFetchedResultsController alloc] initWithFetchRequest:r managedObjectContext:v sectionNameKeyPath:@"kind" cacheName:nil]; [g performFetch:&e]; sections(g); g.delegate = told;
    printf("section goes and comes\n"); NSManagedObject *first = g.fetchedObjects[0]; [first setValue:@"new" forKey:@"kind"]; [v processPendingChanges]; sections(g);
    T("index of title X", { printf("index of X %d\n", (int)[g sectionForSectionIndexTitle:@"X" atIndex:0]); }) printf("index of the last %d\n", (int)[g sectionForSectionIndexTitle:g.sectionIndexTitles.lastObject atIndex:g.sectionIndexTitles.count - 1]); printf("title for %s %s %s\n", s([g sectionIndexTitleForSectionName:@"hello"]), s([g sectionIndexTitleForSectionName:@"élan"]), s([g sectionIndexTitleForSectionName:@""]));
    [NSFetchedResultsController deleteCacheWithName:nil];
    printf("reset\n"); [v reset]; printf("objects %d\n", (int)g.fetchedObjects.count);
    for (NSString *x in @[@"", @"-wal", @"-shm"]) unlink([url.path stringByAppendingString:x].UTF8String);
} return 0; }
