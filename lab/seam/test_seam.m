// test_seam.m: every way in which a value can cross the border, and at the end the sum of all of them. The program must say the same with the recorder in it and without.
#import <Foundation/Foundation.h>
#import <objc/runtime.h>
#include <math.h>
typedef struct { double a, b, c, d, e, f; } Six;
typedef struct { float x, y; } Two;
typedef struct { char c; long long l; int i; } Mixed;
@interface Helper : NSObject <NSCopying> { @public int called; }
- (Six)six:(Six)s plus:(double)d;
- (Two)two:(Two)t;
- (Mixed)mixed:(Mixed)m;
- (double)many:(int)a b:(double)b c:(int)c d:(double)d e:(int)e f:(double)f g:(int)g h:(double)h i:(int)i j:(double)j k:(int)k l:(double)l m:(int)m n:(double)n o:(int)o p:(double)p q:(int)q r:(double)r s:(int)s t:(double)t;
@end
@implementation Helper
- (Six)six:(Six)s plus:(double)d { called++; return (Six){ s.a + d, s.b + d, s.c + d, s.d + d, s.e + d, s.f + d }; }
- (Two)two:(Two)t { called++; return (Two){ t.y, t.x }; }
- (Mixed)mixed:(Mixed)m { called++; m.l *= 2; return m; }
- (double)many:(int)a b:(double)b c:(int)c d:(double)d e:(int)e f:(double)f g:(int)g h:(double)h i:(int)i j:(double)j k:(int)k l:(double)l m:(int)m n:(double)n o:(int)o p:(double)p q:(int)q r:(double)r s:(int)s t:(double)t {
	called++; return a + b + c + d + e + f + g + h + i + j + k + l + m + n + o + p + q + r + s + t;
}
- (id)copyWithZone:(NSZone *)z { called++; return [[Helper alloc] init]; }
- (NSComparisonResult)compareNumber:(id)o { called++; return [o isKindOfClass:[Helper class]] ? NSOrderedSame : NSOrderedDescending; }
- (NSString *)description { called++; return [[super description] length] ? @"<the helper>" : @""; }
- (void)parser:(NSXMLParser *)p didStartElement:(NSString *)n namespaceURI:(NSString *)u qualifiedName:(NSString *)q attributes:(NSDictionary *)a { called += (int)[a count]; }
@end
static double viaInvocation(Helper *h) {
	SEL s = @selector(many:b:c:d:e:f:g:h:i:j:k:l:m:n:o:p:q:r:s:t:); NSInvocation *v = [NSInvocation invocationWithMethodSignature:[h methodSignatureForSelector:s]];
	[v setSelector:s]; [v setTarget:h];
	for (int i = 0; i < 20; i++) { if (i % 2) { double d = i * 0.5; [v setArgument:&d atIndex:i + 2]; } else { int k = i; [v setArgument:&k atIndex:i + 2]; } }
	[v invoke]; double back = 0; [v getReturnValue:&back]; return back;
}
int main(int n, char **a) {
	@autoreleasepool {
		Helper *h = [[Helper alloc] init]; double sum = 0;
		Six s = [h six:(Six){ 1, 2, 3, 4, 5, 6 } plus:0.5]; sum += s.a + s.f;
		sum += viaInvocation(h);
		NSRange r = [@"one two three" rangeOfString:@"two"]; sum += r.location * 100 + r.length;
		NSString *f = [NSString stringWithFormat:@"%d %.3f %@ %s %lld %c %g %d %d %d %d", 7, 2.5, @[ @1, @"x" ], "text", 1ll << 40, 'q', 1e-3, 1, 2, 3, 4]; printf("%s\n", [f UTF8String]);
		NSError *e = nil; id j = [NSJSONSerialization JSONObjectWithData:[@"{\"a\": [1, 2, {\"b\": null}]}" dataUsingEncoding:NSUTF8StringEncoding] options:0 error:&e]; printf("%s\n", [[[j valueForKey:@"a"] description] UTF8String]);
		j = [NSJSONSerialization JSONObjectWithData:[@"{" dataUsingEncoding:NSUTF8StringEncoding] options:0 error:&e]; printf("%p %ld\n", j, (long)[e code]);
		NSValue *v = [NSValue valueWithRect:NSMakeRect(1, 2, 3, 4)]; NSRect q = [v rectValue]; sum += q.origin.x + q.size.height * 10;
		printf("%s\n", [[NSString stringWithFormat:@"%@", h] UTF8String]);
		NSDictionary *d = [NSDictionary dictionaryWithObjectsAndKeys:@"v", h, @"w", @"k", nil]; sum += [d count];
		sum += [[NSArray arrayWithObjects:@0, @1, @2, @3, @4, @5, @6, @7, @8, @9, @10, @11, @12, @13, @14, @15, @16, @17, @18, @19, @20, @21, @22, @23, @24, @25, @26, @27, @28, @29, @30, @31, @32, @33, @34, @35, @36, @37, @38, @39, @40, @41, @42, @43, @44, @45, @46, @47, @48, @49, @50, @51, @52, @53, @54, @55, @56, @57, @58, @59, @60, @61, @62, @63, @64, @65, @66, @67, @68, @69, @70, @71, @72, @73, @74, @75, @76, @77, @78, @79, @80, @81, @82, @83, @84, @85, @86, @87, @88, @89, @90, @91, @92, @93, @94, @95, @96, @97, @98, @99, @100, @101, @102, @103, @104, @105, @106, @107, @108, @109, @110, @111, @112, @113, @114, @115, @116, @117, @118, @119, @120, @121, @122, @123, @124, @125, @126, @127, @128, @129, @130, @131, @132, @133, @134, @135, @136, @137, @138, @139, @140, @141, @142, @143, @144, @145, @146, @147, @148, @149, @150, @151, @152, @153, @154, @155, @156, @157, @158, @159, @160, @161, @162, @163, @164, @165, @166, @167, @168, @169, @170, @171, @172, @173, @174, @175, @176, @177, @178, @179, nil] count] == 180;  // more than what is handed on without counting
		NSXMLParser *p = [[NSXMLParser alloc] initWithData:[@"<a x='1' y='2'><b z='3'/></a>" dataUsingEncoding:NSUTF8StringEncoding]]; [p setDelegate:(id)h]; sum += [p parse];
		__block int seen = 0; [@[ @3, @1, @2 ] enumerateObjectsUsingBlock:^(id o, NSUInteger i, BOOL *stop) { seen += [o intValue] * (int)(i + 1); }]; sum += seen;
		sum += [[@[ @3, @1, @2 ] sortedArrayUsingComparator:^NSComparisonResult(id x, id y) { return [x compare:y]; }][0] intValue];
		@try { [@[] objectAtIndex:5]; } @catch (NSException *x) { printf("caught %s\n", [[x name] UTF8String]); }
		NSDecimal m = [[NSDecimalNumber decimalNumberWithString:@"12.75"] decimalValue]; printf("%s\n", [NSDecimalString(&m, nil) UTF8String]);
		NSOperatingSystemVersion o = [[NSProcessInfo processInfo] operatingSystemVersion]; sum += o.majorVersion > 9;
		dispatch_semaphore_t done = dispatch_semaphore_create(0); __block double other = 0;
		for (int i = 0; i < 4; i++) dispatch_async(dispatch_get_global_queue(0, 0), ^{ double x = 0; for (int k = 0; k < 2000; k++) x += [[NSNumber numberWithDouble:k * 0.25] doubleValue]; @synchronized(h) { other += x; } dispatch_semaphore_signal(done); });
		for (int i = 0; i < 4; i++) dispatch_semaphore_wait(done, DISPATCH_TIME_FOREVER);
		printf("sum %g other %g called %d\n", sum, other, h->called);
	}
	return 0;
}
