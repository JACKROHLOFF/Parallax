// Which texts LIKE, MATCHES, CONTAINS, BEGINSWITH, ENDSWITH, = and TOKENMATCHES accept: patterns against texts, with every option.
// Build: clang -framework Foundation predicate-text-matching.m
#import <Foundation/Foundation.h>
#include <sys/wait.h>
#include <unistd.h>
static NSString *shown(NSString *s) { s = [s stringByReplacingOccurrencesOfString:@"\n" withString:@"\\n"]; return s.length > 150 ? [s substringToIndex:150] : s; }
int main(void) {
    setvbuf(stdout, NULL, _IOLBF, 0);
    @autoreleasepool {
        NSArray *texts = @[@"", @"a", @"A", @"abc", @"a.c", @"a*c", @"a?c", @"a\\c", @"a\nc", @"ä", @"a\u0308", @"straße", @"STRASSE", @"İ", @"i", @"a b", @"abc def", @"[a]", @"(a)", @"a+c", @"^a$", @"a|c", @"x{2}", @"😀", @"é1", @"E1", @"ａ", @"abcabc"];
        NSArray *patterns = @[@"", @"a", @"a*", @"*a*", @"*", @"?", @"??", @"a?c", @"a.c", @"a\\*c", @"a\\?c", @"a\\\\c", @"[a]", @"[abc]", @"(a)", @"a+c", @"^a$", @"a|c", @"x{2}", @"ä", @"strasse", @"é1", @"i", @"ab", @"def", @"b", @".*", @"a.*c", @"\\w+", @"(", @"abc abc", @"[", @"\\"];
        for (NSString *op in @[@"LIKE", @"MATCHES", @"CONTAINS", @"BEGINSWITH", @"ENDSWITH", @"==", @"TOKENMATCHES", @"IN", @"<"]) for (NSString *option in @[@"", @"[c]", @"[d]", @"[cd]", @"[n]", @"[l]", @"[w]", @"[cw]"]) {
            for (NSString *pattern in patterns) {
                fflush(stdout);
                pid_t pid = fork();
                if (pid == 0) {
                    alarm(5); NSMutableString *line = [NSMutableString string]; int raised = 0; NSString *why = nil;
                    @try {
                        NSPredicate *p = [NSPredicate predicateWithFormat:[NSString stringWithFormat:@"SELF %@%@ %%@", op, option], pattern];
                        for (NSString *text in texts) { @try { [line appendString:[p evaluateWithObject:text] ? @"1" : @"0"]; } @catch (NSException *x) { raised++; why = x.reason; [line appendString:@"x"]; } }
                    } @catch (NSException *x) { why = x.reason; }
                    printf("%s%s '%s': %s%s%s\n", op.UTF8String, option.UTF8String, pattern.UTF8String, line.UTF8String, why ? " " : "", why ? shown(why).UTF8String : ""); fflush(stdout); _exit(0);
                }
                int status = 0; waitpid(pid, &status, 0); if (WIFSIGNALED(status)) printf("%s%s '%s': ends the program\n", op.UTF8String, option.UTF8String, pattern.UTF8String);
            }
        }
    }
    return 0;
}
