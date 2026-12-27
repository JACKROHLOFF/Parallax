// The live list (NSFetchedResultsController) further: moved or changed, delegates that want a whole picture, limits. Beside coredata-everyday.m.
// What database apps use every day beyond fetch and save: an object by its id, refreshing, work on the coordinator, changes from another context, and the live list (NSFetchedResultsController) with its delegate.
#import <AppKit/AppKit.h>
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
@interface Snap : NSObject <NSFetchedResultsControllerDelegate> @end
@implementation Snap
- (void)controller:(NSFetchedResultsController *)c didChangeContentWithSnapshot:(NSDiffableDataSourceSnapshot *)x { printf("  snapshot %s sections %s items %d reloaded %d\n", s(x.className), [[x sectionIdentifiers] componentsJoinedByString:@","].UTF8String, (int)[x numberOfItems], [x respondsToSelector:@selector(reloadedItemIdentifiers)] ? (int)[[(id)x reloadedItemIdentifiers] count] : -1); }
- (void)controllerWillChangeContent:(NSFetchedResultsController *)c { printf("  snap: will change\n"); }
- (void)controllerDidChangeContent:(NSFetchedResultsController *)c { printf("  snap: did change\n"); }
@end
@interface Diff : NSObject <NSFetchedResultsControllerDelegate> @end
@implementation Diff
- (void)controller:(NSFetchedResultsController *)c didChangeContentWithDifference:(NSOrderedCollectionDifference *)x { printf("  difference +"); for (NSOrderedCollectionChange *k in x.insertions) printf(" %d(%d)", (int)k.index, k.associatedIndex == NSNotFound ? -1 : (int)k.associatedIndex); printf(" -"); for (NSOrderedCollectionChange *k in x.removals) printf(" %d(%d)", (int)k.index, k.associatedIndex == NSNotFound ? -1 : (int)k.associatedIndex); printf("\n"); }
- (void)controllerWillChangeContent:(NSFetchedResultsController *)c { printf("  diff: will change\n"); }
- (void)controllerDidChangeContent:(NSFetchedResultsController *)c { printf("  diff: did change\n"); }
@end
@interface Late : NSObject <NSFetchedResultsControllerDelegate> @end
@implementation Late
- (void)controllerDidChangeContent:(NSFetchedResultsController *)c { printf("  only did change, has %s\n", titles(c.fetchedObjects).UTF8String); }
- (NSString *)controller:(NSFetchedResultsController *)c sectionIndexTitleForSectionName:(NSString *)n { return [n stringByAppendingString:@"!"]; }
@end
int main(void) { @autoreleasepool {
    setvbuf(stdout, NULL, _IOLBF, 0); NSError *e = nil;
    NSEntityDescription *note = [NSEntityDescription new]; note.name = @"Note"; note.managedObjectClassName = @"NSManagedObject"; note.properties = @[at(@"title", NSStringAttributeType), at(@"kind", NSStringAttributeType)];
    NSManagedObjectModel *model = [NSManagedObjectModel new]; model.entities = @[note]; NSPersistentStoreCoordinator *co = [[NSPersistentStoreCoordinator alloc] initWithManagedObjectModel:model]; [co addPersistentStoreWithType:NSInMemoryStoreType configuration:nil URL:nil options:nil error:&e];
    NSManagedObjectContext *v = [[NSManagedObjectContext alloc] initWithConcurrencyType:NSMainQueueConcurrencyType]; v.persistentStoreCoordinator = co;
    NSManagedObject *a = add(v, @"a", @"x"), *b = add(v, @"b", @"y"), *c = add(v, @"c", @"x"); [v save:&e];
    NSFetchRequest *r = [NSFetchRequest fetchRequestWithEntityName:@"Note"]; r.sortDescriptors = @[[NSSortDescriptor sortDescriptorWithKey:@"title" ascending:YES]];
    NSFetchedResultsController *f = [[NSFetchedResultsController alloc] initWithFetchRequest:r managedObjectContext:v sectionNameKeyPath:nil cacheName:nil]; Told *told = [Told new]; f.delegate = told; [f performFetch:&e];
    printf("insert before, change b's kind\n"); NSManagedObject *z = add(v, @"0", @"x"); [b setValue:@"k" forKey:@"kind"]; [v processPendingChanges];
    printf("delete 0, rename b to b5\n"); [v deleteObject:z]; [b setValue:@"b5" forKey:@"title"]; [v processPendingChanges];
    printf("rename b5 to b6\n"); [b setValue:@"b6" forKey:@"title"]; [v processPendingChanges];
    printf("swap a and c\n"); [a setValue:@"y" forKey:@"title"]; [c setValue:@"0" forKey:@"title"]; [v processPendingChanges];
    printf("inserted and deleted at once\n"); z = add(v, @"q", @"x"); [v deleteObject:z]; [v processPendingChanges];
    printf("refresh an object\n"); [v save:&e]; [v refreshObject:b mergeChanges:NO]; [v processPendingChanges];
    printf("same value\n"); [b setValue:@"b6" forKey:@"title"]; [v processPendingChanges];
    f.delegate = nil; r.fetchLimit = 2; [f performFetch:&e]; f.delegate = told; printf("limit 2: %s\n", titles(f.fetchedObjects).UTF8String); add(v, @"1", @"x"); [v processPendingChanges]; printf("limit 2, now: %s\n", titles(f.fetchedObjects).UTF8String); r.fetchLimit = 0;
    Snap *snap = [Snap new]; f.delegate = snap; printf("snapshot: fetch\n"); [f performFetch:&e]; printf("snapshot: insert\n"); add(v, @"2", @"y"); [v processPendingChanges]; printf("snapshot: change\n"); [b setValue:@"m" forKey:@"kind"]; [v processPendingChanges];
    Diff *diff = [Diff new]; f.delegate = diff; printf("difference: fetch\n"); [f performFetch:&e]; printf("difference: insert\n"); add(v, @"3", @"y"); [v processPendingChanges]; printf("difference: change\n"); [b setValue:@"n" forKey:@"kind"]; [v processPendingChanges]; printf("difference: move\n"); [b setValue:@"zz" forKey:@"title"]; [v processPendingChanges];
    Late *late = [Late new]; f.delegate = late; printf("late\n"); add(v, @"4", @"y"); [v processPendingChanges];
    NSFetchedResultsController *g = [[NSFetchedResultsController alloc] initWithFetchRequest:r managedObjectContext:v sectionNameKeyPath:@"kind" cacheName:@"cache"]; g.delegate = late; printf("sections not sorted by them %d\n", [g performFetch:&e]); sections(g); printf("cache %s key %s\n", s(g.cacheName), s(g.sectionNameKeyPath));
    NSFetchedResultsController *h = [[NSFetchedResultsController alloc] initWithFetchRequest:r managedObjectContext:v sectionNameKeyPath:nil cacheName:nil]; [h performFetch:&e]; printf("no delegate, before %d", (int)h.fetchedObjects.count); add(v, @"5", @"y"); [v processPendingChanges]; printf(" after %d\n", (int)h.fetchedObjects.count);
    printf("object that isn't there %s\n", s([h indexPathForObject:model])); r.entity = nil; T("wrong entity", { NSFetchRequest *q = [NSFetchRequest fetchRequestWithEntityName:@"Nothing"]; q.sortDescriptors = r.sortDescriptors; NSFetchedResultsController *k = [[NSFetchedResultsController alloc] initWithFetchRequest:q managedObjectContext:v sectionNameKeyPath:nil cacheName:nil]; printf("wrong entity %d\n", [k performFetch:&e]); })
    T("no context", { printf("no context %d\n", [[NSFetchedResultsController alloc] initWithFetchRequest:r managedObjectContext:nil sectionNameKeyPath:nil cacheName:nil] != nil); })
} return 0; }
