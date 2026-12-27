// Two models in one program describe the same class of managed objects (a copy of the model, a newer version of it): what +entity,
// -initWithContext:, +fetchRequest and inserting by name do then, in each order of loading, and after one of them has gone.
// clang -framework Cocoa -framework CoreData
#import <CoreData/CoreData.h>
#import <Cocoa/Cocoa.h>
#include <stdio.h>
#include <spawn.h>
#include <string.h>
#include <sys/wait.h>

// each case in a program of its own: models that are left over from another case would change the answers
static int which, now;
#define CASE(name) (now++ == which && printf("-- %s\n", name))
extern char **environ;

@interface Thing : NSManagedObject
@end
@implementation Thing
@end
@interface Other : Thing
@end
@implementation Other
@end

static NSManagedObjectModel *model(NSString *mark, BOOL sub) {
    NSEntityDescription *e = [[[NSEntityDescription alloc] init] autorelease], *s = [[[NSEntityDescription alloc] init] autorelease];
    NSAttributeDescription *a = [[[NSAttributeDescription alloc] init] autorelease];
    [a setName: @"title"];
    [a setAttributeType: NSStringAttributeType];
    [a setOptional: YES];
    [e setName: @"Thing"];
    [e setManagedObjectClassName: @"Thing"];
    [e setProperties: @[ a ]];
    [e setUserInfo: @{ @"mark" : mark }];
    [s setName: @"Other"];
    [s setManagedObjectClassName: @"Other"];
    [s setUserInfo: @{ @"mark" : mark }];
    if (sub) [e setSubentities: @[ s ]];
    NSManagedObjectModel *m = [[NSManagedObjectModel alloc] init];
    [m setEntities: sub ? @[ e, s ] : @[ e ]];
    return m;
}
static NSManagedObjectContext *context(NSManagedObjectModel *m) {
    NSPersistentStoreCoordinator *c = [[NSPersistentStoreCoordinator alloc] initWithManagedObjectModel: m];
    [c addPersistentStoreWithType: NSInMemoryStoreType configuration: nil URL: nil options: nil error: NULL];
    NSManagedObjectContext *x = [[NSManagedObjectContext alloc] initWithConcurrencyType: NSMainQueueConcurrencyType];
    [x setPersistentStoreCoordinator: c];
    return x;
}
static void say(const char *what, id (^block)(void)) {
    @try {
        id r = block();
        NSEntityDescription *e = [r isKindOfClass: [NSManagedObject class]] ? [r entity] : r;
        if ([r isKindOfClass: [NSFetchRequest class]]) printf("%s: request for %s\n", what, [[r entityName] UTF8String]);
        else printf("%s: %s of model %s\n", what, r ? [NSStringFromClass([r class]) UTF8String] : "nil", r ? [[[e userInfo] objectForKey: @"mark"] UTF8String] : "-");
    } @catch (NSException *x) { printf("%s: raises %s: %s\n", what, [[x name] UTF8String], [[x reason] UTF8String]); }
}
static void all(NSManagedObjectContext *a, NSManagedObjectContext *b) {
    say("+entity", ^id { return [Thing entity]; });
    say("+fetchRequest", ^id { return [Thing fetchRequest]; });
    if (a) say("initWithContext: first", ^id { return [[[Thing alloc] initWithContext: a] autorelease]; });
    if (b) say("initWithContext: second", ^id { return [[[Thing alloc] initWithContext: b] autorelease]; });
    if (a) say("insert by name, first", ^id { return [NSEntityDescription insertNewObjectForEntityForName: @"Thing" inManagedObjectContext: a]; });
    if (b) say("insert by name, second", ^id { return [NSEntityDescription insertNewObjectForEntityForName: @"Thing" inManagedObjectContext: b]; });
    say("+entity again", ^id { return [Thing entity]; });
}
int main(int argc, char **argv) {
    setvbuf(stdout, NULL, _IOLBF, 0);
    if (argc < 2) {
        for (int i = 0; i < 12; i++) {
            char number[8];
            char *args[] = {argv[0], number, NULL};
            pid_t child;
            int status = 0;
            snprintf(number, sizeof(number), "%d", i);
            if (posix_spawn(&child, argv[0], NULL, NULL, args, environ) == 0) waitpid(child, &status, 0);
            if (status) printf("ended with %d\n", status);
        }
        return 0;
    }
    which = atoi(argv[1]);
    @autoreleasepool {
        if (CASE("none")) all(nil, nil);
        if (CASE("one without a coordinator")) { model(@"A", NO); all(nil, nil); }
        if (CASE("one")) all(context(model(@"A", NO)), nil);
        if (CASE("two, both in use")) { NSManagedObjectContext *a = context(model(@"A", NO)), *b = context(model(@"B", NO)); all(a, b); }
        if (CASE("two, the second not in use")) { NSManagedObjectContext *a = context(model(@"A", NO)); model(@"B", NO); all(a, nil); }
        if (CASE("two, the first not in use")) { model(@"B", NO); NSManagedObjectContext *a = context(model(@"A", NO)); all(a, nil); }
        if (CASE("the same model twice")) { NSManagedObjectModel *m = model(@"A", NO); all(context(m), context(m)); }
        if (CASE("a copy")) { NSManagedObjectModel *m = model(@"A", NO); all(context(m), context([m copy])); }
        if (CASE("one gone")) {
            NSManagedObjectModel *m = model(@"A", NO);
            @autoreleasepool { NSManagedObjectContext *x = context(m); NSPersistentStoreCoordinator *c = [x persistentStoreCoordinator]; [x reset]; [x release]; [c release]; [m release]; }
            all(context(model(@"B", NO)), nil);
        }
        if (CASE("two, the first made by name")) {
            NSManagedObjectContext *a = context(model(@"A", NO)), *b = context(model(@"B", NO));
            say("insert by name, second", ^id { return [NSEntityDescription insertNewObjectForEntityForName: @"Thing" inManagedObjectContext: b]; });
            all(a, b);
        }
        if (CASE("two, the second context first")) {
            NSManagedObjectContext *a = context(model(@"A", NO)), *b = context(model(@"B", NO));
            say("initWithContext: second", ^id { return [[[Thing alloc] initWithContext: b] autorelease]; });
            all(a, b);
        }
        if (CASE("with a subentity")) {
            NSManagedObjectContext *a = context(model(@"A", YES)), *b = context(model(@"B", YES));
            say("subclass +entity", ^id { return [Other entity]; });
            say("subclass initWithContext:", ^id { return [[[Other alloc] initWithContext: b] autorelease]; });
            say("NSManagedObject +entity", ^id { return [NSManagedObject entity]; });
            all(a, b);
        }
    }
    return 0;
}
