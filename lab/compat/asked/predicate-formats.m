// Predicate and expression formats of real apps and of Apple's Predicate Programming Guide: what each is read as, and what it says about sample objects.
// Build: clang -framework Foundation -framework CoreGraphics predicate-formats.m
#import <Foundation/Foundation.h>
#import <CoreGraphics/CoreGraphics.h>
#include <sys/wait.h>
#include <unistd.h>
// Each formula in a process of its own: one that ends it says so and the next goes on.
#define ALONE(name) for (pid_t child = (fflush(NULL), fork()); child != -2; child = -2) if (child) { int s = 0; waitpid(child, &s, 0); if (WIFSIGNALED(s)) printf(" %s ENDS with %d\n", name, WTERMSIG(s)); } else for (alarm(5);; fflush(NULL), _exit(0))
int main(void) {
    setvbuf(stdout, NULL, _IOLBF, 0);
    @autoreleasepool {
        NSArray *people = @[@{@"name": @"Ann", @"age": @31, @"tags": @[@"red", @"blue"], @"sessions": @[@{@"year": @2019, @"title": @"One"}, @{@"year": @2020, @"title": @"Two"}], @"on": @YES},
                            @{@"name": @"bob", @"age": @12, @"tags": @[@"green"], @"sessions": @[], @"on": @NO}, @{@"name": @"Émile", @"age": @70, @"tags": @[], @"sessions": @[@{@"year": @2020, @"title": @"Three"}], @"on": @YES}];
        NSArray *formats = @[@"SUBQUERY(sessions, $session, $session.year == 2020).@count > 0", @"SUBQUERY(sessions, $s, ANY $s.title CONTAINS 'T').@count > 1", @"subquery(sessions, $s, $s.year > 2018 AND $s.title != 'One').@count == 1", @"SUBQUERY(sessions, $s, $s.year == 2019)[SIZE] == 1",
            @"sessions.@count > 1", @"ANY sessions.year == 2019", @"ALL sessions.year == 2020", @"NONE tags == 'red'", @"SOME tags BEGINSWITH 'g'", @"NOT (ANY tags == 'red')", @"ANY tags IN {'red', 'green'}", @"tags[FIRST] == 'red'", @"tags[LAST] == 'blue'", @"tags[0] == 'red'", @"tags[SIZE] == 2",
            @"name ==[c] 'ANN'", @"name CONTAINS[cd] 'emile'", @"name BEGINSWITH[c] 'B'", @"name ENDSWITH 'n'", @"name LIKE '?nn'", @"name LIKE[c] 'B*'", @"name MATCHES '[A-Z].*'", @"name IN {'Ann', 'bob'}", @"name IN[c] {'ann'}", @"age BETWEEN {10, 40}", @"age >= 12 && age <= 31", @"age = 12 || age = 70", @"!(age < 20)",
            @"age % 2 == 0", @"age + 1 * 2 == 33", @"(age + 1) * 2 == 64", @"age ** 2 > 1000", @"-age < -30", @"age == 0x1F", @"age > 1e1", @"on == YES", @"on == TRUE", @"on = false", @"TRUEPREDICATE", @"FALSEPREDICATE", @"self.age > 20", @"SELF.name != nil", @"name != NULL", @"nothing == nil", @"nothing == NIL",
            @"max({1, 2, 3}) == 3", @"sum(sessions.year) > 0", @"count(tags) == 2", @"average({2, 4}) == 3", @"uppercase(name) == 'ANN'", @"lowercase(name) == 'ann'", @"length(name) == 3", @"FUNCTION(name, 'length') == 3", @"FUNCTION(name, 'stringByAppendingString:', 'x') == 'Annx'", @"CAST(age, 'NSString') == '31'", @"now() > CAST(0, 'NSDate')",
            @"TERNARY(age > 20, 1, 0) == 1", @"IF(age > 20, 'old', 'new') == 'old'", @"abs(-3) == 3", @"sqrt(16) == 4", @"floor(2.5) == 2", @"modulus:by:(age, 10) == 1", @"distinct(tags).@count == 2", @"@avg.sessions.year > 2000", @"sessions.@max.year == 2020", @"sessions.@distinctUnionOfObjects.year.@count == 2", @"tags UNION {'x'} == nil",
            @"#age == 31", @"name == \"Ann\"", @"name == 'A\\u006en'", @"name == 'it\\'s'", @"$who == 'Ann'", @"name == $who", @"name TOKENMATCHES[cd] 'ann'", @"{1, 2} CONTAINS 2", @"'red' IN tags", @"tags CONTAINS 'red'", @"tags.@count == 0 OR age == 31 AND name == 'x'", @"age => 31", @"age =< 12", @"age <> 12", @"NOT age == 12",
            @"sessions[0].year == 2019", @"SELF.sessions[0].year == 2019", @"SELF.sessions[FIRST].title == 'One'", @"$who.length == 3", @"sessions.@count + tags.@count > 2", @"CAST(age, 'NSString').length == 2", @"name LIKE 'A*n'", @"name LIKE 'a??'", @"name LIKE[c] 'a??'", @"name MATCHES[c] 'a.*'", @"age IN {12, 31}", @"age IN tags", @"name IN 'Ann Lee'", @"'nn' IN name", @"name CONTAINS 'nn'", @"age CONTAINS 1", @"tags ==  {'green'}", @"tags IN {{'green'}, {}}", @"ALL tags IN {'red', 'blue'}", @"ALL tags.length > 3", @"ANY tags.length == 3", @"NONE tags.length == 3", @"age + nothing == 1", @"nothing > 1", @"nothing < 1", @"nothing CONTAINS 'a'", @"nothing BEGINSWITH 'a'", @"nothing IN {1}", @"nothing LIKE '*'", @"name > 'B'", @"name >[c] 'B'", @"name < 5", @"age == '31'", @"age == 31.0", @"on == 1", @"tags UNION {'x'} == {'x'}", @"(tags INTERSECT {'red'}).@count == 1", @"(tags MINUS {'red'}).@count == 1", @"SELF['name'] == 'Ann'", @"SELF['age'] > 20", @"FUNCTION('a', 'stringByAppendingString:', name) == 'aAnn'", @"bitwiseAnd:with:(age, 1) == 1", @"name ==", @"== 1", @"name CONTAINS", @"(name == 'a'", @"name == 'a", @"age BETWEEN 5", @"foo bar", @"", @"name LIKE[x] 'a'", @"SELF", @"1", @"YES", @"ANY name"];
        for (NSString *f in formats) {
            ALONE(f.UTF8String) @autoreleasepool { @try {
                NSPredicate *p = [NSPredicate predicateWithFormat:f argumentArray:nil]; printf("%s | %s | %s", f.UTF8String, [NSStringFromClass(p.class) UTF8String], p.predicateFormat.UTF8String);
                for (id o in people) { @try { printf(" %d", [p evaluateWithObject:o substitutionVariables:@{@"who": @"bob"}]); } @catch (NSException *e) { printf(" [%s: %s]", e.name.UTF8String, [[e.reason componentsSeparatedByString:@"0x"][0] stringByReplacingOccurrencesOfString:@"\n" withString:@" "].UTF8String); } }
                printf("\n");
            } @catch (NSException *e) { printf("%s | raises %s: %s\n", f.UTF8String, e.name.UTF8String, [e.reason stringByReplacingOccurrencesOfString:@"\n" withString:@" "].UTF8String); } }
        }
        NSPredicate *p = [NSPredicate predicateWithFormat:@"SUBQUERY(%K, $session, $session.year == %d).@count > %d AND name == %@ AND age IN %@ AND %K BEGINSWITH[c] %@", @"sessions", 2020, 0, @"Ann", @[@31], @"name", @"a"]; printf("arguments | %s | %s\n", p.predicateFormat.UTF8String, [[people filteredArrayUsingPredicate:p] count] == 1 ? "one" : "not one");
        for (NSString *f in @[@"1 + 2", @"2 * (3 + 4)", @"name", @"@count", @"max({1, 5})", @"SUBQUERY(sessions, $s, $s.year == 2020)", @"{1, 2, 3}", @"'text'", @"$x", @"SELF", @"nil", @"now()"]) { @try { NSExpression *e = [NSExpression expressionWithFormat:f argumentArray:nil]; printf("expression %s | %lu | %s\n", f.UTF8String, (unsigned long)e.expressionType, e.description.UTF8String); } @catch (NSException *e) { printf("expression %s | raises %s\n", f.UTF8String, e.reason.UTF8String); } }
        CGColorRef black = CGColorCreateGenericGray(0, 1); 
        ALONE("colours") { printf("colours: both NULL %d", CGColorEqualToColor(NULL, NULL)); printf(" one %d", CGColorEqualToColor(black, NULL)); printf(" other %d", CGColorEqualToColor(NULL, black)); printf(" same %d\n", CGColorEqualToColor(black, black)); }
    }
    return 0;
}
