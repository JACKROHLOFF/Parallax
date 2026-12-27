// test_plan.m: does the recorder give macOS's answers exactly where an experiment's plan says so (teach.h, SEAM_PLAN)? The program starts itself again with the recorder in it, in the sandbox of cloud/t.sh.
// SEAM_LIBRARY: the recorder (/Volumes/SystemRoot/probes/seam-next.dylib)
#import <Foundation/Foundation.h>
#include <dlfcn.h>
#include <spawn.h>
#include <stdio.h>
#include <sys/wait.h>
extern char **environ;
static int failures;
static void is(const char *what, NSString *got, NSString *wanted) {
	BOOL ok = [got isEqualToString:wanted]; if (!ok) failures++;
	printf("%s %s%s%s\n", ok ? "ok" : "FAIL", what, ok ? "" : ": got ", ok ? "" : [[NSString stringWithFormat:@"%@, expected %@", got, wanted] UTF8String]);
}
static NSString *child(const char *me, NSDictionary *more) {
	NSMutableDictionary *env = [[[[NSProcessInfo processInfo] environment] mutableCopy] autorelease]; [env addEntriesFromDictionary:more];
	NSTask *t = [[[NSTask alloc] init] autorelease]; NSPipe *p = [NSPipe pipe]; [t setLaunchPath:[NSString stringWithUTF8String:me]]; [t setArguments:@[ @"child" ]]; [t setEnvironment:env]; [t setStandardOutput:p]; [t launch];
	NSData *d = [[p fileHandleForReading] readDataToEndOfFile]; [t waitUntilExit]; return [[[NSString alloc] initWithData:d encoding:NSUTF8StringEncoding] autorelease];
}
int main(int n, char **a) {
	@autoreleasepool {
		if (n > 1) {
			void (*part)(const char *) = dlsym(RTLD_DEFAULT, "seam_part"); const char *parts[] = { "", "first [one:]", "second", "third [three:]" };
			for (int i = 0; i < 4; i++) {
				if (i && part) part(parts[i]);
				NSRange r = [@"one two" rangeOfString:@"two"]; double l = [[NSNumber numberWithInt:41] doubleValue];
				printf("%lu,%g ", (unsigned long)r.location, l);
			}
			return 0;
		}
		const char *library = getenv("SEAM_LIBRARY") ?: "/Volumes/SystemRoot/probes/seam-next.dylib"; NSString *at = @"/tmp/seam-plan-test"; [[NSFileManager defaultManager] removeItemAtPath:at error:NULL]; [[NSFileManager defaultManager] createDirectoryAtPath:at withIntermediateDirectories:YES attributes:nil error:NULL];
		NSString *file = [at stringByAppendingPathComponent:@"a.txt"], *lessons = [at stringByAppendingPathComponent:@"lessons"], *plan = [at stringByAppendingPathComponent:@"plan"];
		NSDictionary *ride = @{ @"DYLD_INSERT_LIBRARIES": [NSString stringWithUTF8String:library], @"SEAM": file, @"SEAM_MOST": @"20" };
		is("plain", child(a[0], ride), @"4,41 4,41 4,41 4,41 ");
		NSString *find = nil, *number = nil;
		for (NSString *line in [[NSString stringWithContentsOfFile:file encoding:NSUTF8StringEncoding error:NULL] componentsSeparatedByString:@"\n"]) {
			NSArray *p = [line componentsSeparatedByString:@"\t"]; if ([p count] < 7 || ![p[0] isEqual:@"m"]) continue;
			NSString *values = [@"\t" stringByAppendingString:[[p subarrayWithRange:NSMakeRange(6, [p count] - 6)] componentsJoinedByString:@"\t"]];
			if ([p[5] isEqual:@"rangeOfString:"]) find = values; if ([p[5] isEqual:@"doubleValue"]) number = values;
		}
		NSString *(^nobody)(NSString *) = ^(NSString *s) { return [[NSRegularExpression regularExpressionWithPattern:@"\\x02[0-9a-f]+" options:0 error:NULL] stringByReplacingMatchesInString:s options:0 range:NSMakeRange(0, [s length]) withTemplate:@""]; };  // which object it was
		find = find ? nobody(find) : nil; number = number ? nobody(number) : nil;
		if (!find || !number) { printf("FAIL the recording has no such calls\n"); return 1; }
		NSMutableString *l = [NSMutableString stringWithFormat:@"N\1%d\1\nL\1? rangeOfString:\1%@\1{5,3}\nN\1%d\1\nL\1? doubleValue\1%@\1" "42\n", 1, find, 2, number];
		[l appendFormat:@"N\1%d\1\nL\1third\2? doubleValue\1%@\1" "43\n", 3, number];  // in the third part macOS says something else
		[l writeToFile:lessons atomically:YES encoding:NSUTF8StringEncoding error:NULL];
		NSMutableDictionary *taught = [NSMutableDictionary dictionaryWithDictionary:ride]; taught[@"SEAM_TEACH"] = lessons;
		is("without a plan everything is given, and a part's own answer goes first", child(a[0], taught), @"5,42 5,42 5,42 5,43 ");
		taught[@"SEAM_FORCE"] = @"0"; is("compare only", child(a[0], taught), @"4,41 4,41 4,41 4,41 "); [taught removeObjectForKey:@"SEAM_FORCE"];
		taught[@"SEAM_PLAN"] = plan; NSString *(^with)(NSString *) = ^(NSString *s) { [s writeToFile:plan atomically:YES encoding:NSUTF8StringEncoding error:NULL]; return child(a[0], taught); };
		is("only what a line names", with(@"first\1-\1" "1\nsecond\1-\1" "2\n"), @"4,41 5,41 4,42 4,41 ");
		is("all but what a line names", with(@"\1+\1" "1\nthird\1+\1" "3\n"), @"4,42 4,41 4,41 5,41 ");
		is("* is every part without a line, but not the start", with(@"*\1+\1\nsecond\1-\1\n"), @"4,41 5,42 4,41 5,43 ");
		is("an empty plan gives nothing", with(@""), @"4,41 4,41 4,41 4,41 ");
		NSString *said = [NSString stringWithContentsOfFile:file encoding:NSUTF8StringEncoding error:NULL]; is("the recording names the question", [said rangeOfString:@"\t3\t1\n"].length ? @"yes" : @"no", @"yes");
	}
	printf(failures ? "FAILED %d\n" : "passed\n", failures); return failures != 0;
}
