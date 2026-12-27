// CFLAGS: -framework Foundation
// documented: reads what documented.py lists (documented.tsv, beside the program or in the folder of the run) and says for each class, method, property, function and constant whether the running system has it.
// The same program runs on a Mac: what a Mac lacks too is newer than that Mac, or was taken away.
#import <Foundation/Foundation.h>
#include <ctype.h>
#include <dlfcn.h>
#include <objc/runtime.h>
#include <stdio.h>

// Several classes hand out objects of a class below them (NSWorkspace, NSURLSession, NSAttributedString), so a method that only such a class has counts.
static BOOL answers(Class c, NSString *name, BOOL own) {
	SEL s = sel_registerName(name.UTF8String);
	if (own ? class_getClassMethod(c, s) != NULL : class_getInstanceMethod(c, s) != NULL) return YES;
	if (own) return NO;
	static Class *all;
	static unsigned count;
	static NSMutableDictionary<NSValue *, NSMutableArray *> *below;
	if (!below) {
		below = [NSMutableDictionary dictionary];
		all = objc_copyClassList(&count);
		for (unsigned i = 0; i < count; i++)
			for (Class up = class_getSuperclass(all[i]); up; up = class_getSuperclass(up)) {
				if (up == [NSObject class]) break;
				NSValue *key = [NSValue valueWithPointer:up];
				if (!below[key]) below[key] = [NSMutableArray array];
				[below[key] addObject:[NSValue valueWithPointer:all[i]]];
			}
	}
	for (NSValue *sub in below[[NSValue valueWithPointer:c]])
		if (class_getInstanceMethod((Class)sub.pointerValue, s)) return YES;
	return NO;
}

int main(int argc, char **argv) {
	@autoreleasepool {
		NSString *path = argc > 1 ? @(argv[1]) : @"/Volumes/SystemRoot/run-folder/documented.tsv";
		NSString *text = [NSString stringWithContentsOfFile:path encoding:NSUTF8StringEncoding error:NULL];
		if (!text) { fprintf(stderr, "no list at %s\n", path.UTF8String); return 2; }
		FILE *out = argc > 2 ? fopen(argv[2], "w") : stdout;
		NSMutableDictionary<NSString *, NSNumber *> *has = [NSMutableDictionary dictionary], *all = [NSMutableDictionary dictionary];
		// Everything is loaded first, so that the list of classes is whole.
		for (NSString *line in [text componentsSeparatedByString:@"\n"]) {
			NSArray<NSString *> *part = [line componentsSeparatedByString:@"\t"];
			if (part.count != 4 || all[part[1]]) continue;
			all[part[1]] = @0;
			dlopen([NSString stringWithFormat:@"/System/Library/Frameworks/%@.framework/%@", part[1], part[1]].fileSystemRepresentation, RTLD_LAZY | RTLD_GLOBAL);
		}
		for (NSString *line in [text componentsSeparatedByString:@"\n"]) {
			NSArray<NSString *> *part = [line componentsSeparatedByString:@"\t"];
			if (part.count != 4) continue;
			NSString *kind = part[0], *framework = part[1], *owner = part[2], *name = part[3];
			BOOL ok = NO;
			Class c = owner.length ? objc_getClass(owner.UTF8String) : Nil;
			if ([kind isEqual:@"class"]) ok = c != Nil;
			else if ([kind isEqual:@"method"]) ok = c && answers(c, name, NO);
			else if ([kind isEqual:@"class method"]) ok = c && answers(c, name, YES);
			else if ([kind isEqual:@"property"]) {
				NSString *is = [NSString stringWithFormat:@"is%@%@", [name substringToIndex:1].uppercaseString, [name substringFromIndex:1]];
				ok = c && (answers(c, name, NO) || answers(c, is, NO) || answers(c, name, YES) || answers(c, is, YES) || class_getProperty(c, name.UTF8String));
				// The names of notifications stand under a class in the documentation.
				ok = ok || (isupper(name.UTF8String[0]) && dlsym(RTLD_DEFAULT, name.UTF8String));
			} else ok = dlsym(RTLD_DEFAULT, name.UTF8String) != NULL;
			all[framework] = @(all[framework].intValue + 1);
			if (ok) has[framework] = @(has[framework].intValue + 1);
			fprintf(out, "%s\t%s\t%s\t%s\t%s\n", ok ? "has" : "lacks", kind.UTF8String, framework.UTF8String, owner.UTF8String, name.UTF8String);
		}
		if (out != stdout) fclose(out);
		for (NSString *framework in all) printf("%s: %d of %d\n", framework.UTF8String, has[framework].intValue, all[framework].intValue);
	}
	return 0;
}
